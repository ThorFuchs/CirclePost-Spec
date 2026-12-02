// Synthetic contract/state tests only. No real MLS engine, parser, native
// storage or interoperability is exercised. All engine result facts below
// are invented inputs to the policy oracle, never cryptographic evidence.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import {PROFILE,authenticatedData,validKeyPackageWindow,generationAllowed,createState,observeHead,prepareOutbound,retryBytes,acceptReceipt,integrate,abandon} from "../protocol/conformance/mls-policy.mjs";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const fixture=await read("protocol/fixtures/circle-mls-profile.json"),formation=await read("protocol/fixtures/formation-v1.json"),manifest=await read("protocol/conformance/manifest.json");
const {status,aadVector,...profile}=fixture;
assert.equal(status,"synthetic-profile-contract-not-MLS");assert.deepEqual(profile,PROFILE);
assert.equal(formation.invitation.mlsVersion,1);assert.equal(formation.invitation.cipherSuite,1);
assert.equal(authenticatedData(aadVector).toString("utf8"),aadVector.expectedUTF8);
assert.equal(authenticatedData(aadVector).toString("hex"),aadVector.expectedHex);
assert.equal(PROFILE.maxPastEpochs,0);assert.equal(PROFILE.maxSkippedGenerationKeys,0);
const core=await read("protocol/fixtures/capabilities-core.json");assert.equal(PROFILE.maxMessageBytes,core.limits.maxMessageBytes);
assert.equal(PROFILE.maxKeyPackageLifetimeSeconds,core.limits.pendingFormationSeconds);
assert.equal(manifest.cases.filter(c=>c.suite==="client-mls").length,20);
assert.equal(manifest.cases.filter(c=>c.id.startsWith("CDA-M")&&c.evidenceRequired==="client-integration"&&!c.automatedProbe).length,13);

