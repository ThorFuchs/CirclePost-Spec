import assert from "node:assert/strict";
const MAX_AGE=300,FUTURE_SKEW=60,MAX_REMAINING=300;
function timeValid(created,expires,now) { return Number.isInteger(created)&&Number.isInteger(expires)&&created<=now+FUTURE_SKEW&&created>=now-MAX_AGE&&expires>now&&expires>created&&expires-created<=MAX_AGE&&expires-now<=MAX_REMAINING; }
function canonical128(value) { if (!/^[A-Za-z0-9_-]{22}$/.test(value)) return false; const bytes=Buffer.from(value,"base64url"); return bytes.length===16&&bytes.toString("base64url")===value; }
const now=1_000_000;
assert.equal(timeValid(now+60,now+300,now),true);
assert.equal(timeValid(now+61,now+300,now),false);
assert.equal(timeValid(now-299,now+1,now),true);
assert.equal(timeValid(now-300,now+1,now),false);
assert.equal(timeValid(now,now,now),false);
assert.equal(timeValid(now,now+301,now),false);
assert.equal(timeValid(now,now+300,now),true);
assert.equal(timeValid(now,now+1.5,now),false);
assert.equal(canonical128("AAECAwQFBgcICQoLDA0ODw"),true);
assert.equal(canonical128("AAECAwQFBgcICQoLDA0ODw="),false);
assert.equal(canonical128("short"),false);
function newState(){return {old:{id:"old-key",state:"active"},keys:new Map([["old-key",{keyID:"old-key",publicKey:"old-public",state:"active"}]]),pending:null};}
function register(state,keyID,publicKey,now){if(state.pending){if(state.pending.keyID===keyID&&state.pending.publicKey===publicKey)return state.pending;throw Error("rotation-pending");}if(state.keys.has(keyID))throw Error("keyid-reused");const pending={keyID,publicKey,state:"pending",createdAt:now,expiresAt:now+3600};state.keys.set(keyID,pending);state.pending=pending;return pending;}
function confirm(state,keyID,now){const pending=state.pending;if(!pending||pending.keyID!==keyID)throw Error("rotation-not-found");if(now>=pending.expiresAt){pending.state="expired";state.pending=null;return "expired";}state.keys.get(state.old.id).state="retired";pending.state="active";state.old={id:keyID,state:"active"};state.pending=null;return "confirmed";}
function keyMayAuthorize(key,operation,rotationKeyID){if(key.state==="active")return true;return key.state==="pending"&&operation==="confirm-rotation"&&key.keyID===rotationKeyID;}
const normal=newState(),pending=register(normal,"new-key","new-public",now);
assert.equal(pending.expiresAt,now+3600);assert.equal(normal.old.state,"active");assert.equal(pending.state,"pending");
assert.equal(keyMayAuthorize(normal.keys.get("old-key"),"append"),true);
assert.equal(keyMayAuthorize(pending,"confirm-rotation","new-key"),true);
assert.equal(keyMayAuthorize(pending,"append","new-key"),false);
assert.equal(keyMayAuthorize(pending,"confirm-rotation","other-key"),false);
assert.equal(register(normal,"new-key","new-public",now).expiresAt,pending.expiresAt);
assert.throws(()=>register(normal,"other-key","other-public",now),/rotation-pending/);
assert.equal(confirm(normal,"new-key",now+3599),"confirmed");
assert.equal(normal.keys.get("old-key").state,"retired");assert.equal(normal.keys.get("new-key").state,"active");
assert.equal(keyMayAuthorize(normal.keys.get("old-key"),"append"),false);
assert.equal(keyMayAuthorize(normal.keys.get("old-key"),"confirm-rotation","old-key"),false);
assert.equal(keyMayAuthorize(normal.keys.get("new-key"),"append"),true);
assert.throws(()=>register(normal,"old-key","reused-public",now+3600),/keyid-reused/);
const expired=newState();register(expired,"expired-key","expired-public",now);
assert.equal(confirm(expired,"expired-key",now+3600),"expired");
assert.equal(expired.keys.get("old-key").state,"active");assert.equal(expired.keys.get("expired-key").state,"expired");
assert.equal(keyMayAuthorize(expired.keys.get("expired-key"),"confirm-rotation","expired-key"),false);
assert.equal(keyMayAuthorize(expired.keys.get("old-key"),"append"),true);
console.log("PASS CDA-AP-001 time/identifier boundaries and CDA-KL-001 two-phase rotation/expiry model.");
