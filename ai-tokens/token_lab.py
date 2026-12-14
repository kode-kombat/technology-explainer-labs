"""Original offline controls: an installed tokenizer plus a separate tiny BPE model."""
import hashlib
import importlib.metadata
import json
import platform
from collections import Counter
from pathlib import Path
import tiktoken.load
import whisper
from whisper.tokenizer import get_tokenizer

original_read = tiktoken.load.read_file

def local_only(path):
    if path.startswith(('https://', 'http://')):
        raise RuntimeError('This control forbids tokenizer-table downloads')
    return original_read(path)

tiktoken.load.read_file = local_only
encoder = get_tokenizer(multilingual=False).encoding
asset = Path(whisper.__file__).parent / 'assets/gpt2.tiktoken'
texts = ['Sherlock found a clue.', ' clue', 'clue', 'we go home now',
         'antidisestablishmentarianism', 'こんにちは', 'café', 'cafe\u0301']
actual = []
for text in texts:
    ids = encoder.encode(text)
    chunks = [encoder.decode_single_token_bytes(i) for i in ids]
    assert b''.join(chunks) == text.encode('utf-8')
    assert encoder.decode(ids) == text
    wrong_individual_decode = ''.join(chunk.decode('utf-8', errors='replace') for chunk in chunks)
    isolated_valid = []
    for chunk in chunks:
        try:
            chunk.decode('utf-8')
            isolated_valid.append(True)
        except UnicodeDecodeError:
            isolated_valid.append(False)
    actual.append({'text': text, 'whitespace_words': len(text.split()),
                   'tokens': len(ids), 'ids': ids, 'token_bytes_hex': [b.hex() for b in chunks],
                   'isolated_tokens_valid_utf8': isolated_valid, 'full_roundtrip_exact': True,
                   'wrong_individual_decode': wrong_individual_decode,
                   'wrong_individual_decode_matches': wrong_individual_decode == text})
assert actual[3]['whitespace_words'] > actual[4]['whitespace_words']
assert actual[3]['tokens'] < actual[4]['tokens']
assert any(not x for x in actual[5]['isolated_tokens_valid_utf8'])
assert not actual[5]['wrong_individual_decode_matches']
assert actual[0]['ids'] == [28782,5354,1043,257,18437,13]
assert actual[1]['tokens'] == 1 and actual[2]['tokens'] == 2
assert actual[6]['text'].encode('utf-8') != actual[7]['text'].encode('utf-8')
assert actual[6]['ids'] != actual[7]['ids']

# Original deliberately tiny, word-presegmented BPE. Not GPT-2 training data,
# regex pretokenization, vocabulary, frequency table, or a neural language model.
corpus = [list(word.encode('ascii')) for word in ['clue', 'clue', 'clues', 'blue']]
probe = list(b'clue')
vocabulary = {i: bytes([i]) for i in range(256)}
trace = []
learned_merges = []
def merge(sequence, pair, new_id):
    result = []
    at = 0
    while at < len(sequence):
        if tuple(sequence[at:at+2]) == pair:
            result.append(new_id)
            at += 2
        else:
            result.append(sequence[at])
            at += 1
    return result

for iteration in range(3):
    counts = Counter(pair for row in corpus for pair in zip(row, row[1:]))
    pair = min(counts, key=lambda p: (-counts[p], p))
    new_id = 256 + iteration
    vocabulary[new_id] = vocabulary[pair[0]] + vocabulary[pair[1]]
    learned_merges.append({'rank': iteration, 'pair': list(pair), 'new_id': new_id})
    previous = [vocabulary[i].decode('ascii') for i in probe]
    corpus = [merge(row, pair, new_id) for row in corpus]
    probe = merge(probe, pair, new_id)
    assert b''.join(vocabulary[i] for i in probe) == b'clue'
    trace.append({'step': iteration + 1, 'most_frequent_pair_count': counts[pair],
                  'all_pair_counts': [{'pair': [vocabulary[i].decode('ascii') for i in k], 'count': v} for k,v in sorted(counts.items())],
                  'tie_rule': 'Highest current corpus pair count, then ascending tuple of token IDs',
                  'pair_bytes': [vocabulary[i].decode('ascii') for i in pair],
                  'probe_before': previous,
                  'probe_after': [vocabulary[i].decode('ascii') for i in probe]})
assert [vocabulary[i] for i in probe] == [b'clue']
# Encoding stage: apply the already-learned ranks. Never recount the training
# corpus or choose the most frequent pair in the input being encoded.
def encode_toy(text):
    seq=list(text.encode('ascii'));steps=[]
    while True:
        present=set(zip(seq,seq[1:]))
        choices=[m for m in learned_merges if tuple(m['pair']) in present]
        if not choices:break
        chosen=min(choices,key=lambda m:m['rank'])
        before=[vocabulary[i].decode('ascii') for i in seq]
        seq=merge(seq,tuple(chosen['pair']),chosen['new_id'])
        steps.append({'rank':chosen['rank'],'before':before,'after':[vocabulary[i].decode('ascii') for i in seq]})
    chunks=[vocabulary[i] for i in seq]
    assert b''.join(chunks)==text.encode('ascii')
    return {'text':text,'ids':seq,'pieces':[x.decode('ascii') for x in chunks],'steps':steps,'roundtrip_exact':True}
encoded=[encode_toy(t) for t in ['clue','glue']]
assert encoded[0]['pieces']==['clue']
assert encoded[1]['pieces']==['g','lue']
result={'versions': {n: importlib.metadata.version(n) for n in ['tiktoken', 'openai-whisper']},
        'python': platform.python_version(),
        'encoding_name': encoder.name,
        'encoding_scope': 'Whisper packaged GPT-2 base vocabulary plus unused Whisper special tokens; NOT a current ChatGPT tokenizer or billing estimator',
        'vocabulary_asset_sha256': hashlib.sha256(asset.read_bytes()).hexdigest(),
        'actual_library': actual, 'original_separate_toy_BPE_training': trace,
        'toy_training_corpus':['clue','clue','clues','blue'],
        'toy_learned_merges':learned_merges,'original_separate_toy_BPE_encoding':encoded,
        'network_downloads': 0, 'hosted_model_calls': 0,
        'checks_passed':True,
        'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
if __name__=='__main__':
    (Path(__file__).parent/'proof-results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(result,indent=2,ensure_ascii=False))
