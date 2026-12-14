#!/usr/bin/env node
/* Original actual-browser probe. No route interception, no provider or external write. */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
let chromium;
try { ({chromium} = require('playwright')); }
catch (_) { ({chromium} = require(path.resolve(__dirname, '../../../../code/web/node_modules/playwright'))); }
const output = process.argv[2] || path.join(__dirname, 'proof-results.json');
const python = process.env.CACHE_LAB_PYTHON || 'python3';
const server = spawn(python, [path.join(__dirname, 'cache_lab.py'), '--port', '0'], {stdio:['ignore','pipe','inherit']});
let browser;
async function start() {
  return new Promise((resolve, reject) => {
    let text=''; const timer=setTimeout(()=>reject(new Error('server startup timeout')),10000);
    server.once('error',reject);
    server.stdout.on('data', b=>{text+=b; if(text.includes('\n')){clearTimeout(timer);resolve(JSON.parse(text.split('\n')[0]));}});
  });
}
(async()=>{
  const started=await start();
  browser=await chromium.launch({channel:'chrome',headless:true});
  const report={observed_at:new Date().toISOString(),browser:await browser.version(),
    browser_channel:'chrome',python:started.python,platform:process.platform,
    method:'Fresh contexts; default same-origin Fetch; cache enabled; no routing; service workers blocked; loopback only.',
    limits:'One Chrome build. Not reload, hard reload, history/bfcache, CDN, privacy erasure, or a multi-browser claim.',cases:[]};
  for(const policy of ['fresh','validate','discard','versioned']){
    const context=await browser.newContext({serviceWorkers:'block'});
    const page=await context.newPage();
    const cdp=await context.newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled',{cacheDisabled:false});
    const network=[];
    cdp.on('Network.responseReceived',e=>{if(e.response.url.includes('/shopping'))network.push({kind:'response',url:new URL(e.response.url).pathname,status:e.response.status,fromDiskCache:!!e.response.fromDiskCache,fromServiceWorker:!!e.response.fromServiceWorker});});
    cdp.on('Network.responseReceivedExtraInfo',e=>network.push({kind:'wire-extra',status:e.statusCode}));
    await page.goto(started.url);
    const state=()=>page.evaluate(async()=>await(await fetch('/control/state',{cache:'no-store'})).json());
    const write=version=>page.evaluate(async version=>{const r=await fetch('/control/version',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({version})});if(!r.ok)throw Error('write failed');},version);
    const read=url=>page.evaluate(async url=>{const before=performance.now();const r=await fetch(url,{cache:'default'});return {url,status:r.status,body:await r.text(),etag:r.headers.get('etag'),cache_control:r.headers.get('cache-control'),elapsed_ms:performance.now()-before};},url);
    await write(1);
    const begin=(await state()).requests.length;
    const url=policy==='versioned'?'/versioned/shopping.v1.txt':`/${policy}/shopping.txt`;
    const t=Date.now();
    const first=await read(url); assert.equal(first.body,'milk\n');
    let reads=[first], checkpoints=[];
    if(policy==='fresh'){
      await write(2); const second=await read(url); reads.push(second);
      const after=await state(); checkpoints.push({name:'before_expiry',origin:after.origin,requests_since_start:after.requests.length-begin,elapsed_ms:Date.now()-t});
      assert.ok(Date.now()-t<2000,'freshness setup too slow; do not claim cache hit');
      assert.equal(second.body,'milk\n'); assert.equal(after.origin,'milk\nbread\n');assert.equal(after.requests.length-begin,1);
      await page.waitForTimeout(7100);
      reads.push(await read(url));assert.equal(reads[2].body,'milk\nbread\n');
    }else if(policy==='validate'){
      reads.push(await read(url));await write(2);reads.push(await read(url));
      assert.equal(reads[1].body,'milk\n');assert.equal(reads[1].status,200);assert.equal(reads[2].body,'milk\nbread\n');
    }else if(policy==='discard'){
      reads.push(await read(url));assert.equal(reads[1].body,'milk\n');
    }else{
      await write(2);reads.push(await read(url));reads.push(await read('/versioned/shopping.v2.txt'));
      assert.equal(reads[1].body,'milk\n');assert.equal(reads[2].body,'milk\nbread\n');
    }
    const requests=(await state()).requests.slice(begin);
    const statuses=requests.map(r=>r.status);
    assert.deepEqual(statuses,policy==='validate'?[200,304,200]:[200,200]);
    assert.deepEqual(requests.map(r=>r.body_bytes), policy==='validate'?[5,0,11]:policy==='discard'?[5,5]:[5,11]);
    if(policy==='discard')assert.ok(requests.every(r=>r.if_none_match===null));
    if(policy==='fresh'||policy==='validate')assert.equal(requests.at(-1).if_none_match,first.etag);
    if(policy==='validate'){assert.equal(requests[1].body_bytes,0);assert.equal(requests[1].if_none_match,first.etag);}
    if(policy==='versioned')assert.deepEqual(requests.map(r=>r.path),['/versioned/shopping.v1.txt','/versioned/shopping.v2.txt']);
    report.cases.push({policy,reads,checkpoints,server_requests:requests,network});
    await context.close();
  }
  fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({verdict:'PASS',browser:report.browser,cases:report.cases.map(c=>({policy:c.policy,statuses:c.server_requests.map(r=>r.status),bodies:c.reads.map(r=>r.body)})),output},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close();server.kill('SIGTERM');});
