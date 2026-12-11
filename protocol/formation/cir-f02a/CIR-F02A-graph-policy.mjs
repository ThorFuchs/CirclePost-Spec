// Design-only relationship oracle for synthetic graph recipes; not a protocol implementation.
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const graphs=JSON.parse(fs.readFileSync(new URL('graphs-local.json',import.meta.url),'utf8'));
function jcs(x){if(x===null||typeof x==='boolean'||typeof x==='string')return JSON.stringify(x);if(typeof x==='number'){assert(Number.isSafeInteger(x)&&x>=0);return String(x);}if(Array.isArray(x))return '['+x.map(jcs).join(',')+']';return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+jcs(x[k])).join(',')+'}';}
const h=(l,x)=>crypto.createHash('sha256').update(l+'\0','ascii').update(jcs(x),'utf8').digest('base64url');
const eq=(a,b)=>assert.equal(jcs(a),jcs(b));
const unique=a=>assert.equal(new Set(a).size,a.length);
const ordered=a=>{unique(a);eq(a,[...a].sort());};
function check(g){
 const M=g.manifest,I=h('CirclePost/formation/1/intended-manifest',M),B=g.boundRoster,bc=h('CirclePost/formation/1/bound-roster',B),s=g.start.body,F=s.issuedAt,E=s.expiresAt,D=g.descriptor,T=g.transcript;
 assert.equal(M.membershipPolicy,'fixed');assert.equal(M.formationProfile,'circlepost-formation-async-v1');assert(!('circleID' in M));
 assert.equal(M.humanExpiresAt,M.humanIssuedAt+604800);assert(F>=M.humanIssuedAt&&F<M.humanExpiresAt&&E===F+86400);
 const ids=M.slots.map(x=>x.slotID);assert(ids.length>=2&&ids.length<=8);ordered(ids);assert(ids.includes(M.initiatorSlotID));
 for(const x of M.slots)assert(Buffer.byteLength(x.displayLabel,'utf8')>=1&&Buffer.byteLength(x.displayLabel,'utf8')<=128&&!/[\x00-\x1f\x7f-\x9f]/u.test(x.displayLabel));
 const bindings=B.bindings;assert.equal(B.intendedManifestCommitment,I);eq(bindings.map(b=>b.acceptance.body.slotID),ids);
 const aa=bindings.map(b=>b.acceptance.body);unique(aa.map(a=>a.signerMemberID));for(const k of ['mlsSignatureKey','formationSigningKey','recipientKey'])unique(aa.map(a=>a[k]));unique(aa.map(a=>a.authorizationKey.publicKey));
 const scope=a=>{assert.equal(a.formationProfile,M.formationProfile);assert(!('circleID' in a));assert.equal(a.formationID,M.formationID);};
 const creator=M.creatorMemberID, byMember=new Map(aa.map(a=>[a.signerMemberID,a]));
 for(const b of bindings){const a=b.acceptance.body,t=b.attestation.body;scope(a);scope(t);assert.equal(a.intendedManifestCommitment,I);assert.equal(t.intendedManifestCommitment,I);assert.equal(t.signerMemberID,creator);assert.equal(t.memberID,a.signerMemberID);assert.equal(t.slotID,a.slotID);assert.equal(t.acceptanceCommitment,h('CirclePost/formation/1/acceptance',b.acceptance));assert(a.acceptedAt>=M.humanIssuedAt&&a.acceptedAt<=t.boundAt&&t.boundAt<=F&&t.boundAt<M.humanExpiresAt);
  if(a.slotID===M.initiatorSlotID){assert.equal(a.signerMemberID,creator);assert.equal(a.formationSigningKey,M.initiatorFormationSigningKey);assert.equal(a.recipientKey,M.initiatorRecipientKey);assert.equal(b.invitation,null);assert.equal(a.invitationCommitment,null);assert.equal(a.pairingTranscriptDigest,null);}
  else{assert.notEqual(a.signerMemberID,creator);const v=b.invitation.body;scope(v);assert.equal(v.signerMemberID,creator);assert.equal(v.intendedManifestCommitment,I);assert.equal(v.slotID,a.slotID);assert.equal(a.invitationCommitment,h('CirclePost/formation/1/invitation',b.invitation));assert.notEqual(a.pairingTranscriptDigest,null);assert(v.issuedAt>=M.humanIssuedAt&&v.issuedAt<=a.acceptedAt&&t.boundAt<v.expiresAt&&v.expiresAt<=M.humanExpiresAt);}
 }
 scope(s);assert.equal(s.signerMemberID,creator);assert.equal(s.intendedManifestCommitment,I);assert.equal(s.boundRosterCommitment,bc);const F0=h('CirclePost/formation/1/finalization-start',s);
 const roster=aa.map(a=>({memberID:a.signerMemberID,authorizationKey:a.authorizationKey})).sort((a,b)=>a.memberID<b.memberID?-1:a.memberID>b.memberID?1:0);
 eq(D,{formationProfile:M.formationProfile,formationID:M.formationID,deliveryOrigin:M.deliveryOrigin,creatorMemberID:creator,issuedAt:F,expiresAt:E,roster});
 const noncreator=roster.map(x=>x.memberID).filter(x=>x!==creator),offers=g.offers;eq(offers.map(o=>o.body.signerMemberID).sort(),noncreator);unique(offers.map(o=>o.body.keyPackageDigest));
 for(const o of offers){const b=o.body;scope(b);assert.equal(b.finalizationCommitment,F0);assert.equal(b.slotID,byMember.get(b.signerMemberID).slotID);assert(b.offeredAt>=F&&b.offeredAt<E);}
 const selected=offers.map(o=>({memberID:o.body.signerMemberID,offerCommitment:h('CirclePost/formation/1/offer',o)})).sort((a,b)=>a.memberID<b.memberID?-1:a.memberID>b.memberID?1:0);
 assert.equal(T.intendedManifestCommitment,I);assert.equal(T.boundRosterCommitment,bc);assert.equal(T.finalizationCommitment,F0);assert.equal(T.routingCommitment,h('CirclePost/1/routing-roster',D));eq(T.selectedOffers,selected);assert.equal(T.mlsGroupID,M.formationID);assert.equal(T.mlsEpoch,'1');
 const R=h('CirclePost/1/roster-commitment',{descriptor:D,formationContextCommitment:h('CirclePost/formation/1/formation-context',T)});
 eq(g.ready.map(r=>r.body.signerMemberID).sort(),roster.map(a=>a.memberID));
 for(const r of g.ready){const b=r.body,a=byMember.get(b.signerMemberID);scope(b);assert.equal(b.intendedManifestCommitment,I);assert.equal(b.rosterCommitment,R);assert.equal(b.groupContextDigest,T.groupContextDigest);assert.equal(b.slotID,a.slotID);assert.equal(b.formationSigningKey,a.formationSigningKey);assert(b.issuedAt>=F&&b.issuedAt<E);}
 eq(g.exporterContexts.map(x=>x.memberID).sort(),roster.map(x=>x.memberID));for(const c of g.exporterContexts)eq(c,{formationProfile:M.formationProfile,formationID:M.formationID,rosterCommitment:R,memberID:c.memberID});
}
for(const g of Object.values(graphs))check(g);
const mutations=[
 ['roster-reorder',g=>g.manifest.slots.reverse()],
 ['duplicate-slot',g=>g.manifest.slots[1].slotID=g.manifest.slots[0].slotID],
 ['wrong-human-window',g=>g.manifest.humanExpiresAt++],
 ['wrong-final-window',g=>g.start.body.expiresAt++],
 ['missing-binding',g=>g.boundRoster.bindings.pop()],
 ['duplicate-member',g=>g.boundRoster.bindings[1].acceptance.body.signerMemberID=g.boundRoster.bindings[0].acceptance.body.signerMemberID],
 ['wrong-attestation-link',g=>g.boundRoster.bindings[0].attestation.body.acceptanceCommitment=g.transcript.routingCommitment],
 ['extra-routing-member',g=>g.descriptor.roster.push(g.descriptor.roster[0])],
 ['missing-package-selection',g=>g.transcript.selectedOffers.pop()],
 ['wrong-epoch',g=>g.transcript.mlsEpoch='2'],
 ['incomplete-readiness',g=>g.ready.pop()],
 ['wrong-ready-context',g=>g.ready[0].body.rosterCommitment=g.transcript.routingCommitment],
 ['ready-at-expiry',g=>g.ready[0].body.issuedAt=g.start.body.expiresAt],
 ['client-circle-id',g=>g.boundRoster.bindings[0].acceptance.body.circleID=g.manifest.formationID],
 ['group-id-not-formation-id',g=>g.transcript.mlsGroupID=g.manifest.creatorMemberID]
];
for(const [name,mutate] of mutations){const g=structuredClone(graphs['3']);mutate(g);assert.throws(()=>check(g),{name:'AssertionError'},name);}
console.log('PASS: 4 synthetic graph relationship checks; 15 mutation rejections; no actual pairing/MLS/HPKE/state or provider qualification');
