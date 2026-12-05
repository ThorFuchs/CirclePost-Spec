import {createRequire} from "node:module";
import {fileURLToPath,pathToFileURL} from "node:url";
import {mkdtempSync,rmSync,readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
import {runSuite} from "./suite.mjs";
const require=createRequire(resolve(process.env.CDA_SMOKE_NPM_DIR||".","package.json"));
const {Miniflare}=await import(pathToFileURL(require.resolve("miniflare")).href);
const dir=mkdtempSync(join(tmpdir(),"cda-i01-c02-"));
const formation=JSON.parse(readFileSync(new URL("../../../../specification/review/cir-f03b4-q2-challenge/CR-W02-I01/draft.20/protocol/fixtures/circle-provision-provider-regression.json",import.meta.url),"utf8"));
let mf;
const options=()=>({
 modules:true,
 scriptPath:fileURLToPath(new URL("./worker.mjs",import.meta.url)),
 compatibilityDate:"2026-07-30",
 durableObjects:{CIRCLES:{className:"DeliveryStoreTestObject",useSQLite:true}},
 durableObjectsPersist:dir,
});
async function start(){mf=new Miniflare(options());}
const driver={
 async call(input){
  const response=await mf.dispatchFetch("http://cda-i01-c02.invalid/",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(input)});
  const text=await response.text();
  // blockConcurrencyWhile rejection aborts/reset the object, and the emulator
  // may return a plain-text 500 rather than the test worker's JSON. Only the
  // explicitly damaged-catalog witness may accept this exact failure.
  if(input.expectCatalogFailure===true&&!response.ok){
   if(response.status!==500||!text.includes("schema version or catalog drift"))throw Error("unexpected schema rejection: "+response.status+" "+text);
   return {status:500,error:"schema version or catalog drift"};
  }
  if(!response.ok)throw Error("C02 test worker HTTP "+response.status+" "+text);
  return JSON.parse(text);
 },
 async restart(){await mf.dispose();await start();}
};
try{
 await start();
 const result=await runSuite(driver,{formation});
 console.log(JSON.stringify({kind:"I01_C02_NATIVE_DURABLE_OBJECT_STORE",miniflare:"4.20260730.0",compatibilityDate:"2026-07-30",node:process.version,...result}));
}finally{if(mf)await mf.dispose();rmSync(dir,{recursive:true,force:true});}
