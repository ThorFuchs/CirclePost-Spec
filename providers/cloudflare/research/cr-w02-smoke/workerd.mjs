// Local emulator only, exact npm version selected in CI. Never deploy.
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {runSuite} from './suite.mjs';
const require=createRequire(resolve(process.env.CDA_SMOKE_NPM_DIR||'.','package.json'));
const {Miniflare}=await import(pathToFileURL(require.resolve('miniflare')).href);
const dir=mkdtempSync(join(tmpdir(),'cda-workerd-'));let mf;
async function start(){mf=new Miniflare({modules:true,scriptPath:fileURLToPath(new URL('./worker.mjs',import.meta.url)),compatibilityDate:'2026-07-30',durableObjects:{CIRCLES:{className:'LabObject',useSQLite:true}},durableObjectsPersist:dir});}
const driver={async call(input){const r=await mf.dispatchFetch('http://lab.invalid/',{method:'POST',body:JSON.stringify(input)});if(!r.ok)throw Error('workerd response '+r.status+' '+(await r.text()).slice(0,2000));const result=await r.json();if(result.labInvalidOffer)throw Error('invalid lab offer');return result;},async restart(){await mf.dispose();await start();}};
try{await start();const passed=await runSuite(driver);console.log(JSON.stringify({kind:'WORKERD_LOCAL_DESIGN_SMOKE',miniflare:'4.20260730.0',compatibilityDate:'2026-07-30',node:process.version,tests:passed.length,passed,actualConformance:'NOT_RUN',cloudflareProduction:'NOT_RUN',pitr:'NOT_RUN_UNSUPPORTED_LOCAL'}));}finally{if(mf)await mf.dispose();rmSync(dir,{recursive:true,force:true});}
