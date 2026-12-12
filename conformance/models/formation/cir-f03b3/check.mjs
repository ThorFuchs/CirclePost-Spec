// Design-only readiness (CP-FP-001 §§5.4.1, 5.6, 7.1) and product-boundary witness.
// Real Ed25519 signatures; synthetic epoch/exporter state, NOT an MLS engine.
import crypto from 'node:crypto';
import assert from 'node:assert/strict';

const results = [];
const P = 'circlepost-formation-async-v1';
const b64 = b => Buffer.from(b).toString('base64url');
const hash = b => b64(crypto.createHash('sha256').update(b).digest());
const sha = s => crypto.createHash('sha256').update(s).digest();
const jcs = x => x === null || typeof x === 'string' || typeof x === 'boolean' ? JSON.stringify(x)
  : typeof x === 'number' ? (assert(Number.isSafeInteger(x) && x >= 0), String(x))
  : Array.isArray(x) ? '[' + x.map(jcs).join(',') + ']'
  : '{' + Object.keys(x).sort().map(k => JSON.stringify(k) + ':' + jcs(x[k])).join(',') + '}';
const key = i => crypto.createPrivateKey({key:Buffer.concat([Buffer.from('302e020100300506032b657004220420','hex'),sha('CIR-F03B3-PUBLIC-TEST-KEY-'+i)]),format:'der',type:'pkcs8'});
const pub = k => crypto.createPublicKey(k);
const rawpub = k => crypto.createPublicKey(k).export({format:'der',type:'spki'}).subarray(-32);
const id = (kind,i) => b64(sha('CIR-F03B3-'+kind+'-'+i).subarray(0,16));
const pre = body => Buffer.concat([Buffer.from('CirclePost/formation/1/sign/ready\0','ascii'),Buffer.from(jcs(body),'utf8')]);
function witness(g,mem) { // SIMULATION ONLY; deliberately NOT RFC 9420 MLS-Exporter.
  return b64(crypto.createHmac('sha256',g.syntheticEpochSecret).update('CIR-F03B3-SYNTHETIC/'+jcs({formationProfile:P,circleID:g.circleID,formationID:g.formationID,rosterCommitment:g.R,memberID:mem.memberID})).digest());
}
function circle(n) {
  const members=Array.from({length:n},(_,i)=>({memberID:id('MEMBER',i),slotID:id('SLOT',i),sk:key(i)}));
  return {n,members,circleID:id('CIRCLE',n),formationID:id('FORMATION',n),I:hash('I/'+n),R:hash('R/'+n),context:hash('MLS-CONTEXT-SYNTHETIC/'+n),epoch:1,syntheticEpochSecret:sha('SYNTHETIC-NOT-MLS-'+n),F:1000,E:87400};
}
function sign(g,i,delta={}) {
  const m=g.members[i]; const body={type:'ready',formationProfile:P,circleID:g.circleID,formationID:g.formationID,signerMemberID:m.memberID,intendedManifestCommitment:g.I,rosterCommitment:g.R,slotID:m.slotID,groupContextDigest:g.context,formationSigningKey:b64(rawpub(m.sk)),issuedAt:g.F+1,exporterWitness:witness(g,m),...delta};
  return {body,signature:b64(crypto.sign(null,pre(body),m.sk))};
}
function verifyGroup(g,rows,{g01=true,g02=true,stopped=false,providerActive=false,ownConfirmation=false}={}) {
  if(!g01||!g02||stopped||g.epoch!==1)return 'BLOCK';
  const seen=new Set();
  for(const r of rows) {
    const b=r?.body; if(!b||b.type!=='ready'||b.formationProfile!==P||b.circleID!==g.circleID||b.formationID!==g.formationID||b.intendedManifestCommitment!==g.I||b.rosterCommitment!==g.R||b.groupContextDigest!==g.context||b.issuedAt<g.F||b.issuedAt>=g.E)return 'REJECT';
    const m=g.members.find(x=>x.memberID===b.signerMemberID);
    if(!m||m.slotID!==b.slotID||b.formationSigningKey!==b64(rawpub(m.sk))||b.exporterWitness!==witness(g,m))return 'REJECT';
    if(seen.has(m.memberID))return 'REJECT';
    const sig=Buffer.from(r.signature||'','base64url'); if(sig.length!==64||!crypto.verify(null,pre(b),pub(m.sk),sig))return 'REJECT';
    seen.add(m.memberID);
  }
  if(seen.size!==g.n)return 'INCOMPLETE';
  return providerActive&&ownConfirmation?'LOCAL_ACTIVE':'G03_READY';
}
function test(group,name,observed,expected){assert.deepEqual(observed,expected,group+'/'+name);results.push({group,id:name,expected,observed});}
for(const n of [2,3,5,8]) {
  const g=circle(n), all=g.members.map((_,i)=>sign(g,i)),gname='readiness-'+n;
  test(gname,'valid-complete',verifyGroup(g,all),'G03_READY');
  test(gname,'active-only-after-provider-and-confirmation',verifyGroup(g,all,{providerActive:true,ownConfirmation:true}),'LOCAL_ACTIVE');
  test(gname,'not-active-without-own-confirmation',verifyGroup(g,all,{providerActive:true}),'G03_READY');
  test(gname,'not-active-on-pending-provider',verifyGroup(g,all,{ownConfirmation:true}),'G03_READY');
  test(gname,'missing-signer',verifyGroup(g,all.slice(1)),'INCOMPLETE');
  test(gname,'duplicate-signer',verifyGroup(g,[...all.slice(0,-1),all[0]]),'REJECT');
  test(gname,'unbound-signer',verifyGroup(g,[...all.slice(0,-1),sign(g,0,{signerMemberID:id('ALIEN',0)})]),'REJECT');
  test(gname,'wrong-roster-commitment',verifyGroup(g,[...all.slice(0,-1),sign(g,n-1,{rosterCommitment:hash('other-R')})]),'REJECT');
  test(gname,'wrong-intended-manifest',verifyGroup(g,[...all.slice(0,-1),sign(g,n-1,{intendedManifestCommitment:hash('other-I')})]),'REJECT');
  test(gname,'wrong-context',verifyGroup(g,[...all.slice(0,-1),sign(g,n-1,{groupContextDigest:hash('other-group')})]),'REJECT');
  test(gname,'wrong-slot',verifyGroup(g,[...all.slice(0,-1),sign(g,n-1,{slotID:g.members[0].slotID})]),'REJECT');
  test(gname,'wrong-epoch-witness',verifyGroup(g,[...all.slice(0,-1),sign(g,n-1,{exporterWitness:hash('not-same-epoch')})]),'REJECT');
  test(gname,'forged-signature',verifyGroup(g,[...all.slice(0,-1),{...all.at(-1),signature:all[0].signature}]),'REJECT');
  test(gname,'expired-statement',verifyGroup(g,[...all.slice(0,-1),sign(g,n-1,{issuedAt:g.E})]),'REJECT');
  test(gname,'before-epoch-state',verifyGroup(g,all,{g02:false}),'BLOCK');
  test(gname,'missing-bound-roster',verifyGroup(g,all,{g01:false}),'BLOCK');
  test(gname,'local-stop-even-provider-active',verifyGroup(g,all,{stopped:true,providerActive:true,ownConfirmation:true}),'BLOCK');
  test(gname,'wrong-epoch',verifyGroup({...g,epoch:2},all),'BLOCK');
  const rec=all[0]; const cloned=structuredClone(rec); test(gname,'relay-preserves-original-signature',verifyGroup(g,[cloned,...all.slice(1)]),'G03_READY');
  const memberA=g.members[0],memberB=g.members.at(-1);
  const sharedWitnessForB=witness(g,memberB); // computed from shared epoch secret, regardless of sender key
  test(gname,'shared-group-derivability',sharedWitnessForB===all.at(-1).body.exporterWitness,true);
  const signatureWithoutB=crypto.sign(null,pre(all.at(-1).body),memberA.sk);
  test(gname,'shared-exporter-not-individual-signature',crypto.verify(null,pre(all.at(-1).body),pub(memberB.sk),signatureWithoutB),false);
}
const UX=[];
for(const n of [2,3,5,8]){
  const item={members:n,directPairings:n-1,qrScans:2*(n-1),pairTransfers:5*(n-1),finalizationTransfers:3*(n-1),readinessDeliveries:n*(n-1),totalProtectedTransfers:(n+8)*(n-1)}; UX.push(item);
  test('journey','counts-'+n,item.totalProtectedTransfers,item.pairTransfers+item.finalizationTransfers+item.readinessDeliveries);
  test('journey','only-initiator-pairing-'+n,item.directPairings,n-1);
}
const recovery={sameDeviceProcessRestart:'QUALIFIED_PERSISTENCE_REQUIRED',deviceReplacement:'BLOCKED_CR02',phoneLoss:'NEW_CIRCLE_ONLY_NOT_OLD_MEMBERSHIP',cloudHistory:'USER_HISTORY_ONLY_NO_MLS_KEYS',extraDevice:'NOT_ADMITTED',httpKeyRotation:'REQUIRES_CURRENT_KEY',freshCircle:'NO_AUTOMATIC_HISTORY_TRANSFER'};
for(const [id,value] of Object.entries(recovery))test('recovery',id,value,{sameDeviceProcessRestart:'QUALIFIED_PERSISTENCE_REQUIRED',deviceReplacement:'BLOCKED_CR02',phoneLoss:'NEW_CIRCLE_ONLY_NOT_OLD_MEMBERSHIP',cloudHistory:'USER_HISTORY_ONLY_NO_MLS_KEYS',extraDevice:'NOT_ADMITTED',httpKeyRotation:'REQUIRES_CURRENT_KEY',freshCircle:'NO_AUTOMATIC_HISTORY_TRANSFER'}[id]);
const counts=Object.fromEntries([...new Set(results.map(x=>x.group.split('-')[0]))].map(g=>[g,results.filter(x=>x.group.split('-')[0]===g).length]));
console.log(JSON.stringify({status:'REVIEW_WITNESS_NOT_MLS_OR_NATIVE_CONFORMANCE',nCases:results.length,counts,journey:UX,recovery,syntheticCrypto:'Actual Ed25519 signing and checking; synthetic shared exporter is HMAC NOT MLS; purpose is to demonstrate group-wide derivability and independent signature assurance limits.',cases:results,limits:['No RFC 9420 engine, real exporter_secret or actual MLS state checked','No native share/import, QR scanning, offline or UI event instrumentation','No durable rollback or provider test','No independent crypto signoff or product conformance PASS']},null,2));
