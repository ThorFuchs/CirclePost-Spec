// Case adapters: what the catalogue cases of the Core say about a Delivery
// Service, as far as HTTP and a test clock can show it. An adapter observes. A
// case stays NOT_RUN until an independent review accepts evidence for it
// (CP-CF-001 §3 and §6). Every Core case has an adapter here or a reason below.
import {isDeepStrictEqual as same} from "node:util";
import {ObservationError,check,expect,expectAny,newKey,newMember,randomID,sha256} from "./case-client.mjs";
import {checkDiscovery} from "./http-probes.mjs";
const text=s=>Buffer.from(s);
const DAY=86400;
const failed=[401,"authentication_failed"],inactive=[403,"authorization_key_inactive"];
const gone=[[404,"resource_not_found"],failed]; // after retirement of the keys the answer is the generic 401
/** Everything of a problem but the parts that may differ per request. */
const problem=r=>{const {requestID,instance,...rest}=r.json??{};return rest;};

export const ADAPTERS=[
{id:"discovery",cases:["CP-G001","CP-R001","CP-W006","CP-V006","CP-V007","CP-E001"],
 shows:"The declaration names this edition, the Core features, the limits and the retention, and offers no Welcome or receipt feature.",
 async run(x,{fixture,version}){
  const r=expect(await x.send({method:"GET",path:"/v1/capabilities",lines:[["Cache-Control","no-store, no-cache"]]}),200);
  checkDiscovery(r.json,fixture,version);
  const all=[...r.json.supportedCoreFeatures,...r.json.supportedOptionalFeatures];
  check(same(r.json.welcomeDelivery,{supported:false})&&!all.some(f=>/welcome|receipt|acknowledg|cursor/.test(f)),"a Welcome or receipt feature is declared");
 }},
{id:"unassigned-routes",cases:["CP-W007","CP-E002","CP-G008"],
 shows:"Welcome, receipt, cursor and member routes give one identical 404, with and without a valid proof, for unknown and active Circles.",
 async run(x){
  const c=await x.active(),seen=[];
  for(const circle of [c.path,"/v1/circles/"+randomID()])for(const tail of ["/welcomes","/welcomes/","/receipts","/messages/receipts","/acks","/cursors","/read-markers"])
   for(const method of ["GET","POST","PUT","DELETE"])seen.push(expect(await x.send({method,path:circle+tail}),404,"resource_not_found"));
  for(const tail of ["/welcomes","/receipts","/members","/members/"+randomID()])for(const method of ["GET","POST","DELETE"])
   seen.push(expect(await x.signed(c.creator,method,c.path+tail),404,"resource_not_found"));
  check(seen.every(r=>same(problem(r),problem(seen[0]))),"the 404 answers differ");
  expect(await x.head(c,c.creator),200);
 }},
{id:"formation",cases:["CP-G003","CP-G006","CP-F001","CP-F006","CP-G028","CP-G004","CP-F004","CP-G005","CP-G007"],
 shows:"A Circle becomes active only after every member has confirmed the same roster. Repeats return the same CircleID and change no count, other contents conflict.",
 async run(x){
  const c=await x.pending(3),[a,b,d]=c.members;
  const again=expect(await x.provision(c),200).json;check(again.circleID===c.circleID&&again.confirmationsReceived===0,"the repeated provision changed the Circle");
  const other=x.newCircle(3,{members:c.members});
  expect(await x.provision(c,{body:x.json({...other.body,formationID:c.D.formationID})}),409,"circle_conflict");
  expect(await x.activate(c,a,{body:x.json({...c.confirmation,rosterCommitment:other.confirmation.rosterCommitment})}),409,"roster_commitment_conflict");
  for(const [m,n] of [[a,1],[a,1],[b,2],[b,2]]){const s=expect(await x.activate(c,m),202).json;check(s.state==="pending"&&s.confirmationsReceived===n,"wrong count of confirmations");}
  const s=expect(await x.activate(c,d),200).json;
  check(s.state==="active"&&s.confirmationsReceived===3&&s.circleID===c.circleID&&s.rosterCommitment===c.confirmation.rosterCommitment,"wrong active status");
  expect(await x.provision(c),200);
  const h=expect(await x.head(c,a),200).json;check(h.head==="0"&&h.retentionFloor==="1"&&h.state==="active","wrong empty log");
 }},
{id:"formation-refused",cases:["CP-F002","CP-F003","CP-A015","CP-Q001","CP-A001","CP-C005"],
 shows:"Rosters of 2 and 8 members work. Duplicate keys or members, a wrong order, 1 or 9 members, and a proof by anyone but the creator are refused and leave nothing behind.",
 async run(x){
  // The key of a first provision comes from its content, so wrong content can also be an unverifiable proof.
  const refuse=async(c,o)=>expectAny(await x.provision(c,o),[400,"invalid_request"],[422,"semantic_error"],failed);
  await x.active(8);await x.active(2);
  await refuse(x.newCircle(1));await refuse(x.newCircle(9));
  await refuse(x.newCircle(3,{roster:r=>[r[1],r[0],r[2]]}));
  const twice=newMember();
  await refuse(x.newCircle(3,{members:[newMember(),twice,twice]}));
  await refuse(x.newCircle(2,{members:[twice,{...twice,memberID:randomID(),keyID:randomID()}]}));
  const c=x.newCircle(2);await refuse(c,{body:x.json({...c.body,creatorMemberID:randomID()}),who:c.creator});
  expectAny(await x.provision(c,{who:c.members[1]}),failed,[403,"member_not_authorized"],inactive);
  expect(await x.provision(c,{privateKey:newKey().privateKey}),...failed);
  expect(await x.provision(c),201); // the refusals reserved nothing
 }},
{id:"formation-replay",cases:["CP-F005","CP-G010"],
 shows:"A repeated proof is refused, a new proof for the same content is accepted, and an unknown formation gets the generic 401.",
 async run(x){
  const c=x.newCircle(),first=x.prepare(c.creator,"PUT",c.formation,{body:x.json(c.body)});
  expect(await x.activate(c,c.members[1]),...failed);
  expect(await x.send(first),201);expect(await x.send(first),401,"nonce_replayed");expect(await x.provision(c),200);
 }},
{id:"pending-gate",cases:["CP-G022","CP-F008","CP-A016"],
 shows:"Before activation a member can neither read, append, rotate a key nor leave, and only the creator can repeat the provision.",
 async run(x){
  const c=await x.pending(),[a,b]=c.members;
  expect(await x.head(c,a),...inactive);expect(await x.fetch(c,a),...inactive);expect(await x.append(c,a,0,text("x")),...inactive);
  expect(await x.leave(c,a),...inactive);expect(await x.register(c,a,newKey()),...inactive);
  expect(await x.provision(c,{who:b}),403,"member_not_authorized","authorization_key_inactive");
  expect(await x.activate(c,a),202);expect(await x.activate(c,b),200);
 }},
{id:"formation-deadline",cases:["CP-F011"],
 shows:"A start in the future and a window other than 24 hours are refused as wrong, an elapsed window as expired, all before anything is stored.",
 async run(x){
  const t=x.now();
  expect(await x.provision(x.newCircle(2,{issuedAt:t+600})),422,"semantic_error");
  expect(await x.provision(x.newCircle(2,{issuedAt:t-10,expiresAt:t-10+DAY+1})),422,"semantic_error");
  expect(await x.provision(x.newCircle(2,{issuedAt:t-10,expiresAt:t-10+DAY-1})),422,"semantic_error");
  expect(await x.provision(x.newCircle(2,{issuedAt:t-DAY-5})),410,"formation_expired");
 }},
{id:"formation-race",cases:["CP-F007"],
 shows:"Two last confirmations at the same time activate the Circle exactly once, and confirmations against an abort have one winner. No crash is injected.",
 async run(x){
  const c=await x.pending(3),[a,b,d]=c.members;expect(await x.activate(c,a),202);
  const r=await Promise.all([x.activate(c,b),x.activate(c,d)]);
  check(same(r.map(q=>q.status).sort(),[200,202]),"concurrent confirmations gave "+r.map(q=>q.status));
  expect(await x.head(c,b),200);
  const e=await x.pending(2);expect(await x.activate(e,e.members[0]),202);
  const [confirmed,aborted]=await Promise.all([x.activate(e,e.members[1]),x.abort(e,e.members[0])]);
  if(confirmed.status===200){expect(aborted,409,"formation_already_active");expect(await x.head(e,e.members[0]),200);}
  else{expect(confirmed,410,"formation_aborted");expect(aborted,200);expect(await x.activate(e,e.members[1]),410,"formation_aborted");}
 }},
{id:"formation-terminal",control:true,cases:["CP-F009","CP-F010","CP-H010"],
 shows:"Abort and expiry end a formation for good. Only the matching old proof still learns the outcome, until 300 seconds after the deadline.",
 async run(x){
  const c=await x.pending(),[a,b]=c.members,first=expect(await x.abort(c,b),200).json;
  check(first.state==="closed"&&first.formationOutcome==="aborted","wrong status after the abort");
  check(same(expect(await x.abort(c,b),200).json,first),"the repeated abort gave another status");
  expect(await x.activate(c,a),410,"formation_aborted");expect(await x.abort(c,a),410,"formation_aborted");expect(await x.provision(c),410,"formation_aborted");
  expect(await x.head(c,a),404,"resource_not_found");
  const e=await x.pending();expect(await x.activate(e,e.members[0]),202);
  await x.advance(e.D.expiresAt-x.now()+1);
  expect(await x.activate(e,e.members[1]),410,"formation_expired");expect(await x.activate(e,e.members[0]),410,"formation_expired");
  await x.advance(330);
  expectAny(await x.activate(e,e.members[1]),...gone);expectAny(await x.abort(c,b),...gone);
 }},
{id:"active-abort",cases:["CP-H012"],
 shows:"An abort of an active Circle changes nothing and says so. The closed states are observed by the closure adapter.",
 async run(x){
  const c=await x.active(),[a]=c.members;
  expect(await x.abort(c,a),409,"formation_already_active");
  expect(await x.abort(c,a,{body:x.json({...c.confirmation,rosterCommitment:sha256(text("other")).toString("base64url")})}),409,"roster_commitment_conflict");
  expect(await x.head(c,a),200);
 }},
{id:"proof-syntax",cases:["CP-A004","CP-A006","CP-A007","CP-A011"],
 shows:"Any label is accepted. An alg parameter, a second or unmatched signature, another tag, order or set of parts, and wrongly encoded identifiers are refused.",
 async run(x){
  const c=await x.active(),m=c.creator,get=o=>x.head(c,m,o),swap=a=>[a[1],a[0],...a.slice(2)];
  expect(await get({label:"other"}),200);
  const post=o=>x.append(c,m,0,text("x"),o);
  for(const o of [{extra:';alg="ed25519"'},{signatureLabel:"other"},{tag:"circlepost-v2"},{names:swap},{names:a=>a.slice(0,2)},{names:a=>[...a,'"cache-control"']},{params:swap},{params:a=>a.slice(0,4)},
   {nonce:randomID().slice(0,21)},{nonce:randomID()+"=="},{nonce:randomID().slice(0,21)+"B"},{keyID:m.keyID+"=="},
   {lines:l=>l.map(([k,v])=>k==="Signature-Input"?[k,v+", "+v.replace(/^sig/,"two")]:[k,v])},
   {lines:l=>[...l,l.find(([k])=>k==="Signature")]},{lines:l=>[...l,l.find(([k])=>k==="CirclePost-Member-ID")]},
   {lines:l=>l.filter(([k])=>k!=="Signature")}])expect(await get(o),...failed);
  for(const o of [{names:a=>a.filter(n=>n!=='"circlepost-message-id"')},{names:a=>a.filter(n=>!n.startsWith('"content-digest"'))}])expect(await post(o),...failed);
 }},
{id:"content-digest",cases:["CP-A008","CP-A009","CP-G020","CP-G015"],
 shows:"The digest covers the received bytes. Altered content is refused, a request without content takes no digest, and all byte values come back unchanged.",
 async run(x){
  const c=await x.active(),[a,b]=c.members,body=Buffer.from(Array.from({length:256},(_,i)=>i));
  expect(await x.append(c,a,0,body,{sent:Buffer.from(body).fill(0,0,1).fill(9,1,2)}),...failed);
  expect(await x.append(c,a,0,body,{digest:"sha-256=:"+sha256(text("other")).toString("base64")+":"}),...failed);
  expect(await x.append(c,a,0,body,{digest:"sha-512=:"+sha256(body).toString("base64")+":"}),...failed);
  const receipt=expect(await x.append(c,a,0,body),201).json;
  check(receipt.sequence==="1"&&receipt.payloadDigest.value===sha256(body).toString("base64url"),"wrong receipt");
  check(expect(await x.fetch(c,b),200).json.messages[0].payload===body.toString("base64url"),"the bytes changed");
  expectAny(await x.head(c,a,{lines:l=>[...l,["Content-Digest","sha-256=:"+sha256(text("")).toString("base64")+":"]]}),[400,"invalid_request"],failed);
 }},
{id:"signature-time",cases:["CP-A010"],
 shows:"Age, future tolerance, expiry and lifetime hold a few seconds on each side of their limits. The exact second is not observed.",
 async run(x){
  const c=await x.active(),at=(created,expires)=>{const t=x.now();return x.head(c,c.creator,{created:t+created,expires:t+expires});};
  for(const [f,e] of [[-290,5],[50,290],[-5,290],[0,300]])expect(await at(f,e),200);
  for(const [f,e] of [[-310,-15],[70,200],[-100,-5],[-10,300],[0,310],[10,10]])expect(await at(f,e),401,"signature_expired");
 }},
{id:"nonce",cases:["CP-A012","CP-A013","CP-H008"],
 shows:"One of two equal requests at the same time succeeds. A refused proof spends no nonce, an accepted one does.",
 async run(x){
  const c=await x.active(),m=c.creator;
  for(let i=0;i<5;i++){
   const q=x.prepare(m,"GET",c.path+"/head"),r=await Promise.all([x.send(q),x.send(q),x.send(q)]);
   check(same(r.map(p=>p.status).sort(),[200,401,401])&&r.filter(p=>p.status===401).every(p=>p.code==="circlepost.nonce_replayed"),"equal requests gave "+r.map(p=>p.status));
  }
  const nonce=randomID(),t=x.now();
  expect(await x.head(c,m,{nonce,created:t-200,expires:t-20}),401,"signature_expired");
  expect(await x.head(c,m,{nonce,privateKey:newKey().privateKey}),...failed);
  expect(await x.head(c,m,{nonce}),200);expect(await x.head(c,m,{nonce}),401,"nonce_replayed");
 }},
{id:"spent-proof",cases:["CP-H009"],
 shows:"A request that conflicts still spends its proof. Changes between admission and operation are not observed.",
 async run(x){
  const c=await x.active(),[a,b]=c.members;await x.say(c,a,0);
  const late=x.prepare(b,"POST",c.path+"/messages?atHead=0",{body:text("late"),messageID:x.messageID()});
  expect(await x.send(late),409,"head_changed");expect(await x.send(late),401,"nonce_replayed");
 }},
{id:"scope",cases:["CP-G009","CP-G011","CP-G012","CP-G013","CP-G014","CP-H004"],
 shows:"Unknown Circles, members and keys, members of another Circle and wrong signatures get one identical 401. A missing proof has its own answer.",
 async run(x){
  const c=await x.active(),d=await x.active(),m=c.creator,other={circleID:randomID(),get path(){return "/v1/circles/"+this.circleID;}};
  const r=[await x.head(d,m),await x.head(other,m),await x.head(c,newMember()),await x.head(c,m,{keyID:randomID()}),await x.head(c,m,{privateKey:newKey().privateKey}),
   await x.fetch(d,m),await x.append(d,m,0,text("x")),await x.leave(d,m),await x.head(c,m,{lines:l=>l.filter(([k])=>k!=="Signature-Input")})];
  for(const q of r)expect(q,...failed);
  check(r.every(q=>same(problem(q),problem(r[0]))),"the 401 answers differ");
  for(const path of [c.path,other.path])expect(await x.send({method:"GET",path:path+"/head"}),401,"authentication_required");
  expect(await x.head(d,d.creator),200);
 }},
{id:"targets",cases:["CP-H006","CP-C001"],
 shows:"Only the exact paths and queries are accepted. A large page limit is clamped, an append without a canonical predecessor is refused.",
 async run(x){
  const c=await x.active(),m=c.creator,get=(path,o)=>x.signed(m,"GET",path,o);
  for(const p of ["/messages","/messages?","/messages?after=","/messages?after=00","/messages?after=-1","/messages?after=0&limit=0","/messages?limit=5&after=0","/messages?after=0&after=0","/messages?after=0&x=1","/messages?after=18446744073709551616","/head?x=1"])
   expect(await get(c.path+p),400,"invalid_request");
  for(const p of [c.path+"/%68ead",c.path.replace("/circles/","//circles/")+"/head",c.path+"/./head","/v1/circles/short/head"])expect(await get(p),400,"invalid_request");
  for(const p of [c.path+"/head/","/V1"+c.path.slice(3)+"/head",c.path])expect(await get(p),404,"resource_not_found");
  expect(await get(c.path+"/messages?after=0&limit=99999999999999999999"),200);expect(await get(c.path+"/messages?after=0"),200);
  expect(await get(c.path+"/messages?after="+"1".repeat(4200)),414,"invalid_request");
  for(const q of ["","?atHead=","?atHead=00","?atHead=%30","?after=0","?atHead=0&atHead=0","?atHead=18446744073709551615"])
   expect(await x.signed(m,"POST",c.path+"/messages"+q,{body:text("x"),messageID:x.messageID()}),400,"invalid_request");
 }},
{id:"headers",cases:["CP-H007","CP-H005"],
 shows:"Credentials, conditions, ranges and codings of plain HTTP are refused. Forwarded fields do not change the origin. No proxy or CDN is involved.",
 async run(x){
  const c=await x.active(),m=c.creator,more=(...l)=>({lines:h=>[...h,...l]});
  for(const l of [["Authorization","Bearer x"],["Cookie","a=b"],["Range","bytes=0-1"],["If-None-Match","*"],["If-Modified-Since","Thu, 01 Jan 1970 00:00:00 GMT"]])expect(await x.head(c,m,more(l)),400,"invalid_request");
  expect(await x.append(c,m,0,text("x"),more(["Content-Encoding","identity"])),400,"invalid_request");
  expect(await x.append(c,m,0,text("x"),{type:"application/json"}),415,"unsupported_media_type");
  expect(await x.append(c,m,0,text("x"),{type:"application/octet-stream;a=b"}),415,"unsupported_media_type");
  expect(await x.append(c,m,0,text("x"),{lines:h=>h.filter(([k])=>k!=="CirclePost-Message-ID")}),400,"invalid_request");
  expect(await x.leave(c,m,{sent:text("x")}),400,"invalid_request");
  const big=await x.head(c,m,more(["X-Padding","a".repeat(17000)]));check(big.status===431,"expected 431, got "+big.status);
  expect(await x.head(c,m,more(["X-Forwarded-Host","other.example"],["Forwarded","host=other.example;proto=http"])),200);
 }},
{id:"strict-json",cases:["CP-V001"],
 shows:"A byte order mark, a duplicate name, an unknown or missing field, a trailing comma, a broken surrogate, a fraction, an exponent and a negative number are refused.",
 async run(x){
  const c=await x.pending(),m=c.creator,ok=x.json(c.confirmation).toString();
  for(const s of ["\ufeff"+ok,ok.slice(0,-1)+',"formationID":"'+c.D.formationID+'"}',ok.slice(0,-1)+',"formation\\u0049D":"'+c.D.formationID+'"}',ok.slice(0,-1)+',"x":1}',ok.slice(0,-1)+",}",ok+" x","[]","",'{"formationID":"\\ud800","rosterCommitment":"x"}',"{}"])
   expect(await x.activate(c,m,{body:text(s)}),400,"invalid_request");
  expect(await x.activate(c,m,{body:Buffer.from([0x7b,0xff,0x7d])}),400,"invalid_request");
  const n=x.newCircle(),t=String(n.D.issuedAt),whole=x.json(n.body).toString();
  for(const v of [t+".0",t+"e0","-"+t,"0"+t,'"'+t+'"'])expectAny(await x.provision(n,{body:text(whole.replace('"issuedAt":'+t,'"issuedAt":'+v))}),[400,"invalid_request"],failed);
  expect(await x.activate(c,m),202);expect(await x.provision(n),201);
 }},
{id:"append",cases:["CP-G016","CP-G017","CP-A014","CP-G018","CP-C002","CP-C003","CP-G019","CP-G024","CP-G025","CP-G026","CP-G031","CP-E003"],
 shows:"Sequences count up by one. A repeat returns the first receipt, other bytes or another predecessor conflict, and one of several appends to the same place wins. Reading changes nothing.",
 async run(x){
  const c=await x.active(),[a,b]=c.members,messageID=x.messageID(),body=text("one");
  const first=expect(await x.append(c,a,0,body,{messageID}),201).json;check(first.sequence==="1"&&first.messageID===messageID,"wrong receipt");
  await x.say(c,b,1,"two");
  check(same(expect(await x.append(c,a,0,body,{messageID}),200).json,first),"the repeat gave another receipt");
  expect(await x.append(c,a,0,text("two"),{messageID}),409,"message_id_conflict");expect(await x.append(c,a,1,body,{messageID}),409,"message_id_conflict");
  expect(await x.append(c,a,1,body),409,"head_changed");expect(await x.append(c,a,3,body),400,"invalid_request");
  let head=2;
  for(let i=0;i<5;i++){
   const r=await Promise.all([a,b,a,b].map(m=>x.append(c,m,head,text("race"))));
   check(same(r.map(q=>q.status).sort(),[201,409,409,409]),"concurrent appends gave "+r.map(q=>q.status));
   check(r.find(q=>q.status===201).json.sequence===String(++head),"wrong sequence after a race");
  }
  const all=expect(await x.fetch(c,b),200).json;
  check(same(all.messages.map(m=>m.sequence),["1","2","3","4","5","6","7"])&&all.headAtRead==="7"&&!all.hasMore,"wrong page");
  check(same(expect(await x.fetch(c,b,3),200).json.messages,all.messages.slice(3)),"wrong page after a cursor");
  check(same(expect(await x.fetch(c,b),200).json.messages,all.messages),"reading changed the log");
  expect(await x.fetch(c,b,8),400,"cursor_ahead");
 }},
{id:"paging",cases:["CP-G027"],
 shows:"Each page is consistent while another member appends, and the pages together have no gap and no repeat.",
 async run(x){
  const c=await x.active(3),[a,b,d]=c.members;for(let i=0;i<12;i++)await x.say(c,i%2?a:b,i);
  let writing=true;const writer=(async()=>{for(let i=12;i<24;i++)await x.say(c,i%2?a:b,i);writing=false;})();
  let after=0,seen=0;
  try{
   while(writing||after<24){
    const p=expect(await x.fetch(c,d,after,3),200).json;
    for(const m of p.messages)check(m.sequence===String(++seen),"a gap or repeat between pages");
    check(p.nextCursor===String(seen)&&BigInt(p.headAtRead)>=BigInt(seen)&&p.hasMore===(p.headAtRead!==p.nextCursor),"an inconsistent page");
    after=seen;if(!p.messages.length)await new Promise(r=>setTimeout(r,20));
   }
  }finally{await writer;}
 }},
{id:"message-ids",cases:["CP-R006"],
 shows:"A message identifier is accepted up to 24 hours back and 60 seconds ahead, a few seconds on each side of the limits, and only in its exact form.",
 async run(x){
  const c=await x.active(),m=c.creator,at=(d,h)=>x.append(c,m,h,text("x"),{messageID:x.messageID(x.now()+d)});
  expect(await at(-DAY+10,0),201);expect(await at(50,1),201);
  expect(await at(-DAY-5,2),410,"message_id_expired");expect(await at(70,2),400,"invalid_request");
  for(const messageID of ["m2."+x.now()+"."+randomID(),"m1.0"+x.now()+"."+randomID(),"m1."+x.now()+"."+randomID().slice(1),"m1."+x.now()+"."+randomID().slice(0,21)+"B"])
   expect(await x.append(c,m,2,text("x"),{messageID}),400,"invalid_request");
 }},
{id:"sizes",cases:["CP-Q002","CP-V004","CP-V005"],
 shows:"65536 bytes are accepted and one more refused, an empty message too. A page ends before 524288 bytes and goes on without a gap.",
 async run(x){
  const c=await x.active(),[a,b]=c.members,full=Buffer.alloc(65536,7);
  expect(await x.append(c,a,0,Buffer.alloc(0)),400,"invalid_request");
  expect(await x.append(c,a,0,Buffer.alloc(65537,7)),413,"payload_too_large");
  for(let i=0;i<9;i++)expect(await x.append(c,i%2?a:b,i,full),201);
  const p=expect(await x.fetch(c,a),200).json;check(p.messages.length===8&&p.hasMore&&p.nextCursor==="8"&&p.headAtRead==="9","wrong first page");
  const q=expect(await x.fetch(c,a,8),200).json;check(q.messages.length===1&&!q.hasMore&&q.nextCursor==="9","wrong last page");
  expect(await x.register(c,a,newKey(),{body:Buffer.alloc(16385,32)}),413,"payload_too_large");
 }},
{id:"rotation",cases:["CP-A017","CP-A018","CP-A019","CP-A020","CP-A022","CP-A024","CP-C006"],
 shows:"The old key works until the new one proves itself, and never again after that. Used identifiers and keys conflict, an invalid key is refused before any stored state is named.",
 async run(x){
  const c=await x.active(),[a,b]=c.members,next=newKey(),as={...next,memberID:a.memberID};
  const first=expect(await x.register(c,a,next),201).json;
  check(same(expect(await x.register(c,a,next),200).json,first),"the repeated registration differs");
  expect(await x.head(c,a),200);expect(await x.head(c,as),...inactive);expect(await x.leave(c,as),...inactive);
  expect(await x.register(c,a,newKey()),409,"authorization_key_rotation_pending");
  expect(await x.register(c,a,{...newKey(),keyID:next.keyID}),409,"authorization_key_rotation_conflict");
  for(const publicKey of [Buffer.concat([Buffer.from([1]),Buffer.alloc(31)]),Buffer.alloc(32),Buffer.alloc(32,255),Buffer.alloc(31,1)])
   expect(await x.register(c,b,{keyID:b.keyID,publicKey:publicKey.toString("base64url")}),422,"semantic_error");
  expect(await x.register(c,b,{...newKey(),publicKey:a.publicKey}),409,"authorization_key_rotation_conflict");
  const done=expect(await x.confirm(c,a,next),200).json;check(same(expect(await x.confirm(c,a,next),200).json,done),"the repeated confirmation differs");
  expect(await x.head(c,as),200);
  expect(await x.head(c,a),...inactive);expect(await x.append(c,a,0,text("x")),...inactive);expect(await x.fetch(c,a),...inactive);
 }},
{id:"rotation-expiry",control:true,cases:["CP-A021","CP-H011"],
 shows:"After an hour the pending key gets only the expiry answer, the old key stays, and the expired identifier and key cannot be used again.",
 async run(x){
  const c=await x.active(),[a]=c.members,next=newKey();
  expect(await x.register(c,a,next),201);await x.advance(3601);
  expect(await x.confirm(c,a,next),410,"authorization_key_rotation_expired");expect(await x.head(c,{...next,memberID:a.memberID}),...inactive);expect(await x.head(c,a),200);
  expect(await x.register(c,a,next),409,"authorization_key_rotation_conflict");
  expect(await x.register(c,a,{...newKey(),publicKey:next.publicKey}),409,"authorization_key_rotation_conflict");
  const fresh=newKey();expect(await x.register(c,a,fresh),201);expect(await x.confirm(c,a,fresh),200);
 }},
{id:"key-budget",control:true,cases:["CP-Q009"],
 shows:"The 64th key of a member is accepted and the 65th refused, and the member can go on.",
 async run(x){
  const c=await x.active();let m=c.members[1];await x.toNext(60);
  for(let i=2;i<=64;i++){
   const next=newKey();expect(await x.paced(()=>x.register(c,m,next)),201);expect(await x.paced(()=>x.confirm(c,m,next)),200);m={...next,memberID:m.memberID};
  }
  expect(await x.paced(()=>x.register(c,m,newKey())),409,"key_budget_exhausted");expect(await x.head(c,m),200);
 }},
{id:"closure",cases:["CP-G023","CP-G035","CP-G036","CP-G037","CP-G038","CP-A025","CP-L001","CP-L002","CP-L005"],
 shows:"The first Leave closes the Circle and freezes the head. The others can still read and leave, nothing else, and the one who left can only repeat the Leave.",
 async run(x){
  const c=await x.active(3),[a,b,d]=c.members,old=newKey(),pending=newKey();
  await x.say(c,b,0,"one");
  expect(await x.register(c,b,old),201);expect(await x.confirm(c,b,old),200);expect(await x.register(c,d,pending),201);
  const departed={...old,memberID:b.memberID};
  expect(await x.signed(departed,"POST",c.path+"/leave?x=1"),400,"invalid_request");expect(await x.leave(c,departed,{body:text("{}")}),400,"invalid_request");
  const r=expect(await x.leave(c,departed),200).json;check(r.finalHead==="1"&&r.departedAt===r.closedAt&&r.receiptExpiresAt===r.departedAt+DAY,"wrong receipt");
  check(same(expect(await x.leave(c,departed),200).json,r),"the repeated Leave differs");
  for(const q of [await x.head(c,departed),await x.fetch(c,departed),await x.append(c,departed,1,text("x")),await x.leave(c,b),await x.head(c,b)])expect(q,404,"resource_not_found");
  const h=expect(await x.head(c,a),200).json;check(h.state==="closed"&&h.head==="1"&&h.closedAt===r.closedAt,"wrong closed head");
  const p=expect(await x.fetch(c,a),200).json;check(p.messages.length===1&&p.stateAtRead==="closed"&&p.closedAt===r.closedAt,"wrong closed page");
  for(const q of [await x.append(c,a,1,text("x")),await x.register(c,a,newKey()),await x.provision(c),await x.activate(c,a),await x.abort(c,a)])expect(q,410,"circle_closed");
  expect(await x.confirm(c,d,pending),...inactive);
  const last=expect(await x.leave(c,d),200).json;check(last.closedAt===r.closedAt&&last.finalHead==="1","the second Leave changed the closure");
 }},
{id:"closure-races",cases:["CP-L003","CP-L004","CP-L007","CP-L008"],
 shows:"Appends, rotations, reads and a second Leave at the same time as a Leave each end in one consistent order.",
 async run(x){
  for(let i=0;i<4;i++){
   const c=await x.active(),[a,b]=c.members,messageID=x.messageID();
   const [said,left]=await Promise.all([x.append(c,a,0,text("x"),{messageID}),x.leave(c,b)]);
   const r=expect(left,200).json;
   if(said.status===201)check(r.finalHead==="1","the final head misses an accepted append");else{expect(said,410,"circle_closed");check(r.finalHead==="0","the final head counts a refused append");}
   expect(await x.append(c,a,0,text("x"),{messageID}),410,"circle_closed");check(expect(await x.head(c,a),200).json.head===r.finalHead,"the head moved after the closure");
  }
  const c=await x.active(),r=(await Promise.all(c.members.map(m=>x.leave(c,m)))).map(q=>expect(q,200).json);
  check(r[0].closedAt===r[1].closedAt&&r[0].finalHead===r[1].finalHead,"two Leaves gave two closures");
  for(const m of c.members)expect(await x.head(c,m),404,"resource_not_found");
  const e=await x.active(),[a,b]=e.members,next=newKey();expect(await x.register(e,a,next),201);
  const [confirmed,left]=await Promise.all([x.confirm(e,a,next),x.leave(e,b)]);expect(left,200);
  const current=confirmed.status===200?{...next,memberID:a.memberID}:a;if(confirmed.status!==200)expectAny(confirmed,inactive,[410,"circle_closed"]);
  expect(await x.head(e,current),200);expect(await x.head(e,current===a?{...next,memberID:a.memberID}:a),...inactive);
  const f=await x.active();await x.say(f,f.creator,0);
  const [read,gone]=await Promise.all([x.fetch(f,f.members[1]),x.leave(f,f.members[1])]);expect(gone,200);
  if(read.status!==200)expect(read,404,"resource_not_found");expect(await x.fetch(f,f.members[1]),404,"resource_not_found");
 }},
{id:"leave-receipt",control:true,cases:["CP-L006","CP-R008"],
 shows:"The receipt of a Leave can be read again for 24 hours. A closed Circle ends for its last readers after the retention time.",
 async run(x,{retention}){
  const c=await x.active(),[a,b]=c.members,r=expect(await x.leave(c,b),200).json;
  await x.advance(DAY-20);check(same(expect(await x.leave(c,b),200).json,r),"the later receipt differs");
  await x.advance(30);expectAny(await x.leave(c,b),...gone);expect(await x.head(c,a),200);
  await x.advance(r.closedAt+retention-x.now()+2);
  expectAny(await x.head(c,a),...gone);expectAny(await x.leave(c,a),...gone);
 }},
{id:"retention",control:true,cases:["CP-R002","CP-R003","CP-R004","CP-R005","CP-G029","CP-G030","CP-G033","CP-G034","CP-L009"],
 shows:"A message is readable until its retention time ends and gone two seconds later. Sequences stay, the gap is named, a repeat is not stored again, and closing changes no deadline.",
 async run(x,{retention}){
  const c=await x.active(),[a,b]=c.members,messageID=x.messageID(),one=expect(await x.append(c,a,0,text("one"),{messageID}),201).json;
  check(same(expect(await x.append(c,a,0,text("one"),{messageID}),200).json,one),"the repeat differs");
  const end=Date.parse(one.storedAt)/1000+retention;
  await x.advance(60);await x.say(c,b,1,"two");
  await x.advance(end-x.now()-20);check(expect(await x.fetch(c,b),200).json.messages.length===2,"a message is missing before its time");
  check(same(expect(await x.append(c,a,0,text("one"),{messageID}),200).json,one),"the late repeat differs");
  const left=expect(await x.leave(c,b),200).json;check(left.finalHead==="2","wrong final head");
  await x.advance(end-x.now()+2);
  const lost=expect(await x.fetch(c,a,0),410,"cursor_expired").json;check(lost.requestedCursor==="0"&&lost.retentionFloor==="2"&&lost.head==="2","the gap is not named");
  const p=expect(await x.fetch(c,a,1),200).json;check(same(p.messages.map(m=>m.sequence),["2"]),"wrong rest after the gap");
  await x.advance(60);
  const h=expect(await x.head(c,a),200).json;check(h.head==="2"&&h.retentionFloor==="3"&&h.closedAt===left.closedAt,"wrong head of an expired log");
  check(expect(await x.fetch(c,a,2),200).json.messages.length===0,"an expired message was returned");
  const d=await x.active(),[m]=d.members,id=x.messageID();expect(await x.append(d,m,0,text("x"),{messageID:id}),201);
  await x.advance(retention+2);expect(await x.append(d,m,0,text("x"),{messageID:id}),410,"message_id_expired");
  expect(await x.append(d,m,0,text("x")),409,"head_changed");check((await x.say(d,m,1)).sequence==="2","a sequence was used twice");
 }},
{id:"lanes",control:true,cases:["CP-Q003","CP-Q008"],
 shows:"Each member has its own counters for data and control requests per minute. A full one names a delay, is not reset by a rotation, and does not hold up others or a Leave.",
 async run(x,{limits}){
  const c=await x.active(),[a,b]=c.members,next=newKey();await x.toNext(60);
  const spent=x.prepare(a,"GET",c.path+"/head");expect(await x.send(spent),200);
  for(let i=1;i<limits.dataRequestsPerMemberPerMinute;i++)expect(await x.head(c,a),200);
  const full=expect(await x.head(c,a),429,"rate_limited");check(Number(full.retryAfter)>=1&&Number(full.retryAfter)<=60,"no usable Retry-After");
  expect(await x.send(spent),401,"nonce_replayed"); // a replay is found before the quota
  expect(await x.head(c,b),200);
  expect(await x.register(c,a,next),201);expect(await x.confirm(c,a,next),200);const now={...next,memberID:a.memberID};
  expect(await x.head(c,now),429,"rate_limited");expect(await x.leave(c,now),200);
  await x.toNext(60);expect(await x.head(c,b),200);
 }},
{id:"capacity",control:true,cases:["CP-Q004","CP-Q005","CP-Q006","CP-R010","CP-C004"],
 shows:"The daily number of new messages holds per member. A repeat or a refused append costs none, and a full Circle refuses the next message, keeps all others and names a delay.",
 async run(x,{limits,retention}){
  const A=limits.newAppendsPerMemberPerDay,size=limits.maxMessageBytes,rows=Math.min(limits.maxRetainedMessages,Math.floor(limits.maxRetainedPayloadBytes/size));
  check(rows<=600&&A<=300,"this offer is too large for a local observation");
  const c=await x.active(8),body=Buffer.alloc(size,1),messageID=x.messageID.bind(x);let head=0;await x.toNext(DAY);
  const [a,b,...rest]=c.members,say=(m,o)=>x.paced(()=>x.append(c,m,head,body,o)),firstID=messageID();
  expect(await say(a,{messageID:firstID}),201);head++;
  expect(await x.append(c,a,0,text("other")),409,"head_changed"); // costs no new message
  for(let i=1;i<A;i++){expect(await say(a),201);head++;}
  await x.toNext(60);
  const daily=expect(await x.append(c,a,head,body),429,"rate_limited");check(Number(daily.retryAfter)>60,"the daily limit names a delay within the minute");
  expect(await x.append(c,a,0,body,{messageID:firstID}),200);
  let i=0;while(head<rows){expect(await say([b,...rest][i++%7]),201);head++;}
  await x.toNext(60);
  const full=expect(await x.append(c,b,head,body),429,"circle_capacity");check(Number(full.retryAfter)>60&&Number(full.retryAfter)<=retention,"wrong delay of a full Circle");
  const h=expect(await x.head(c,b),200).json;check(h.head===String(head)&&h.retentionFloor==="1","the full Circle lost a message");
  await x.toNext(DAY);expect(await x.append(c,a,head,body),429,"circle_capacity");
  const d=await x.active();await x.toNext(60);
  for(let n=0;n<A;n++)expect(await x.paced(()=>x.append(d,d.creator,n,text("x"))),201);
  await x.toNext(60);expect(await x.append(d,d.creator,A,text("x")),429,"rate_limited");await x.toNext(DAY);expect(await x.append(d,d.creator,A,text("x")),201);
 }},
{id:"restart",control:true,cases:["CP-B003","CP-B004","CP-B005","CP-B006","CP-B008"],
 shows:"After an ordinary restart the log, keys, closures, spent proofs, counters and CircleIDs are as before. No crash during a write and no older state is tried.",
 async run(x,{limits}){
  const c=await x.active(),[a,b]=c.members,next=newKey(),closed=await x.active(),p=await x.pending();
  await x.say(c,a,0,"one");await x.say(c,b,1,"two");const before=expect(await x.fetch(c,b),200).json;
  expect(await x.register(c,a,next),201);expect(await x.confirm(c,a,next),200);const now={...next,memberID:a.memberID};
  const receipt=expect(await x.leave(closed,closed.members[1]),200).json;
  await x.toNext(60);const spent=x.prepare(b,"GET",c.path+"/head");expect(await x.send(spent),200);
  for(let i=1;i<limits.dataRequestsPerMemberPerMinute;i++)expect(await x.head(c,b),200);
  await x.restart();
  expect(await x.send(spent),401,"nonce_replayed");expect(await x.head(c,b),429,"rate_limited");
  expect(await x.head(c,a),...inactive);check(same(expect(await x.fetch(c,now),200).json.messages,before.messages),"the log changed");
  check((await x.say(c,now,2,"three")).sequence==="3","wrong sequence after the restart");
  check(same(expect(await x.leave(closed,closed.members[1]),200).json,receipt)&&expect(await x.head(closed,closed.members[0]),200).json.closedAt===receipt.closedAt,"the closure changed");
  check(expect(await x.provision(p),200).json.circleID===p.circleID,"the CircleID changed");for(const m of p.members)await x.activate(p,m);expect(await x.head(p,p.creator),200);
 }},
// Last: these judge every answer of the run.
{id:"all-answers",cases:["CP-H001","CP-H003","CP-V008"],
 shows:"Every answer of this run forbids caching, only a 401 has the fixed challenge, and status, code, media type and fields follow the wire contract.",
 async run(x){
  const v=[...new Set([...x.violations.headers,...x.violations.contract])];
  check(!v.length,v.length+" kinds of wrong answers: "+v.slice(0,5).join("; "));check(x.seen.size>=20,"too few kinds of answers were seen");
 }}
];

