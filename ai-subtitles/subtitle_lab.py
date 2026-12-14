"""Original local ASR controls. No hosted calls, downloads or personal recordings.
Requires macOS say and already-cached Whisper tiny/base checkpoints.
Run: python subtitle_lab.py (writes owned output directory only).
"""
from pathlib import Path
import hashlib, importlib.metadata, json, platform, subprocess, time, re
import numpy as np
import torch
import whisper
ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'output'
SENTENCE = 'Sherlock found a clue. The blue box is on the table.'
def sha(data): return hashlib.sha256(data).hexdigest()
def main():
    OUT.mkdir(exist_ok=True)
    # These are newly authored public synthetic words, not a private recording.
    aiff = OUT / 'spoken-control.aiff'
    subprocess.run(['say', '-v', 'Samantha', '-r', '150', '-o', str(aiff), SENTENCE], check=True)
    wav = OUT / 'spoken-control.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(aiff), '-ar', '16000', '-ac', '1', str(wav)], check=True)
    spoken = whisper.load_audio(str(wav))
    rate = 16000
    rng = np.random.default_rng(20261213)
    cases = {'zeros_3s': np.zeros(3*rate, np.float32),
             'zeros_30s': np.zeros(30*rate, np.float32),
             'tone_3s': (.1*np.sin(2*np.pi*440*np.arange(3*rate)/rate)).astype(np.float32),
             'noise_3s': rng.normal(0,.01,3*rate).astype(np.float32),
             'spoken': spoken, 'quiet_spoken': (spoken*1e-4).astype(np.float32)}
    torch.set_num_threads(2)
    report = {'observed_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
      'python':platform.python_version(),'platform':platform.platform(),
      'versions': {k:importlib.metadata.version(k) for k in ['numpy','torch','openai-whisper']},
      'sentence':SENTENCE, 'speech_generator':'macOS say Samantha rate 150; ffmpeg mono 16000 Hz',
      'settings':{'language':'en','task':'transcribe','temperature':0,'condition_on_previous_text':False,'fp16':False,'initial_prompt':None,'logprob_threshold':-1.0},
      'scope':'Constructed fixtures only; no population error rate, hosted service comparison, causal training diagnosis, VAD validation, physical listening or paid API.',
      'rows':[], 'energy_rule':{'rms_cutoff':.001,'scope':'Deliberately simplistic whole-clip amplitude gate, NOT speech detection or recommended universal fix.'}}
    for case,audio in cases.items():
        np.save(OUT/(case+'.npy'),audio,allow_pickle=False)
    for name in ['tiny','base']:
        checkpoint = Path.home()/'.cache/whisper'/(name+'.pt')
        if not checkpoint.is_file(): raise RuntimeError('Cache missing: refusing download: '+str(checkpoint))
        model = whisper.load_model(str(checkpoint),device='cpu')
        for case,audio in cases.items():
            for default in [True,False]:
                result = model.transcribe(audio,language='en',task='transcribe',temperature=0,condition_on_previous_text=False,fp16=False,verbose=False,no_speech_threshold=.6 if default else None,logprob_threshold=-1.0)
                rms = float(np.sqrt(np.mean(audio**2)))
                report['rows'].append({'model':name,'checkpoint_sha256':sha(checkpoint.read_bytes()),'case':case,'float32_sha256':sha(audio.tobytes()),'seconds':len(audio)/rate,'rms':rms,'no_speech_threshold':.6 if default else None,'settings_label':'reference default skip' if default else 'ALTERED: skip disabled','text':result['text'],'energy_gate_keeps':rms>=.001,'segments':[{k:s[k]for k in ['start','end','text','no_speech_prob','avg_logprob','compression_ratio']}for s in result['segments']]})
                (ROOT/'proof-results.json').write_text(json.dumps(report,indent=2)+'\n')
    # Known authored speech and known non-speech are input provenance, not a guessed model label.
    assert cases['zeros_30s'].size == 480000 and np.count_nonzero(cases['zeros_30s']) == 0
    assert report['rows'][0]['rms']==0
    assert np.sqrt(np.mean(cases['quiet_spoken']**2)) < .001
    assert np.sqrt(np.mean(cases['spoken']**2)) >= .001
    def words(value): return re.findall(r"[a-z]+", value.lower())
    checks = {}
    for model_name in ['tiny','base']:
        rows = [x for x in report['rows'] if x['model']==model_name and x['no_speech_threshold']==.6]
        get = lambda case: next(x for x in rows if x['case']==case)
        assert words(get('spoken')['text']) == words(SENTENCE)
        assert get('zeros_3s')['text'].strip() == ''
        assert get('zeros_30s')['text'].strip() == 'you'
        seg = get('zeros_30s')['segments'][0]
        skip = seg['no_speech_prob'] > .6
        if seg['avg_logprob'] > -1: skip = False
        assert not skip
        checks[model_name] = {'ordinary_spoken_words_match':True,'zeros_3s_empty':True,'zeros_30s_you':True,'exact_reference_override_retains_30s':True}
    report['executed_checks'] = checks
    (ROOT/'proof-results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps([{'model':r['model'],'case':r['case'],'setting':r['settings_label'],'text':r['text'],'rms':r['rms']}for r in report['rows']],indent=2))
if __name__ == '__main__': main()
