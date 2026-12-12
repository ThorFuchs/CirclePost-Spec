// Formation DESIGN suite. No MLS engine, native storage or live Provider.
import assert from 'node:assert/strict';
import {readFileSync,copyFileSync,mkdtempSync,cpSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {createHash,createPublicKey,verify} from 'node:crypto';
import {canonical,syntheticCircle,signedRequest} from '../conformance/http-probes.mjs';
import {validateNamed,strictJSON} from '../conformance/wire-policy.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p));
const run=(exe,args,opts={})=>{
 const r=spawnSync(exe,args,{cwd:root,encoding:'utf8',timeout:90000,maxBuffer:4*1024*1024,...opts});
 if(r.status!==0||r.error)throw new Error('design child failed: '+args[0]+'\n'+(r.stderr||r.stdout||String(r.error)));
 return r.stdout;
};
const python=process.env.CIR_PYTHON||'python3';
const a='test-vectors/formation/cir-f02a/';
const tmp=mkdtempSync(join(tmpdir(),'cir-successor-'));
try{
 cpSync(resolve(root,a),tmp,{recursive:true});
 // Regenerate in scratch only. Assert exact committed recipes and graph values.
 const script=join(tmp,'CIR-F02A-check.py');
 console.log(run(python,[script]).trim());
 console.log(run(python,[script,'--generate']).trim());
 for(const n of ['CIR-F02A-wire-schema.json','CIR-F02A-vectors.json'])
   assert.deepEqual(JSON.parse(readFileSync(join(tmp,n))),json(a+n));
 assert.deepEqual(JSON.parse(readFileSync(join(tmp,'graphs-local.json')))['2'],json(a+'CIR-F02A-two-member-graph.json'));
 console.log(run(process.execPath,[join(tmp,'CIR-F02A-verify.mjs')]).trim());
 console.log(run(process.execPath,[join(tmp,'CIR-F02A-graph-policy.mjs')]).trim());
 console.log(run(python,[resolve(root,'tools/validate-successor-schemas.py'),join(tmp,'graphs-local.json')]).trim());
} finally{rmSync(tmp,{recursive:true,force:true});}
const api=json('schemas/openapi/circlepost-v1.json');
const fixture=json('test-vectors/fixtures/formation-async-v1.json'),p=json('test-vectors/fixtures/circle-provision.json'),reg=json('test-vectors/fixtures/circle-provision-provider-regression.json');
const h=(label,o)=>createHash('sha256').update(label+'\0'+canonical(o)).digest('base64url');
assert.deepEqual(p,fixture.provision);
assert.deepEqual(strictJSON(read('test-vectors/fixtures/circle-provision.jcs.json')),p);
assert.equal(read('test-vectors/fixtures/circle-provision.jcs.json').toString('utf8'),canonical(p));
for(const body of [p,reg]){
 validateNamed(api,'CircleProvision',body);
 const {formationContextCommitment:C,rosterCommitment:R,...D}=body;
 assert.equal(R,h('CirclePost/1/roster-commitment',{descriptor:D,formationContextCommitment:C}));
 assert.equal(D.formationProfile,'circlepost-formation-async-v1');
}
assert.equal(reg.roster.length,3);
assert.equal(reg.formationContextCommitment,createHash('sha256').update('CIR-F03B4 provider-only regression context; NOT MLS').digest('base64url'));
// Real fresh RFC9421 Ed25519 primitive witnesses on the provision and confirmation.
const b=syntheticCircle('https://delivery.example',1796212800);
const vectors=[[b.a,'PUT',b.path,b.provision],[b.a,'POST',b.path+'/activation',b.confirmation],[b.b,'POST',b.path+'/activation',b.confirmation],[b.b,'POST',b.path+'/formation-abort',b.confirmation]];
for(const [member,method,path,body] of vectors){
 const bytes=Buffer.from(canonical(body));
 const req=signedRequest(b.D.deliveryOrigin,path,method,member,bytes,null,b.D.issuedAt);
 const params=req.headers['Signature-Input'].slice(4);
 const base=['"@method": '+method,'"@target-uri": '+req.url,'"circlepost-member-id": '+member.memberID,'"content-digest";sf: '+req.headers['Content-Digest'],'"content-type": application/json','"@signature-params": '+params].join('\n');
 const pk=createPublicKey({key:Buffer.concat([Buffer.from('302a300506032b6570032100','hex'),Buffer.from(member.authorizationKey.publicKey,'base64url')]),format:'der',type:'spki'});
 const sig=Buffer.from(req.headers.Signature.slice(5,-1),'base64');
 assert.equal(req.headers['Content-Digest'],'sha-256=:'+createHash('sha256').update(bytes).digest('base64')+':');
 assert(verify(null,Buffer.from(base),pk,sig));
 assert(!verify(null,Buffer.from(base.replace(req.url,req.url+'/other')),pk,sig));
}
for(const [dir,src,result] of [
 ['cir-f03b2','check.mjs','result.json'],
 ['cir-f03b2','edge-check.mjs','edge-result.json'],
 ['cir-f03b3','check.mjs','result.json']
]){
 const prefix='conformance/models/formation/'+dir+'/';
 assert.deepEqual(JSON.parse(run(process.execPath,[resolve(root,prefix+src)])),json(prefix+result));
}
console.log('PASS successor formation design: exact F02A 2/3/5/8 graphs, schema roots, canonical provision, 4 real synthetic-scope HTTP signature witnesses, and exact F03B-2/3 models. No actual MLS, HPKE carrier, native state or Provider qualification.');
