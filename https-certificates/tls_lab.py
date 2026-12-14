"""Local TLS1.3 certificate checks using memory BIOs; no sockets or trust-store writes.
Run: python3 tls_lab.py proof-results.json (Python3.11+ and openssl executable).
Fresh private keys live only in an automatically removed temporary directory.
"""
from pathlib import Path
import hashlib,json,platform,ssl,subprocess,sys,tempfile
PAYLOAD=b'GROCERY LIST: apples, bread, milk.\n'

def command(*args):
    return subprocess.check_output(args,stderr=subprocess.DEVNULL,text=True)

def issue(folder):
    ca='''[req]\nprompt=no\ndistinguished_name=dn\nx509_extensions=ca\n[dn]\nCN=Original temporary lab CA\n[ca]\nbasicConstraints=critical,CA:true,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n'''
    (folder/'ca.cnf').write_text(ca)
    for name in ['trusted','unrelated']:
        command('openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2',
                '-config',str(folder/'ca.cnf'),'-keyout',str(folder/(name+'.key')),'-out',str(folder/(name+'.pem')))
    (folder/'leaf.cnf').write_text('[req]\nprompt=no\ndistinguished_name=dn\n[dn]\nCN=shopping.test\n')
    (folder/'leaf.ext').write_text('basicConstraints=critical,CA:false\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:shopping.test\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n')
    command('openssl','req','-new','-newkey','rsa:2048','-nodes','-config',str(folder/'leaf.cnf'),
            '-keyout',str(folder/'server.key'),'-out',str(folder/'server.csr'))
    command('openssl','x509','-req','-in',str(folder/'server.csr'),'-CA',str(folder/'trusted.pem'),
            '-CAkey',str(folder/'trusted.key'),'-CAcreateserial','-days','1','-extfile',str(folder/'leaf.ext'),'-out',str(folder/'server.pem'))

def exchange(folder,name,hostname,trust):
    client=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    client.load_verify_locations(cafile=str(folder/(trust+'.pem')))
    server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(str(folder/'server.pem'),str(folder/'server.key'))
    for context in [client,server]:
        context.minimum_version=context.maximum_version=ssl.TLSVersion.TLSv1_3
    ci,co,si,so=[ssl.MemoryBIO()for _ in range(4)]
    c=client.wrap_bio(ci,co,server_hostname=hostname)
    s=server.wrap_bio(si,so,server_side=True)
    complete=[False,False]
    row={'name':name,'expected_hostname':hostname,'trust_anchor':trust,
         'check_hostname':client.check_hostname,'verify_mode':client.verify_mode.name,
         'application_bytes_sent':0}
    try:
        for _ in range(100):
            for i,peer in enumerate([c,s]):
                if not complete[i]:
                    try:peer.do_handshake();complete[i]=True
                    except ssl.SSLWantReadError:pass
            if co.pending:si.write(co.read())
            if so.pending:ci.write(so.read())
            if all(complete):break
        assert all(complete),'Handshake did not finish in bounded pump'
        cert=c.getpeercert();c.write(PAYLOAD);wire=co.read();si.write(wire);received=s.read(4096)
        assert received==PAYLOAD
        row.update(handshake='accepted',tls_version=c.version(),cipher=c.cipher()[0],
                   subject_alt_name=cert['subjectAltName'],application_bytes_sent=len(PAYLOAD),
                   received_text=received.decode(),exact_payload_received=True,
                   plaintext_literal_found_in_tls_record=PAYLOAD in wire,
                   tls_application_record_bytes=len(wire))
    except ssl.SSLCertVerificationError as error:
        row.update(handshake='rejected',verification_code=error.verify_code,
                   verification_message=error.verify_message,exact_payload_received=False)
    return row

def main():
    with tempfile.TemporaryDirectory(prefix='kode-kombat-tls-')as directory:
        folder=Path(directory);issue(folder)
        rows=[exchange(folder,'trusted-name','shopping.test','trusted'),
              exchange(folder,'wrong-name','other.test','trusted'),
              exchange(folder,'unknown-issuer','shopping.test','unrelated')]
        assert rows[0]['handshake']=='accepted'and rows[0]['exact_payload_received']
        assert rows[0]['subject_alt_name']==(('DNS','shopping.test'),)
        assert rows[1]['handshake']=='rejected'and'hostname'in rows[1]['verification_message'].lower()
        assert rows[2]['handshake']=='rejected'and'issuer'in rows[2]['verification_message'].lower()
        assert all(row['application_bytes_sent']==0 for row in rows[1:])
        cert_digest=hashlib.sha256((folder/'server.pem').read_bytes()).hexdigest()
    assert not folder.exists()
    result={'platform':platform.platform(),'python':platform.python_version(),'python_tls_library':ssl.OPENSSL_VERSION,
            'openssl_cli':command('openssl','version').strip(),'payload':PAYLOAD.decode(),
            'same_leaf_certificate_pem_sha256_for_all_three_cases':cert_digest,'results':rows,
            'temporary_material_removed':True,'operating_system_trust_store_modified':False,
            'network_sockets_opened':False,'limits':'Three actual local TLS1.3 memory-BIO handshakes. Fresh test CAs are trusted only by explicit client contexts. No browser, public CA issuance, revocation or Certificate Transparency test; no attack or TLS packet capture. Random keys, timestamps, signatures and hashes change on each run. No private keys are written to this JSON.'}
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