const review="Needs an independent reviewer with access to the code, the deployment and its operation.";
const client="Judges a client. The Delivery Service cannot show it.";
const fault="Needs faults inside the server, such as a crash between two writes, a storage error or a wrong clock. The test control offers none.";
const values="No client can reach these values over HTTP. The servers check them with test-vectors/fixtures/wire-boundaries.json in their own tests.";
const push="Needs a server that offers Push.";
/** Why a Core case has no adapter. */
export const REASONS={
 "CP-G002":"Follows only from all other Core cases together.",
 "CP-G032":values,"CP-V002":values,"CP-V003":values,
 "CP-Q007":"Over HTTP, two requests for the last place also compete for the same predecessor, so the quota race cannot be told apart.",
 "CP-H002":"Needs the real proxy, CDN and cache in front of a deployment.",
 "CP-L010":push,"CP-B009":push,
 "CP-L011":fault,"CP-R007":fault,"CP-B002":fault,"CP-B007":fault,"CP-B010":fault,"CP-B014":fault,"CP-B015":fault,
 "CP-B013":"Needs the qualified platform and its fault model.",
 "CP-B016":"Cleanup is not visible over HTTP: an expired message is refused whether or not it is already deleted.",
 ...Object.fromEntries(["CP-A005","CP-W009","CP-L012","CP-E006"].map(id=>[id,client])),
 ...Object.fromEntries(["CP-A002","CP-A003","CP-A023","CP-G021","CP-R009","CP-R011","CP-W008","CP-W010","CP-Q010","CP-Q011","CP-Q012","CP-G039","CP-F012","CP-B001","CP-B012","CP-B017","CP-E004","CP-E005","CP-V009","CP-V010"].map(id=>[id,review]))
};

