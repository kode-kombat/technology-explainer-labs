"""Original bounded lossless-compression lab. Python standard library only.
Run python compression_lab.py; writes only named files in owned output directory.
The tiny tagged-byte instruction format below is NOT DEFLATE or ZIP.
"""
from pathlib import Path
import hashlib, io, json, platform, random, zipfile, zlib
ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'output'
def sha(data): return hashlib.sha256(data).hexdigest()
def literal(data): return b''.join(bytes([0,x]) for x in data)
def reference(distance, count):
    if not 1 <= distance <= 255 or not 1 <= count <= 255:
        raise ValueError('toy fields must be one-byte positive values')
    return bytes([1,distance,count])
def expand(program, snapshot_wrong=False):
    out=bytearray();i=0;trace=[]
    while i<len(program):
        tag=program[i];i+=1
        if tag==0:
            if i>=len(program): raise ValueError('truncated literal')
            value=program[i];i+=1;out.append(value)
            trace.append({'instruction':'literal','byte':value,'output_hex':out.hex()})
        elif tag==1:
            if i+2>len(program): raise ValueError('truncated reference')
            distance,count=program[i:i+2];i+=2
            if not 1<=distance<=len(out) or count==0: raise ValueError('invalid reference')
            before=bytes(out)
            if snapshot_wrong: out.extend(out[-distance:][:count])
            else:
                for _ in range(count): out.append(out[-distance])
            trace.append({'instruction':'reference','distance':distance,'count':count,'before_hex':before.hex(),'output_hex':out.hex()})
        else: raise ValueError('unknown toy tag')
    return bytes(out),trace

def archive_bytes(raw):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        info=zipfile.ZipInfo('shopping.txt',date_time=(2026,1,1,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED
        archive.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    packed=stream.getvalue()
    with zipfile.ZipFile(io.BytesIO(packed)) as archive:
        restored=archive.read('shopping.txt');info=archive.getinfo('shopping.txt')
        member={'method':info.compress_type,'uncompressed_bytes':info.file_size,'compressed_member_bytes':info.compress_size,'zip_container_overhead_bytes':len(packed)-info.compress_size,'filename':info.filename}
    assert restored==raw and info.compress_type==zipfile.ZIP_DEFLATED
    return packed,member

def main():
    OUT.mkdir(exist_ok=True)
    rng=random.Random(20261214)
    cases={'repeated_text':b'milk, bread, batteries\n'*3000,'seeded_bytes':rng.randbytes(16000),'tiny':b'hi'}
    report={'python':platform.python_version(),'platform':platform.platform(),'zlib_compile_version':zlib.ZLIB_VERSION,'zlib_runtime_version':zlib.ZLIB_RUNTIME_VERSION,'zip_method':'ZIP_DEFLATED (8), level 6, fixed shopping.txt metadata','cases':[]}
    for label,raw in cases.items():
        zipped,member=archive_bytes(raw);zc=zlib.compress(raw,level=6);restored=zlib.decompress(zc)
        assert restored==raw
        (OUT/(label+'.bin')).write_bytes(raw);(OUT/(label+'.zip')).write_bytes(zipped)
        report['cases'].append({'label':label,'input_first_6_hex':raw[:6].hex(),'input_bytes':len(raw),'zlib_container_bytes':len(zc),'zip_archive_bytes':len(zipped),'input_sha256':sha(raw),'restored_sha256':sha(restored),'round_trip_exact':restored==raw,**member})
    raw=b'milk\nmilk\nmilk\n';program=literal(b'milk\n')+reference(5,10)
    restored,trace=expand(program);wrong,_=expand(program,snapshot_wrong=True)
    assert restored==raw and wrong!=raw and len(program)==13 and len(raw)==15
    overlap,overlap_trace=expand(literal(b'A')+reference(1,5));assert overlap==b'AAAAAA'
    invalid_results=[]
    for name,data in [('distance_zero',bytes([1,0,2])),('missing_history',bytes([1,1,2])),('truncated_literal',bytes([0])),('truncated_reference',bytes([1,1])),('unknown_tag',bytes([9]))]:
        try: expand(data)
        except ValueError as exc: invalid_results.append({'case':name,'rejected':True,'message':str(exc)})
        else: raise AssertionError(name)
    report['original_toy']={'scope':'Authored tagged-byte literal/reference format, not DEFLATE or a production compressor; program is explicitly authored, not an optimal encoder.','raw_hex':raw.hex(),'program_hex':program.hex(),'raw_bytes':len(raw),'encoded_bytes':len(program),'literal_only_bytes':len(literal(raw)),'restored_hex':restored.hex(),'exact':restored==raw,'trace':trace,'overlap':{'program_hex':(literal(b'A')+reference(1,5)).hex(),'restored':overlap.decode(),'trace':overlap_trace},'wrong_snapshot_result_hex':wrong.hex(),'wrong_snapshot_matches':wrong==raw,'invalid_cases':invalid_results}
    two_bits=[format(i,'02b')for i in range(4)];shorter=['','0','1']
    codebook = {'A':'0','B':'10','C':'11'}
    source = 'AAAAABBC'
    bits = ''.join(codebook[c] for c in source)
    reverse = {v:k for k,v in codebook.items()};pending='';decoded=''
    for bit in bits:
        pending += bit
        if pending in reverse: decoded += reverse[pending];pending=''
    assert not pending and decoded == source and len(bits) == 11
    report['original_prefix_model'] = {'scope':'Authored prefix-code teaching table, not actual ZIP Huffman codes; bit-payload count excludes the table and framing.','source':source,'codebook':codebook,'encoded_bits':bits,'payload_bits':len(bits),'fixed_two_bit_payload_bits':2*len(source),'restored':decoded,'exact':decoded==source}
    report['counting_model']={'scope':'Fixed known 2-bit input length, fixed lossless decoder; count all output strings strictly shorter than 2 bits. Not ZIP byte sizes.','inputs':two_bits,'shorter_outputs':shorter,'input_count':len(two_bits),'shorter_count':len(shorter),'every_input_can_have_unique_shorter_output':len(two_bits)<=len(shorter)}
    assert len(two_bits)>len(shorter)
    again,again_info=archive_bytes((OUT/'repeated_text.zip').read_bytes())
    report['second_zip']={'input_bytes':len((OUT/'repeated_text.zip').read_bytes()),'archive_bytes':len(again),**again_info,'exact_restoration_asserted':True}
    assert report['cases'][0]['zip_archive_bytes'] < 69000
    assert report['cases'][1]['zip_archive_bytes'] > 16000
    assert report['cases'][2]['zip_archive_bytes'] > 2
    report['limits']='Three constructed fixtures, not a universal ratio/speed/entropy/encryption benchmark. Exact byte equality is asserted as well as hashing. ZIP container and zlib wrapper are separate from raw DEFLATE. No extraction of external archives.'
    (ROOT/'proof-results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
