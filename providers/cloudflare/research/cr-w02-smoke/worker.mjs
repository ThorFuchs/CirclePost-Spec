// Local Miniflare-only test entry. NEVER use as a deployed Worker.
// This lab deliberately trusts synthetic operation inputs. It implements no public CDA auth.
import {CircleLab} from './store.mjs';
export class LabObject {
  constructor(ctx){this.ctx=ctx;}
  async fetch(request){
    const {op,a,name,p,origin}=await request.json();
    try{const lab=new CircleLab(this.ctx.storage,origin,name,p);lab.schema();return Response.json(lab.run(op,a));}
    catch(e){if(e.message==='invalid lab offer')return Response.json({labInvalidOffer:true});throw e;}
  }
}
export default {async fetch(request,env){
  const input=await request.json();
  const stub=env.CIRCLES.get(env.CIRCLES.idFromName(JSON.stringify([input.origin,input.name])));
  return stub.fetch('http://lab.invalid/',{method:'POST',body:JSON.stringify(input)});
}};
