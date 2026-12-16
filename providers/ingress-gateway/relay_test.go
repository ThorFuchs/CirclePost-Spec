package gateway

import (
 "bufio"
 "bytes"
 "context"
 "crypto/ed25519"
 "crypto/sha256"
 "crypto/tls"
 "crypto/x509"
 "encoding/base64"
 "encoding/hex"
 "encoding/json"
 "fmt"
 "io"
 "net"
 "net/http"
 "os"
 "path/filepath"
 "reflect"
 "strconv"
 "strings"
 "testing"
 "time"
)
func TestResponseCatalog(t *testing.T){
 b,e:=os.ReadFile(contract);if e!=nil{t.Fatal(e)}
 var w struct{Operations []struct{ID string;Responses map[string]struct{Media *string;Codes []string}}}
 if e=json.Unmarshal(b,&w);e!=nil{t.Fatal(e)}
 if len(w.Operations)!=len(responseRules){t.Fatal("response catalogue drift")}
 for _,op:=range w.Operations{
  if len(op.Responses)!=len(responseRules[op.ID]){t.Fatal(op.ID)}
  for key,rule:=range op.Responses{
   s,e:=strconv.Atoi(key);if e!=nil{t.Fatal(e)}
   actual,ok:=responseRules[op.ID][s];m:="";if rule.Media!=nil{m=*rule.Media}
   if !ok||actual.Media!=m||strings.Join(actual.Codes,",")!=strings.Join(rule.Codes,","){t.Fatal(op.ID,key)}
  }
 }
}
func TestRelayResponseGuards(t *testing.T){
 makeResponse:=func(status int,body string,media string)*http.Response{
  return &http.Response{StatusCode:status,Header:http.Header{"Cache-Control":[]string{"no-store"},"Content-Type":[]string{media}},Body:io.NopCloser(strings.NewReader(body)),ContentLength:int64(len(body))}
 }
 good:=`{"type":"about:blank","title":"Authentication failed.","status":401,"code":"cda.authentication_failed"}`
 r:=makeResponse(401,good,"application/problem+json");r.Header.Set("WWW-Authenticate",challenge)
 out,e:=validateRelayResponse("getCircleHead",r);if e!=nil||out.status!=401||string(out.body)!=good{t.Fatal("exact 401",e)}
 for _,test:=range []struct{name string;status int;body,media string;mutate func(*http.Response)}{
  {"redirect",302,"{}","application/json",func(r *http.Response){r.Header.Set("Location","https://other.invalid")}},
  {"wrong-status",201,"{}","application/json",func(*http.Response){}},
  {"cache",200,"{}","application/json",func(r *http.Response){r.Header.Set("Cache-Control","public")}},
  {"compression",200,"{}","application/json",func(r *http.Response){r.Header.Set("Content-Encoding","gzip")}},
  {"cookie",200,"{}","application/json",func(r *http.Response){r.Header.Set("Set-Cookie","x=y")}},
  {"validator",200,"{}","application/json",func(r *http.Response){r.Header.Set("ETag","x")}},
  {"challenge-missing",401,good,"application/problem+json",func(*http.Response){}},
  {"challenge-duplicate",401,good,"application/problem+json",func(r *http.Response){r.Header["Www-Authenticate"]=[]string{challenge,challenge}}},
  {"wrong-error-code",401,strings.Replace(good,"cda.authentication_failed","cda.circle_closed",1),"application/problem+json",func(r *http.Response){r.Header.Set("WWW-Authenticate",challenge)}},
  {"retry-missing",429,`{"type":"about:blank","title":"Request denied.","status":429,"code":"cda.rate_limited"}`,"application/problem+json",func(*http.Response){}},
  {"oversize",200,strings.Repeat("x",16385),"application/json",func(*http.Response){}},
  {"truncated",200,"{}","application/json",func(r *http.Response){r.ContentLength=3}},
  {"trailers",200,"{}","application/json",func(r *http.Response){r.Trailer=http.Header{"X-A":[]string{"x"}}}},
 }{t.Run(test.name,func(t *testing.T){r:=makeResponse(test.status,test.body,test.media);test.mutate(r);if _,e:=validateRelayResponse("getCircleHead",r);e==nil{t.Fatal("unqualified response accepted")}})}
}
type memberFixture struct{id,keyID string;private ed25519.PrivateKey}
func signerFixture(n byte)memberFixture{return memberFixture{idOf(n),idOf(n+1),ed25519.NewKeyFromSeed(bytes.Repeat([]byte{n+2},32))}}
func signRelay(m memberFixture,method,target,media string,body []byte,nonceN int,msgID string)reqFixture{
 h:=[][2]string{{"Host",authority},{"CDA-Member-ID",m.id},{"Cache-Control","no-store, no-cache"}}
 components:=[]string{`"@method"`,`"@target-uri"`,`"cda-member-id"`}
 lines:=[]string{`"@method": `+method,`"@target-uri": `+origin+target,`"cda-member-id": `+m.id}
 if body!=nil{
  d:=sha256.Sum256(body);digest:="sha-256=:"+base64.StdEncoding.EncodeToString(d[:])+":"
  h=append(h,[2]string{"Content-Type",media},[2]string{"Content-Digest",digest},[2]string{"Content-Length",strconv.Itoa(len(body))})
  components=append(components,`"content-digest";sf`,`"content-type"`)
  lines=append(lines,`"content-digest";sf: `+digest,`"content-type": `+media)
 }
 if msgID!=""{
  h=append(h,[2]string{"CDA-Message-ID",msgID});components=append(components,`"cda-message-id"`);lines=append(lines,`"cda-message-id": `+msgID)
 }
 n:=make([]byte,16);n[14]=byte(nonceN>>8);n[15]=byte(nonceN)
 params:=fmt.Sprintf("(%s);created=%d;expires=%d;keyid=\"%s\";nonce=\"%s\";tag=\"cda-v1\"",strings.Join(components," "),T-1,T+299,m.keyID,base64.RawURLEncoding.EncodeToString(n))
 lines=append(lines,`"@signature-params": `+params)
 sig:=ed25519.Sign(m.private,[]byte(strings.Join(lines,"\n")))
 h=append(h,[2]string{"Signature-Input","cda="+params},[2]string{"Signature","cda=:"+base64.StdEncoding.EncodeToString(sig)+":"})
 return reqFixture{method,target,h,body}
}
func marshal(v any)[]byte{b,e:=json.Marshal(v);if e!=nil{panic(e)};return b}
func relayExchange(t *testing.T,b *Boundary,r *Relay,roots *x509.CertPool,f reqFixture)(int,map[string]any,http.Header){
 t.Helper();l,e:=net.Listen("tcp","127.0.0.1:0");if e!=nil{t.Fatal(e)};defer l.Close()
 done:=make(chan error,1)
 go func(){c,e:=l.Accept();if e!=nil{done<-e;return};done<-ServeOne(context.Background(),c,b,r)}()
 client,e:=tls.Dial("tcp",l.Addr().String(),&tls.Config{RootCAs:roots,ServerName:authority,NextProtos:[]string{"http/1.1"},MinVersion:tls.VersionTLS12})
 if e!=nil{t.Fatal(e)};defer client.Close();_ = client.SetDeadline(time.Now().Add(7*time.Second))
 if _,e=client.Write(wireOf(f));e!=nil{t.Fatal(e)}
 response,e:=http.ReadResponse(bufio.NewReader(client),nil);if e!=nil{t.Fatal(e)}
 defer response.Body.Close()
 data,e:=io.ReadAll(io.LimitReader(response.Body,1048577));if e!=nil{t.Fatal(e)}
 if response.Header.Get("Cache-Control")!="no-store"||len(data)>1048576{t.Fatal("response bounds/cache")}
 if response.StatusCode==401&&response.Header.Get("WWW-Authenticate")!=challenge{t.Fatal("challenge")}
 var body map[string]any;if e=json.Unmarshal(data,&body);e!=nil{t.Fatal(e)}
 if e=<-done;e!=nil{t.Fatal(e)}
 return response.StatusCode,body,response.Header
}
func TestIntegratedMTLS(t *testing.T){
 endpoint:=os.Getenv("CDA_RELAY_ENDPOINT");if endpoint==""{t.Skip("requires isolated mTLS/workerd orchestration")}
 dir:=os.Getenv("CDA_RELAY_CERT_DIR")
 ca,e:=os.ReadFile(filepath.Join(dir,"ca.pem"));if e!=nil{t.Fatal(e)}
 backendRoots:=x509.NewCertPool();if !backendRoots.AppendCertsFromPEM(ca){t.Fatal("CA")}
 cert:=func(n string)tls.Certificate{c,e:=tls.LoadX509KeyPair(filepath.Join(dir,n+".pem"),filepath.Join(dir,n+".key"));if e!=nil{t.Fatal(e)};return c}
 p,e:=hex.DecodeString(os.Getenv("CDA_RELAY_SERVER_PIN"));if e!=nil||len(p)!=32{t.Fatal("pin")}
 var pin [32]byte;copy(pin[:],p)
 r,e:=NewRelay(endpoint,backendRoots,cert("gateway"),pin);if e!=nil{t.Fatal(e)}
 wrong,e:=NewRelay(endpoint,backendRoots,cert("other"),pin);if e!=nil{t.Fatal(e)}
 badPin:=pin;badPin[0]^=1
 wrongServer,e:=NewRelay(endpoint,backendRoots,cert("gateway"),badPin);if e!=nil{t.Fatal(e)}
 cfg,roots:=certs(t);b,e:=NewBoundary(origin,cfg);if e!=nil{t.Fatal(e)}
 A,B:=signerFixture(10),signerFixture(20)
 id:=idOf(40);target:="/v1/circles/"+id
 roster:=[]any{
  map[string]any{"memberID":A.id,"authorizationKey":map[string]any{"algorithm":"ed25519","keyID":A.keyID,"publicKey":base64.RawURLEncoding.EncodeToString(A.private.Public().(ed25519.PublicKey))}},
  map[string]any{"memberID":B.id,"authorizationKey":map[string]any{"algorithm":"ed25519","keyID":B.keyID,"publicKey":base64.RawURLEncoding.EncodeToString(B.private.Public().(ed25519.PublicKey))}},
 }
 if A.id>B.id{roster[0],roster[1]=roster[1],roster[0]}
 formationID:=idOf(41)
 D:=map[string]any{"circleID":id,"creatorMemberID":A.id,"expiresAt":T-100+86400,"formationID":formationID,"formationProfile":"cda-formation-async-v1","issuedAt":T-100,"providerOrigin":origin,"roster":roster}
 c:=sha256.Sum256([]byte("synthetic formation context"));C:=base64.RawURLEncoding.EncodeToString(c[:])
 h:=sha256.Sum256(append([]byte("CDA/1/roster-commitment\x00"),marshal(map[string]any{"descriptor":D,"formationContextCommitment":C})...))
 R:=base64.RawURLEncoding.EncodeToString(h[:])
 bodyMap:=map[string]any{};for k,v:=range D{bodyMap[k]=v};bodyMap["formationContextCommitment"]=C;bodyMap["rosterCommitment"]=R
 provisionBody:=marshal(bodyMap);activationBody:=marshal(map[string]any{"formationID":formationID,"rosterCommitment":R})
 payload:=[]byte{0,255,1,128,42};msgID:=fmt.Sprintf("m1.%d.%s",T,idOf(42))
 count:=0
 sign:=func(m memberFixture,method,target,media string,body []byte,msg string)reqFixture{count++;return signRelay(m,method,target,media,body,count,msg)}
 checks:=[]string{}
 expect:=func(name string,relay *Relay,f reqFixture,status int,code string)map[string]any{
  t.Helper();s,body,_:=relayExchange(t,b,relay,roots,f)
  if s!=status||(code!=""&&body["code"]!=code){t.Fatalf("%s got %d %v",name,s,body)}
  checks=append(checks,name);return body
 }
 // No directory or allocation from malformed/digest-invalid/unsigned proof.
 first:=sign(A,"PUT",target,"application/json",provisionBody,"")
 altered:=clone(first);altered.body[0]^=1
 expect("tampered-body-core-denial",r,altered,401,"cda.authentication_failed")
 missing:=clone(first);for _,name:=range []string{"CDA-Member-ID","Signature-Input","Signature"}{missing=removeHeader(missing,name)}
 expect("missing-proof-core-denial",r,missing,401,"cda.authentication_required")
 alias:=clone(first);alias.target=strings.Replace(target,"/v1/","/v1//",1)
 expect("raw-target-alias-edge-denial",r,alias,400,"cda.invalid_request")
 reserved:=clone(first);reserved.target=target+"/welcomes"
 expect("unassigned-edge-denial",r,reserved,404,"cda.resource_not_found")
 expect("wrong-gateway-leaf",wrong,first,503,"cda.provider_unavailable")
 expect("wrong-backend-pin",wrongServer,first,503,"cda.provider_unavailable")
 // Direct TLS without a client certificate cannot create transport authority,
 // even with claimed forwarding identity and a syntactically valid envelope.
 client:=&http.Client{Transport:&http.Transport{TLSClientConfig:&tls.Config{RootCAs:backendRoots,NextProtos:[]string{"http/1.1"},MinVersion:tls.VersionTLS13},DisableKeepAlives:true},Timeout:4*time.Second}
 req,e:=http.NewRequest("POST",endpoint,strings.NewReader("{}"));if e!=nil{t.Fatal(e)}
 req.Header.Set("X-Gateway-Identity","trusted");req.Header.Set("Content-Type","application/json")
 if response,e:=client.Do(req);e==nil{response.Body.Close();t.Fatal("no-client-cert direct relay accepted")}
 checks=append(checks,"direct-no-client-cert")
 // An actual authenticated gateway cannot smuggle self-asserted authority
 // or an inconsistent envelope into the private dispatcher either.
 goodEnvelope:=Envelope{Method:"PUT",RawTarget:target,ExternalOrigin:origin,Authority:authority,HTTPVersion:"1.1",HeaderOccurrences:first.headers,Body:provisionBody,Operation:"provisionCircle"}
 rawEnvelope:=marshal(goodEnvelope)
 direct:=func(name,endpoint string,data []byte,status int){
  req,e:=http.NewRequest("POST",endpoint,bytes.NewReader(data));if e!=nil{t.Fatal(e)}
  req.GetBody=nil;req.Header.Set("Content-Type","application/json")
  response,e:=r.client.Do(req);if e!=nil{t.Fatal(name,e)};defer response.Body.Close();_,_=io.Copy(io.Discard,response.Body)
  if response.StatusCode!=status{t.Fatal(name,response.StatusCode)};checks=append(checks,name)
 }
 direct("forged-trust-flags",endpoint,append(append([]byte{},rawEnvelope[:len(rawEnvelope)-1]...),[]byte(",\"rawTargetPreserved\":true}")...),400)
 direct("duplicate-envelope-field",endpoint,append(append([]byte{},rawEnvelope[:len(rawEnvelope)-1]...),[]byte(",\"method\":\"PUT\"}")...),400)
 v:=goodEnvelope;v.ExternalOrigin="https://other.invalid";direct("wrong-envelope-origin",endpoint,marshal(v),400)
 v=goodEnvelope;v.Operation="getCircleHead";direct("wrong-envelope-operation",endpoint,marshal(v),400)
 v=goodEnvelope;v.RawTarget=strings.Replace(target,"/v1/","/v1//",1);direct("malformed-envelope-target",endpoint,marshal(v),400)
 direct("private-genesis-bypass",strings.TrimSuffix(endpoint,relayPath)+"/genesis",rawEnvelope,404)
 // Actual first-provision and subsequent ordinary operations through two
 // TLS hops and the same native NamespaceAdmission + DeliveryStore.
 expect("unknown-circle-no-Circle-dispatch",r,sign(A,"GET","/v1/circles/"+idOf(43)+"/head","",nil,""),401,"cda.authentication_failed")
 status:=expect("first-provision",r,first,201,"")
 if status["circleID"]!=id||status["rosterCommitment"]!=R||status["state"]!="pending"||status["confirmationsReceived"]!=float64(0)||len(status)!=8{t.Fatal(status)}
 expect("same-proof-replay",r,first,401,"cda.nonce_replayed")
 retry:=expect("fresh-exact-provision-retry",r,sign(A,"PUT",target,"application/json",provisionBody,""),200,"")
 if !reflect.DeepEqual(retry,status){t.Fatal("retry changed pending facts")}
 a:=expect("activation-A",r,sign(A,"POST",target+"/activation","application/json",activationBody,""),202,"")
 if a["confirmationsReceived"]!=float64(1){t.Fatal(a)}
 bb:=expect("activation-B-final",r,sign(B,"POST",target+"/activation","application/json",activationBody,""),200,"")
 if bb["state"]!="active"||bb["confirmationsReceived"]!=float64(2){t.Fatal(bb)}
 app:=sign(A,"POST",target+"/messages?atHead=0","application/octet-stream",payload,msgID)
 receipt:=expect("opaque-append",r,app,201,"");if receipt["sequence"]!="1"{t.Fatal(receipt)}
 repeat:=expect("exact-append-retry",r,sign(A,"POST",target+"/messages?atHead=0","application/octet-stream",payload,msgID),200,"")
 if !reflect.DeepEqual(receipt,repeat){t.Fatal("append retry changed receipt")}
 head:=sign(B,"GET",target+"/head","",nil,"")
 head.headers=append(head.headers,[2]string{"X-Forwarded-Host","evil.example"},[2]string{"X-CDA-Raw-Target","/evil"},[2]string{"X-Gateway-Identity","forged"})
 heads:=expect("head-forwarded-lookalikes-inert",r,head,200,"");if heads["head"]!="1"{t.Fatal(heads)}
 page:=expect("fetch-exact-opaque-body",r,sign(B,"GET",target+"/messages?after=0","",nil,""),200,"")
 messages,ok:=page["messages"].([]any);if !ok||len(messages)!=1{t.Fatal(page)}
 msg,ok:=messages[0].(map[string]any);if !ok||msg["payload"]!=base64.RawURLEncoding.EncodeToString(payload){t.Fatal(msg)}
 other:=signerFixture(30)
 expect("unknown-member-stored-key-only",r,sign(other,"GET",target+"/head","",nil,""),401,"cda.authentication_failed")
 leave:=expect("terminal-leave",r,sign(A,"POST",target+"/leave","",nil,""),200,"");if leave["state"]!="closed"{t.Fatal(leave)}
 closed:=expect("remaining-reader-head",r,sign(B,"GET",target+"/head","",nil,""),200,"");if closed["state"]!="closed"{t.Fatal(closed)}
 expect("closed-append-no-resurrection",r,sign(B,"POST",target+"/messages?atHead=1","application/octet-stream",payload,fmt.Sprintf("m1.%d.%s",T,idOf(44))),410,"cda.circle_closed")
 t.Logf("C03_4C2_INTEGRATED_TLS_MTLS_COMPLETE checks=%d %s",len(checks),strings.Join(checks,","))
}
