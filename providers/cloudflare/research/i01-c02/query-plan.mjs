// Execute EXPLAIN QUERY PLAN on the exact statements used by DeliveryStore.
// This proves index selection on the pinned local SQLite version, not physical
// Cloudflare latency, CPU limits, or unqualified deployment behavior.
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {STORAGE_QUERIES} from "../../src/delivery-store.mjs";
const db=new DatabaseSync(":memory:");
try{
 db.exec(readFileSync(new URL("../../schema.draft21.sql",import.meta.url),"utf8"));
 const plan=(query,params)=>db.prepare("EXPLAIN QUERY PLAN "+query).all(...params).map(row=>row.detail);
 const cases=[
  ["sameLength",[2,"10",129],/SEARCH messages USING (?:COVERING )?INDEX message_sequence_order/,1],
  ["longer",[2,129],/SEARCH messages USING (?:COVERING )?INDEX message_sequence_order/,1],
  ["capacityPrefix",[2,"10",65536,2,65536,65536,1],/SEARCH messages USING (?:COVERING )?INDEX message_sequence_order/,2],
  ["expiredMessage",[1800000000],/SEARCH messages USING (?:COVERING )?INDEX message_retention_time/,1],
  ["expiredNonce",[1800000000],/SEARCH request_nonces USING (?:COVERING )?INDEX request_nonce_expiry/,1],
  ["pruneNonce",[1800000000,128],/SEARCH request_nonces USING (?:COVERING )?INDEX request_nonce_expiry/,1]
 ];
 for(const [name,args,expected,minimum] of cases){
  const details=plan(STORAGE_QUERIES[name],args);
  assert(details.filter(line=>expected.test(line)).length>=minimum,JSON.stringify({name,details}));
  assert(!details.some(line=>/\bSCAN (messages|request_nonces)\b/.test(line)),JSON.stringify({name,details}));
  console.log(JSON.stringify({kind:"INDEX_RANGE_PLAN",name,details}));
 }
 console.log(JSON.stringify({kind:"C02_SQLITE_QUERY_PLAN_COMPLETE",node:process.version,sqlite:db.prepare("SELECT sqlite_version() AS v").get().v,queries:cases.map(x=>x[0]),actualCloudflarePhysicalWork:"NOT_RUN"}));
}finally{db.close();}
