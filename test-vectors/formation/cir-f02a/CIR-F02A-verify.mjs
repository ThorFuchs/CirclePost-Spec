// Independent Node verification of generated design fixtures; no production keys.
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const read = n=>JSON.parse(fs.readFileSync(new URL(n,import.meta.url),'utf8'));
const graphs=read('graphs-local.json'), expected=read('CIR-F02A-vectors.json');
function jcs(x){
 if(x===null||typeof x==='boolean'||typeof x==='string')return JSON.stringify(x);
 if(typeof x==='number'){assert(Number.isSafeInteger(x)&&x>=0&&!Object.is(x,-0));return String(x);}
 if(Array.isArray(x))return '['+x.map(jcs).join(',')+']';
 assert(typeof x==='object');return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+jcs(x[k])).join(',')+'}';
}
const raw=x=>Buffer.from(jcs(x),'utf8');
const digest=b=>crypto.createHash('sha256').update(b).digest('base64url');
const pre=(l,x)=>Buffer.concat([Buffer.from(l+'\0','ascii'),raw(x)]);
const h=(l,x)=>digest(pre(l,x));
function verify(r,pub){
 const spki=Buffer.concat([Buffer.from('302a300506032b6570032100','hex'),Buffer.from(pub,'base64url')]);
 assert(crypto.verify(null,pre('CirclePost/formation/1/sign/'+r.body.type,r.body),crypto.createPublicKey({key:spki,format:'der',type:'spki'}),Buffer.from(r.signature,'base64url')));
}
let signatures=0,commitments=0;
for(const [n,g] of Object.entries(graphs)){
 const M=g.manifest,I=h('CirclePost/formation/1/intended-manifest',M),B=h('CirclePost/formation/1/bound-roster',g.boundRoster),F0=h('CirclePost/formation/1/finalization-start',g.start.body),R0=h('CirclePost/1/routing-roster',g.descriptor),C=h('CirclePost/formation/1/formation-context',g.transcript),R=h('CirclePost/1/roster-commitment',{descriptor:g.descriptor,formationContextCommitment:C});
 const e=expected.checkpoints[n];for(const [k,v] of Object.entries({I,B,F0,R0,C,R})){assert.equal(e[k],v);commitments++;}assert.equal(e.graphDigest,digest(raw(g)));assert.equal(e.ready0PreimageDigest,digest(pre('CirclePost/formation/1/sign/ready',g.ready[0].body)));assert.equal(e.ready0Signature,g.ready[0].signature);assert.equal(e.provisionBytes,raw({...g.descriptor,formationContextCommitment:C,rosterCommitment:R}).length);
 const keyByMember=new Map(g.boundRoster.bindings.map(b=>[b.acceptance.body.signerMemberID,b.acceptance.body.formationSigningKey]));
 const creator=M.initiatorFormationSigningKey;
 assert.equal(keyByMember.get(M.creatorMemberID),creator);
 for(const b of g.boundRoster.bindings){if(b.invitation){verify(b.invitation,creator);signatures++;}verify(b.acceptance,keyByMember.get(b.acceptance.body.signerMemberID));verify(b.attestation,creator);signatures+=2;}
 verify(g.start,creator);signatures++;for(const r of [...g.offers,...g.ready]){verify(r,keyByMember.get(r.body.signerMemberID));signatures++;}
}
const sample={'\ue000':'BMP','\u{10000}':'supplementary',a:'e\u0301',b:'é'};assert.equal(raw(sample).toString('hex'),expected.unicodeCanonicalHex);
console.log(`PASS: independent Node verifier: ${commitments} commitments, ${signatures} Ed25519 signatures, 4 graph digests and UTF-16 witness; synthetic MLS only`);
