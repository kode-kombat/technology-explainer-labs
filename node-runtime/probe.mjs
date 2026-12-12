/** Original deterministic causal Node lab, not a throughput benchmark.
 * Local ephemeral HTTP only; reads its own tiny fixture. No external requests.
 * The explicit response gate deliberately controls waiting: it is not a measured slow disk.
 */
import http from 'node:http';
import fs from 'node:fs';
import {readFile,writeFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const dir=await mkdtemp(path.join(tmpdir(),'kk-node-cause-'));
const file=path.join(dir,'fixture.txt');await writeFile(file,'original local fixture\n');
const trace=[];let release;
const gate=new Promise(resolve=>{release=resolve;});
let fileCount=0;let filesReady;
const bothFiles=new Promise(resolve=>{filesReady=resolve;});
const server=http.createServer((req,res)=>{
 const id=req.url?.split('/').pop();
 if(req.url?.startsWith('/wait/')){
  trace.push(`request:${id}`);
  fs.readFile(file,'utf8',async(error,text)=>{
   if(error){res.writeHead(500);res.end('read failed');return;}
   trace.push(`file:${id}`);if(++fileCount===2)filesReady();
   await gate;trace.push(`response:${id}`);res.end(text.trim()+':'+id);
  });
 }else if(req.url==='/block'){
  trace.push('block:start');
  setTimeout(()=>{trace.push('timer:callback');},0);
  let checksum=0;
  for(let i=0;i<20_000_000;i++)checksum+=i;
  trace.push('block:end');res.end(String(checksum));
 }else{res.writeHead(404);res.end('not found');}
});
try{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const base=`http://127.0.0.1:${server.address().port}`;
 const responseA=fetch(base+'/wait/A').then(r=>r.text());
 const responseB=fetch(base+'/wait/B').then(r=>r.text());
 // Guard is failure protection, not a measured timer or production timeout recommendation.
 let guard;await Promise.race([bothFiles,new Promise((_,reject)=>{guard=setTimeout(()=>reject(new Error('file completion timeout')),5000);})]);clearTimeout(guard);
 const beforeRelease=[...trace];
 assert(beforeRelease.includes('request:A')&&beforeRelease.includes('request:B'));
 assert(beforeRelease.includes('file:A')&&beforeRelease.includes('file:B'));
 assert(!beforeRelease.some(line=>line.startsWith('response:')));
 trace.push('gate:release');release();
 const responses=await Promise.all([responseA,responseB]);
 assert.deepEqual(responses,['original local fixture:A','original local fixture:B']);
 const result=await fetch(base+'/block').then(r=>r.text());
 assert.equal(result,'199999990000000');
 // Drain to the timer callback, making no ordering claim between client completion and timer.
 for(let i=0;i<100&&!trace.includes('timer:callback');i++)await new Promise(r=>setTimeout(r,1));
 assert(trace.indexOf('timer:callback')>trace.indexOf('block:end'));
 const output={node:process.version,scope:'Local deterministic causal lab; explicit response gate, not a disk/throughput benchmark',waiting:{both_requests_and_file_callbacks_before_release:true,no_response_before_release:true,responses},blocking:{timer_runs_after_cpu_loop:true,checksum:result},trace,limits:['A/B request and file callback ordering may vary.','Gate is authored to make overlapping waiting observable; not actual slow storage.','No throughput, speedup, native worker utilization or production capacity measured.','No worker thread or second process experiment performed.']};
 console.log(JSON.stringify(output,null,2));
}finally{
 release();server.closeAllConnections();await new Promise(resolve=>server.close(resolve));await rm(dir,{recursive:true,force:true});
}