/** Every Core case exactly once: with adapters, or with a reason. */
export function validateCoverage(manifest){
 const core=manifest.cases.filter(c=>c.suite==="core").map(c=>c.id),covered=new Set(ADAPTERS.flatMap(a=>a.cases));
 check(new Set(ADAPTERS.map(a=>a.id)).size===ADAPTERS.length,"duplicate adapter");
 for(const id of [...covered,...Object.keys(REASONS)])check(core.includes(id),id+" is no Core case");
 for(const id of core)check(covered.has(id)!==Object.hasOwn(REASONS,id),id+" needs either an adapter or a reason");
}

/** Runs the adapters one after another. A failure ends only its own adapter. */
export async function observe({client:x,manifest,fixture,only=null,log=()=>{}}){
 validateCoverage(manifest);await x.sync();
 const found=expect(await x.send({method:"GET",path:"/v1/capabilities"}),200).json;
 const context={fixture,version:manifest.protocolVersion,limits:found.limits,retention:found.retention.minimumSeconds};
 const results=[];
 for(const a of ADAPTERS){
  let r;
  if(only&&!only.includes(a.id))r={status:"NOT_RUN",reason:"not selected"};
  else if(a.control&&!x.control)r={status:"NOT_RUN",reason:"needs the test clock and restart of a local server"};
  else try{await a.run(x,context);r={status:"PASS",reason:a.shows};}
  catch(e){r={status:"FAIL",reason:e instanceof ObservationError?e.message:"the adapter could not finish: "+e.name};}
  results.push({id:a.id,...r});if(r.reason!=="not selected")log(r.status+" "+a.id+(r.status==="PASS"?"":": "+r.reason));
 }
 return results;
}
/** One row per Core case. `status` is the normative one and always NOT_RUN. */
export function caseRows(manifest,results){
 const by=new Map(results.map(r=>[r.id,r]));
 return manifest.cases.filter(c=>c.suite==="core").map(c=>{
  const rows=ADAPTERS.filter(a=>a.cases.includes(c.id)).map(a=>by.get(a.id));
  if(!rows.length)return {id:c.id,title:c.title,status:"NOT_RUN",observed:"NOT_RUN",reason:REASONS[c.id],adapters:[]};
  const worst=["FAIL","NOT_RUN","PASS"].find(s=>rows.some(r=>r.status===s));
  return {id:c.id,title:c.title,status:"NOT_RUN",observed:worst,reason:rows.filter(r=>r.status===worst).map(r=>r.reason).join(" "),adapters:rows.map(r=>r.id)};
 });
}