const id=n=>Buffer.alloc(16,n).toString("base64url"),key=n=>Buffer.alloc(32,n).toString("base64url");
const origin="https://provider.example",circleID=id(99),A=id(1),B=id(2),C=id(3),D=id(4);
const roster=[A,B,C,D].map((memberID,i)=>({memberID,mlsSignatureKey:key(i+20),cdaKey:key(i+40)}));
const member=m=>roster.find(x=>x.memberID===m);
const scope=m=>({origin,circleID,memberID:m});
const init=(m,rs=roster)=>createState(scope(m),rs);
const time=1796200000;
const msg=n=>"m1."+time+"."+id(n);
let bindingNegatives=0,formationBounds=0,ratchetBounds=0;
for(const change of [{origin:"http://provider.example"},{origin:origin+"/"},{origin:origin+":443"},{origin:"https://PROVIDER.example"},{circleID:id(99)+"="},{memberID:id(1).slice(0,21)+"B"},{messageID:"m1.01."+id(7)},{messageID:"m1.9007199254740992."+id(7)},{messageID:msg(7)+"\n"}]){
 assert.throws(()=>authenticatedData({...aadVector,...change}));bindingNegatives++;
}
for(const change of [{origin:"https://other.example"},{circleID:id(98)},{memberID:B},{messageID:msg(8)}]){
 assert(!authenticatedData({...aadVector,...change}).equals(authenticatedData(aadVector)));bindingNegatives++;
}
const kp={notBefore:time,notAfter:time+86400,invitationExpiresAt:time+86400,now:time,clockTrusted:true};
for(const [change,expected] of [[{},true],[{now:time+86399},true],[{now:time+86400},false],[{now:time-1},false],[{notAfter:time+86401,invitationExpiresAt:time+86401},false],[{invitationExpiresAt:time+86399},false],[{clockTrusted:false},false],[{now:time+.5},false],[{notBefore:time+1},false]]){
 assert.equal(validKeyPackageWindow({...kp,...change}),expected);formationBounds++;
}
for(const rs of [[roster[0]],[...roster,roster[1]],[roster[0],roster[0]],[roster[0],{...roster[1],mlsSignatureKey:roster[1].cdaKey}],[roster[0],{...roster[1],mlsSignatureKey:roster[0].mlsSignatureKey}],[roster[0],{...roster[1],cdaKey:roster[0].mlsSignatureKey}]]){
 assert.throws(()=>init(A,rs));formationBounds++;
}
assert.throws(()=>init(id(9)));formationBounds++;
for(const [next,g,expected] of [[0,0,true],[0,1024,true],[0,1025,false],[1,0,false],[4095,4095,true],[4095,4096,false],[4096,4096,false],[0,4294967295,false],[-1,0,false],[0,-1,false],[0,1.5,false]]){
 assert.equal(generationAllowed(next,g),expected);ratchetBounds++;
}
const sha=e=>createHash("sha256").update(Buffer.from(e.payload,"base64url")).digest("base64url");
function record(who,n,kind="application",epoch="1",generation=0,rs=roster){
 const messageID=msg(n),aad=authenticatedData({origin,circleID,memberID:who,messageID}).toString("utf8");
 const wire={version:1,format:2,groupID:circleID,epoch,kind,aad};
 // This is a label, NOT serialized MLS data. The proof is synthetic.
 const entry={messageID,senderMemberID:who,payload:Buffer.from("synthetic-"+n+"-"+kind).toString("base64url"),wire};
 const proof={verified:true,senderMemberID:who,signatureKey:member(who).mlsSignatureKey,epoch,kind,aad,generation};
 if(kind==="commit")Object.assign(proof,{proposalCount:0,hasPath:true,freshPath:true,extensionsEmpty:true,nextEpoch:String(BigInt(epoch)+1n),resultingRoster:structuredClone(rs)});
 return {entry,proof};
}
const head=(s,h,state="active",floor="1",closedAt=time)=>observeHead(s,{state,head:h,retentionFloor:floor,...(state==="closed"?{closedAt}:{})});
const at=(r,seq)=>({...r.entry,sequence:String(seq)});
const process=(s,r,seq,proof=r.proof)=>integrate(s,at(r,seq),proof);
function blockedAt(s,r,seq,proof=r.proof){
 const old=structuredClone(s),n=process(s,r,seq,proof);
 assert(n.blocked);assert.equal(n.cursor,s.cursor);assert.equal(n.epoch,s.epoch);
 assert.deepEqual(n.outcomes,s.outcomes);assert.deepEqual(n.send,s.send);assert.deepEqual(n.receive,s.receive);
 assert.equal(retryBytes(n),null);assert.deepEqual(s,old);
 return n;
}
// A locally staged Commit is never merged at creation or on an Append receipt.
const ca=record(A,10,"commit"),cb=record(B,11,"commit");
let s=init(A);
const pre=structuredClone(s);
s=prepareOutbound(s,ca.entry,ca.proof);assert.deepEqual(pre,init(A));
assert.equal(s.epoch,"1");assert.equal(s.cursor,"0");assert.equal(s.send.commit,1);assert.equal(s.outbox.stagedCommit,true);
assert.equal(retryBytes(pre),null);assert.deepEqual(retryBytes(s),{messageID:ca.entry.messageID,payload:ca.entry.payload});
const staged=structuredClone(s);assert.deepEqual(retryBytes(staged),retryBytes(s)); // synthetic restart
s=acceptReceipt(s,{messageID:ca.entry.messageID,digest:sha(ca.entry),sequence:"1"});
assert.equal(s.epoch,"1");assert.equal(s.cursor,"0");assert.equal(s.outbox.receiptSequence,"1");
s=head(s,"1");s=process(s,ca,1,undefined);
assert.equal(s.epoch,"2");assert.equal(s.cursor,"1");assert.equal(s.outbox,null);assert.equal(s.outcomes[0].kind,"own-commit");
assert.equal(s.send.commit,0);assert.equal(s.liveSecrets,true);
assert.deepEqual(acceptReceipt(s,{messageID:ca.entry.messageID,digest:sha(ca.entry),sequence:"1"}),s);

