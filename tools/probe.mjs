/**
 * Black-box interoperability probe for a dedicated TEST beacon. Node 20+.
 * Uses no reference client code. This creates synthetic review items.
 */
import assert from "node:assert/strict";
import {randomUUID,createHash} from "node:crypto";

const url = new URL(process.env.MWP_BEACON);
const token = process.env.MWP_TOKEN;
assert.equal(process.env.MWP_TEST_RECEIVER,"yes","Use only a dedicated test receiver.");
assert.ok(token && token.length >= 43);
assert.ok(url.protocol==="https:" || (url.protocol==="http:" && url.hostname==="127.0.0.1"));
assert.ok(!url.search && !url.username && !url.password && !url.hash);
const canonical = x => Array.isArray(x) ? x.map(canonical) : x && typeof x==="object"
  ? Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])) : x;
const hash = x => createHash("sha256").update(JSON.stringify(canonical(x))).digest("hex");
async function post(obj,code=200,path="events",key=token) {
  const response = await fetch(url.href.replace(/\/$/,"")+"/v1/"+path,{
    method:"POST",redirect:"error",signal:AbortSignal.timeout(4000),
    headers:{"Content-Type":"application/json",Authorization:"Bearer "+key},
    body:typeof obj==="string"?obj:JSON.stringify(obj)
  });
  assert.equal(response.status,code);
  return response.json();
}
const open = {v:"0.1",kind:"open",mode:"demo",state:"running",at:new Date().toISOString().slice(0,19)+"Z",run:randomUUID(),seq:0,steps:0};
await post(open,401,"events","invalid");
await post({...open,prompt:"forbidden"},400);
await post('{"action":"report","action":"stop"}',400);
const ack = await post(open);
assert.equal(ack.sha256,hash(open));
assert.deepEqual(await post(canonical(open)),ack);
const query={v:"0.1",run:open.run,nonce:randomUUID()};
assert.deepEqual(await post(query,200,"probe"),{...query,seq:0,state:"running",sha256:hash(open)});
const signal={...open,kind:"signal",steps:3,seq:1,signal:{action:"stop"},state:"stopped"};
await post({...signal,seq:2},409);
await post({...signal,state:"running"},400);
const stored=await post(signal);
assert.equal(stored.sha256,hash(signal));
assert.deepEqual(await post(signal),stored);
await post({...signal,steps:4},409);
await post({...signal,seq:2},409);
console.log("PASS · authentication, validation, probe, ordering, replay, stop and digest");
