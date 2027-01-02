// Reads test-vectors/fixtures/content-envelope-cases.json with the rules of
// CP-CE-001 sections 2 to 6, as a client that supports only circlepost.text
// in version 1. Design check only, no conformance evidence.
import { readFile } from "node:fs/promises";
const NAME=/^[a-z][a-z0-9]*(?:-[a-z0-9]+)*(?:\.[a-z0-9]+(?:-[a-z0-9]+)*)+$/, MAX_DEPTH=32;
const fail=m=>{throw Error(m);};
function parse(bytes){
 if(bytes[0]===0xef&&bytes[1]===0xbb&&bytes[2]===0xbf)fail("byte order mark");
 const s=new TextDecoder("utf-8",{fatal:true}).decode(bytes);let i=0;
 const ws=()=>{while(i<s.length&&" \t\r\n".includes(s[i]))i++;};
 const take=c=>{ws();if(s[i]!==c)return false;i++;return true;};
 function string(){
  ws();const m=/"(?:[^"\\\u0000-\u001f]|\\.)*"/y;m.lastIndex=i;
  const t=m.exec(s)?.[0]??fail("string");i+=t.length;
  const v=JSON.parse(t);if(!v.isWellFormed())fail("unpaired surrogate");
  return /\p{Noncharacter_Code_Point}/u.test(v)?fail("noncharacter"):v;
 }
 function value(depth){
  ws();const c=s[i];
  if(c==='"')return string();
  if(c==="{"||c==="["){
   if(depth>MAX_DEPTH)fail("depth");
   i++;const array=c==="[",end=array?"]":"}",out=array?[]:new Map();
   if(take(end))return out;
   do{
    if(array){out.push(value(depth+1));continue;}
    const k=string();if(out.has(k))fail("duplicate name");
    if(!take(":"))fail("colon");out.set(k,value(depth+1));
   }while(take(","));
   return take(end)?out:fail("delimiter");
  }
  for(const [t,v] of [["true",true],["false",false],["null",null]])if(s.startsWith(t,i)){i+=t.length;return v;}
  const m=/-?[0-9]+/y;m.lastIndex=i;const t=m.exec(s)?.[0]??fail("value");i+=t.length;
  // A fraction or exponent leaves a character that no delimiter accepts.
  const n=Number(t);return Number.isSafeInteger(n)&&String(n)===t?n:fail("integer");
 }
 const v=value(1);ws();return i===s.length?v:fail("trailing content");
}
export function read(bytes){
 let type,version,body;
 try{
  const e=parse(bytes);
  if(!(e instanceof Map)||e.size!==4||e.get("format")!=="circlepost-content/1")fail("envelope");
  type=e.get("type");version=e.get("version");body=e.get("body");
  if(typeof type!=="string"||type.length<3||type.length>128||!NAME.test(type))fail("type");
  if(typeof version!=="number"||version<1||!(body instanceof Map))fail("version or body");
 }catch{return "not-an-envelope";}
 if(type!=="circlepost.text"||version!==1)return "unsupported";
 const text=body.get("text");
 return body.size===1&&typeof text==="string"&&text!==""?"supported":"unsupported";
}
const {cases}=JSON.parse(await readFile(new URL("../test-vectors/fixtures/content-envelope-cases.json",import.meta.url),"utf8"));
const wrong=cases.filter(c=>!/^(?:[0-9a-f]{2})*$/.test(c.contentHex)||read(Buffer.from(c.contentHex,"hex"))!==c.result);
if(cases.length!==48||new Set(cases.map(c=>c.id)).size!==48||wrong.length){
 for(const c of wrong)console.error("FAIL "+c.id+": expected "+c.result);
 console.error("FAIL content envelope: "+cases.length+" cases, "+wrong.length+" wrong");process.exitCode=1;
}else console.log("PASS content envelope: 48 cases read as CP-CE-001 requires.");