// Both possible log orders, on every member of two- and four-peer rosters.
// A/B stage independently. A/B exact own echo uses local witness, not a
// fabricated peer-engine decryption result. Losing Commit is unverified stale.
let competingOrders=0;
for(const rs of [roster.slice(0,2),roster]){
 for(const order of [[A,B],[B,A]]){
   const rr={ [A]:record(A,10,"commit","1",0,rs),[B]:record(B,11,"commit","1",0,rs) };
   const states=rs.map(m=>{
      let x=init(m.memberID,rs);
      if(rr[m.memberID])x=prepareOutbound(x,rr[m.memberID].entry,rr[m.memberID].proof);
      x=head(x,"2");
      x=process(x,rr[order[0]],1);
      assert.equal(x.blocked,null);assert.equal(x.epoch,"2");assert.equal(x.cursor,"1");assert.equal(x.outbox,null);
      x=process(x,rr[order[1]],2,{verified:false});
      assert.equal(x.blocked,null);assert.equal(x.epoch,"2");assert.equal(x.cursor,"2");
      assert.equal(x.incomplete,true);assert.equal(x.outcomes.at(-1).kind,"stale-unverified");assert.equal(x.outcomes.at(-1).authenticated,false);
      return x;
   });
   assert(states.every(x=>x.epoch==="2"&&x.cursor==="2"));competingOrders++;
 }
}
// Application vs Commit race. A prepared message is retained as uncertain
// if peer Commit wins, and no new transmission or local integration follows.
const appA=record(A,12),peerOld=record(B,13);
let x=prepareOutbound(init(A),appA.entry,appA.proof);
x=head(x,"3");x=process(x,cb,1);assert.equal(x.epoch,"2");assert.equal(retryBytes(x),null);
assert(x.outcomes.some(o=>o.kind==="superseded-uncertain"&&o.messageID===appA.entry.messageID));
x=process(x,appA,2);x=process(x,peerOld,3);assert.equal(x.cursor,"3");assert.equal(x.epoch,"2");assert.equal(x.incomplete,true);
assert.equal(x.outcomes.filter(o=>o.kind==="stale-unverified").length,2);
assert(!x.outcomes.some(o=>o.kind==="own-application"));
let y=head(init(A),"2");
y=process(y,peerOld,1);y=process(y,cb,2);assert.equal(y.epoch,"2");assert.equal(y.cursor,"2");assert(!y.incomplete);

// Preparation and cursor changes are immutable values; committing the
// returned state is a caller obligation. No actual durable I/O is tested.
let own=prepareOutbound(init(A),appA.entry,appA.proof);assert.equal(own.send.application,1);
assert.throws(()=>prepareOutbound(own,record(A,14).entry,record(A,14).proof));
assert.deepEqual(retryBytes(own),retryBytes(structuredClone(own)));
own=head(own,"1");const before=structuredClone(own);
let done=process(own,appA,1);
assert.deepEqual(own,before);assert.equal(done.cursor,"1");assert.equal(done.outcomes[0].kind,"own-application");
assert.equal(done.send.application,1);assert.equal(done.outbox,null);
assert.equal(process(structuredClone(done),appA,1).blocked,"blocked-entry"); // old sequence cannot integrate twice
assert.equal(done.outcomes.length,1);
assert.equal(acceptReceipt(done,{messageID:appA.entry.messageID,digest:sha(appA.entry),sequence:"2"}).blocked,"invalid-receipt");
const nextOwn=record(A,15,"application","1",1);done=prepareOutbound(done,nextOwn.entry,nextOwn.proof);assert.equal(done.send.application,2);
assert.deepEqual(acceptReceipt(done,{messageID:appA.entry.messageID,digest:sha(appA.entry),sequence:"1"}),done);
assert.equal(acceptReceipt(done,{messageID:appA.entry.messageID,digest:sha(appA.entry),sequence:"3"}).blocked,"invalid-receipt");
assert.equal(acceptReceipt(done,{messageID:msg(95),digest:sha(appA.entry),sequence:"3"}).blocked,"invalid-receipt");

