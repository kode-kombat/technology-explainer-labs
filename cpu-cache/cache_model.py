"""Original deterministic read-only cache model. No hardware timing or CPU counters.
Run: python3 cache_model.py > proof-results.json (Python3.11+, stdlib only).
Model values/addresses are explicitly synthetic, not CPython object layout.
"""
import json
VALUES=tuple(range(16))
WORD_BYTES=4
LINE_BYTES=16

class Cache:
    def __init__(self,capacity_lines=2,ways=1):
        assert type(capacity_lines)is int and type(ways)is int
        assert capacity_lines>0 and ways>0 and capacity_lines%ways==0
        self.capacity=capacity_lines;self.ways=ways;self.set_count=capacity_lines//ways
        self.sets=[[]for _ in range(self.set_count)];self.tick=0;self.hits=0;self.misses=0
    def snapshot(self):
        return [[{'line':r['line'],'tag':r['tag'],'values':list(r['values']),'last_used':r['last_used']}for r in group]for group in self.sets]
    def read(self,address):
        assert type(address)is int and 0<=address<len(VALUES)*WORD_BYTES and address%WORD_BYTES==0
        self.tick+=1;line=address//LINE_BYTES;offset=address%LINE_BYTES
        index=line%self.set_count;tag=line//self.set_count;group=self.sets[index]
        before=self.snapshot();record=next((r for r in group if r['tag']==tag),None)
        hit=record is not None;evicted=None;fetched=[]
        if hit:self.hits+=1
        else:
            self.misses+=1
            if len(group)==self.ways:
                victim=min(group,key=lambda r:r['last_used']);evicted=victim['line'];group.remove(victim)
            start=line*(LINE_BYTES//WORD_BYTES)
            fetched=list(VALUES[start:start+LINE_BYTES//WORD_BYTES]);assert len(fetched)==4
            record={'line':line,'tag':tag,'values':fetched,'last_used':self.tick};group.append(record)
        record['last_used']=self.tick
        value=record['values'][offset//WORD_BYTES]
        assert value==VALUES[address//WORD_BYTES]
        return {'step':self.tick,'address':address,'line':line,'offset_bytes':offset,'set':index,'tag':tag,
                'hit':hit,'value':value,'evicted_line':evicted,'fetched_values':fetched,
                'hits_so_far':self.hits,'misses_so_far':self.misses,'before':before,'after':self.snapshot()}

def run(name,addresses,capacity=2,ways=1):
    cache=Cache(capacity,ways);trace=[cache.read(a)for a in addresses]
    assert cache.hits+cache.misses==len(addresses)
    return {'name':name,'capacity_lines':capacity,'ways':ways,'sets':cache.set_count,
            'addresses':addresses,'loads':len(addresses),'sum':sum(r['value']for r in trace),
            'hits':cache.hits,'misses':cache.misses,'modeled_line_fills':cache.misses,'trace':trace}

def main():
    row=[(r*4+c)*WORD_BYTES for r in range(4)for c in range(4)]
    column=[(r*4+c)*WORD_BYTES for c in range(4)for r in range(4)]
    cases=[run('row_major',row),run('column_major',column),run('temporal_repeat',[4,4,4,4]),
           run('column_two_way',column,2,2),run('column_four_lines',column,4,1),
           run('mapping_conflict',[0,32,0,32]),run('two_way_repair',[0,32,0,32],2,2),
           run('prediction',[4,12]),run('address_example',[36])]
    by={c['name']:c for c in cases}
    assert(by['row_major']['sum'],by['column_major']['sum'])==(120,120)
    assert(by['row_major']['loads'],by['column_major']['loads'])==(16,16)
    assert(by['row_major']['misses'],by['row_major']['hits'])==(4,12)
    assert(by['column_major']['misses'],by['column_major']['hits'])==(16,0)
    assert(by['column_two_way']['misses'],by['column_two_way']['hits'])==(16,0)
    assert(by['column_four_lines']['misses'],by['column_four_lines']['hits'])==(4,12)
    assert(by['mapping_conflict']['misses'],by['mapping_conflict']['hits'])==(4,0)
    assert(by['two_way_repair']['misses'],by['two_way_repair']['hits'])==(2,2)
    assert(by['temporal_repeat']['misses'],by['temporal_repeat']['hits'])==(1,3)
    assert by['prediction']['trace'][1]['hit']and by['prediction']['trace'][1]['value']==3
    assert(by['address_example']['trace'][0]['line'],by['address_example']['trace'][0]['offset_bytes'],by['address_example']['trace'][0]['value'])==(2,4,9)
    rejected=[]
    for bad in [-4,2,64,True]:
        try:Cache().read(bad)
        except AssertionError:rejected.append(str(bad))
        else:raise AssertionError('Invalid modeled address accepted')
    result={'model':'Original read-only line cache; allocating misses; LRU replacement within indexed set',
            'word_bytes':WORD_BYTES,'line_bytes':LINE_BYTES,'values':list(VALUES),'layout':'Synthetic contiguous row-major4x4; not CPython list allocation',
            'cases':cases,'invalid_addresses_rejected':rejected,
            'limits':'Model trace counts only. No actual CPU cache counters, timings, latency, speed ratio, DRAM transaction, prefetch, coherence, writes, virtual-address translation or multicore claims.'}
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
