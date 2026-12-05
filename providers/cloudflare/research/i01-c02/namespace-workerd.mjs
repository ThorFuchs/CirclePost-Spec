import {createRequire} from "node:module";
import {pathToFileURL} from "node:url";
import {mkdtempSync,rmSync,readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve,dirname} from "node:path";
import {runNamespaceSuite} from "./namespace-suite.mjs";
const require=createRequire(resolve(process.env.CDA_SMOKE_NPM_DIR||".","package.json"));
const {Miniflare}=await import(pathToFileURL(require.resolve("miniflare")).href);
const dir=mkdtempSync(join(tmpdir(),"cda-c034-"));
const fixture=JSON.parse(readFileSync(new URL("../../../../specification/review/cir-f03b4-q2-challenge/CR-W02-I01/draft.20/protocol/fixtures/circle-provision-provider-regression.json",import.meta.url),"utf8"));
const bundle=resolve(process.env.CDA_NAMESPACE_BUNDLE??"missing-namespace-bundle.mjs");
let mf;
async function start(){mf=new Miniflare({modules:true,modulesRoot:dirname(bundle),scriptPath:bundle,compatibilityDate:"2026-07-30",
 durableObjects:{NAMESPACES:{className:"NamespaceTestObject",useSQLite:true},BOOT_CIRCLES:{className:"ProvisionCircleTestObject",useSQLite:true}},durableObjectsPersist:dir});}
const transport={
 async call(input){
  const response=await mf.dispatchFetch("http://cda-c034-test.invalid/",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(input)});
  const body=await response.text();
  if(!response.ok)throw Error("namespace test HTTP "+response.status+" "+body);
  return JSON.parse(body);
 },
 async restart(){await mf.dispose();await start();}
};
try{await start();await runNamespaceSuite(transport,fixture);}finally{if(mf)await mf.dispose();rmSync(dir,{recursive:true,force:true});}