// Current invalid, future, mismatched AAD/sender and disallowed Commit
// must block without advancing cursor or applying a partial change.
let blockingCases=0;
const base=head(init(A),"1"),incoming=record(B,20),goodCommit=record(B,21,"commit");
for(const v of [{verified:false},{...incoming.proof,signatureKey:member(A).mlsSignatureKey},{...incoming.proof,senderMemberID:C},{...incoming.proof,aad:"wrong"},{...incoming.proof,generation:1025}]){
 blockedAt(base,incoming,1,v);blockingCases++;
}
for(const patch of [{proposalCount:1},{hasPath:false},{freshPath:false},{extensionsEmpty:false},{nextEpoch:"3"},{resultingRoster:roster.slice(0,3)},{resultingRoster:roster.map(x=>x.memberID===B?{...x,mlsSignatureKey:key(90)}:x)}]){
 blockedAt(base,goodCommit,1,{...goodCommit.proof,...patch});blockingCases++;
}
for(const patch of [{version:2},{format:1},{groupID:id(100)},{kind:"proposal"},{epoch:"2"},{epoch:"01"},{epoch:"18446744073709551616"}]){
 blockedAt(base,{...incoming,entry:{...incoming.entry,wire:{...incoming.entry.wire,...patch}}},1);blockingCases++;
}
blockedAt(base,{...incoming,entry:{...incoming.entry,messageID:msg(22)}},1);blockingCases++;
blockedAt(base,{...incoming,entry:{...incoming.entry,payload:Buffer.alloc(65537).toString("base64url")}},1);blockingCases++;
blockedAt(base,{...incoming,entry:{...incoming.entry,payload:""}},1);blockingCases++;
blockedAt(base,appA,1);blockingCases++; // no local own-echo witness
blockedAt(head(init(A),"2"),incoming,2);blockingCases++;
const fakeOwn=prepareOutbound(init(A),appA.entry,appA.proof);
blockedAt(head(fakeOwn,"1"),{...appA,entry:{...appA.entry,payload:Buffer.from("different").toString("base64url")}},1);blockingCases++;
blockedAt(head(acceptReceipt(fakeOwn,{messageID:appA.entry.messageID,digest:sha(appA.entry),sequence:"2"}),"2"),appA,1);blockingCases++;
assert.throws(()=>prepareOutbound(head(init(A),"1"),appA.entry,appA.proof));
const gap=head(init(A),"3","active","2");assert.equal(gap.blocked,"retention-gap");assert(gap.incomplete);assert.equal(gap.cursor,"0");
assert.equal(process(gap,incoming,1).cursor,"0");
const generationJump=record(B,23,"application","1",1024);
let gen=process(head(init(A),"2"),generationJump,1);assert.equal(gen.receive[B].application,1025);
blockedAt(gen,record(B,24,"application","1",1024),2);blockingCases++;
// Exact decimal cursor beyond 2^53 and uint64 MLS epoch boundary.
let large=init(A);large.cursor="9007199254740993";large.head=large.cursor;
large=head(large,"9007199254740994","active","9007199254740994");
large=process(large,incoming,"9007199254740994");assert.equal(large.cursor,"9007199254740994");assert(!large.blocked);
let high=init(A);high.epoch="18446744073709551615";high=head(high,"1");
blockedAt(high,record(B,25,"commit",high.epoch),1);blockingCases++;

// Closure stops sends immediately, but preserves an already staged exact
// own echo until the retained log drains; then erases operational state.
let closed=prepareOutbound(init(A),ca.entry,ca.proof);closed=head(closed,"1","closed");
assert.equal(retryBytes(closed),null);assert(closed.liveSecrets);
assert.throws(()=>prepareOutbound(closed,appA.entry,appA.proof));
const sticky=head(closed,"0","active");assert.deepEqual(sticky,closed);
closed=process(closed,ca,1);assert.equal(closed.epoch,"2");assert.equal(closed.cursor,"1");assert.equal(closed.liveSecrets,false);assert.equal(closed.outbox,null);
assert.deepEqual(closed.send,{});assert.deepEqual(closed.receive,{});assert.equal(closed.closure.finalHead,"1");
assert.deepEqual(head(closed,"1","closed"),closed);assert(head(closed,"2","closed").blocked);
const emptyClosed=head(init(A),"0","closed");assert(!emptyClosed.liveSecrets);assert.equal(emptyClosed.cursor,"0");
const abandoned=abandon(fakeOwn);assert.equal(abandoned.liveSecrets,false);assert.equal(retryBytes(abandoned),null);assert(abandoned.outcomes.some(o=>o.kind==="abandoned-uncertain"));
assert.equal(process(abandoned,incoming,1).cursor,"0");
console.log("PASS CDA-MLS-001 synthetic policy: exact suite/AAD fixture, "+bindingNegatives+" binding negatives/differences, "+formationBounds+" formation/lifetime bounds, "+ratchetBounds+" generation boundaries, "+competingOrders+" two-/four-peer competing-Commit orders, "+blockingCases+" blocking-entry cases; durable-preparation and receipt/echo model, stale/incomplete outcomes, exact large cursor, sticky closure and drain.");
console.log("NOT_RUN actual RFC MLS cryptographic messages, KeyPackage/Welcome/epoch authenticator, engine vectors, native Swift/Kotlin integration, crash-safe native storage, secret erasure, independent interop/security qualification.");
