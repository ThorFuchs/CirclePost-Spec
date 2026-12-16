package gateway

import (
 "bytes"
 "context"
 "crypto/ed25519"
 "crypto/rand"
 "crypto/sha256"
 "crypto/tls"
 "crypto/x509"
 "crypto/x509/pkix"
 "encoding/base64"
 "encoding/json"
 "fmt"
 "math/big"
 "net"
 "os"
 "path/filepath"
 "runtime"
 "strings"
 "testing"
 "time"
)
const origin="https://provider.example"
const authority="provider.example"
const T=1800000000
const contract="../../specification/review/cir-f03b4-q2-challenge/CR-W02-I01/draft.20/protocol/conformance/wire-contract.json"
var circle=idOf(1)
var member=idOf(2)
var keyID=idOf(3)
var nonce=idOf(4)
var messageID=fmt.Sprintf("m1.%d.%s",T,idOf(5))
var path="/v1/circles/"+circle
var private=ed25519.NewKeyFromSeed(bytes.Repeat([]byte{7},32))
var public=private.Public().(ed25519.PublicKey)
func idOf(n byte)string{return base64.RawURLEncoding.EncodeToString(bytes.Repeat([]byte{n},16))}
func TestRouteCatalog(t *testing.T){
 data,e:=os.ReadFile(contract);if e!=nil{t.Fatal(e)}
 var w struct{Operations []struct{Method,Path,ID string;Request struct{Media *string}}}
 if e=json.Unmarshal(data,&w);e!=nil{t.Fatal(e)}
 if len(w.Operations)!=12||len(routes)!=12{t.Fatal("route count")}
 for i,o:=range w.Operations{media:="";if o.Request.Media!=nil{media=*o.Request.Media};if routes[i]!=(route{o.Method,o.Path,o.ID,media}){t.Fatalf("route drift %d",i)}}
}
func certs(t *testing.T)(*tls.Config,*x509.CertPool){
 t.Helper();pub,key,e:=ed25519.GenerateKey(rand.Reader);if e!=nil{t.Fatal(e)}
 cert:=x509.Certificate{SerialNumber:big.NewInt(1),Subject:pkix.Name{CommonName:authority},
  DNSNames:[]string{authority,"other.example"},NotBefore:time.Now().Add(-time.Hour),NotAfter:time.Now().Add(time.Hour),
  KeyUsage:x509.KeyUsageDigitalSignature,ExtKeyUsage:[]x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},IsCA:true,BasicConstraintsValid:true}
 der,e:=x509.CreateCertificate(rand.Reader,&cert,&cert,pub,key);if e!=nil{t.Fatal(e)}
 leaf,e:=x509.ParseCertificate(der);if e!=nil{t.Fatal(e)}
 roots:=x509.NewCertPool();roots.AddCert(leaf)
 return &tls.Config{Certificates:[]tls.Certificate{{Certificate:[][]byte{der},PrivateKey:key,Leaf:leaf}}},roots
}
type observation struct{
 Name string
 Status int
 Code string
 Envelope *Envelope
 ExpectedCore string
 ExpectedBody string
}
type routeCheck struct{Method,Target,ID string;Status int}
type evidence struct{
 Kind string
 Runtime string
 PublicKey string
 Scope map[string]string
 RouteChecks []routeCheck
 Observations []observation
}
type exchangeResult struct{env *Envelope;deny *Rejection}
func exchange(t *testing.T,b *Boundary,roots *x509.CertPool,wire []byte,serverName string,alpn []string,fragment,short bool) exchangeResult{
 t.Helper()
 l,e:=net.Listen("tcp","127.0.0.1:0");if e!=nil{t.Fatal(e)}
 defer l.Close()
 done:=make(chan exchangeResult,1)
 ctx,cancel:=context.WithTimeout(context.Background(),4*time.Second);defer cancel()
 go func(){
  raw,e:=l.Accept();if e!=nil{done<-exchangeResult{nil,&Rejection{0,"accept_failed"}};return}
  defer raw.Close()
  tlsConn,env,denial:=b.Capture(ctx,raw)
  // Witness-only reply, deliberately NOT a Provider response.
  // C.1 boundary observation never authorizes or emits CDA success.
  if denial==nil||denial.Status!=0{_ = tlsConn.SetWriteDeadline(time.Now().Add(time.Second));_,_=tlsConn.Write([]byte("HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nCache-Control: no-store\r\nContent-Length: 0\r\n\r\n"))}
  done<-exchangeResult{env,denial}
 }()
 c,e:=tls.Dial("tcp",l.Addr().String(),&tls.Config{RootCAs:roots,ServerName:serverName,MinVersion:tls.VersionTLS12,NextProtos:alpn})
 if e!=nil{
  select{case result:=<-done:return result;case <-ctx.Done():t.Fatal("TLS negative handshake timed out")}
 }
 if c!=nil{
  defer c.Close()
  _=c.SetDeadline(time.Now().Add(4*time.Second))
  if fragment{
   for i:=0;i<len(wire);{
    n:=7;if len(wire)-i<n{n=len(wire)-i}
    if _,e=c.Write(wire[i:i+n]);e!=nil{break};i+=n
   }
  }else if len(wire)>0{_,_=c.Write(wire)}
  if short{_ = c.CloseWrite()}
 }
 select{case result:=<-done:return result;case <-ctx.Done():t.Fatal("boundary did not terminate")}
 return exchangeResult{}
}
type reqFixture struct{method,target string;headers [][2]string;body []byte}
func signed(method,target,media string,body []byte)reqFixture{
 h:=[][2]string{{"hOsT",authority},{"CDA-Member-ID",member}}
 components:=[]string{`"@method"`,`"@target-uri"`,`"cda-member-id"`}
 lines:=[]string{`"@method": `+method,`"@target-uri": `+origin+target,`"cda-member-id": `+member}
 if body!=nil{
  digest:=sha256.Sum256(body);d:="sha-256=:"+base64.StdEncoding.EncodeToString(digest[:])+":"
  h=append(h,[2]string{"Content-Type",media},[2]string{"Content-Digest",d},[2]string{"Content-Length",fmt.Sprint(len(body))})
  components=append(components,`"content-digest";sf`,`"content-type"`)
  lines=append(lines,`"content-digest";sf: `+d,`"content-type": `+media)
 }
 if method=="POST"&&strings.HasPrefix(target,path+"/messages?"){
  h=append(h,[2]string{"CDA-Message-ID",messageID})
  components=append(components,`"cda-message-id"`);lines=append(lines,`"cda-message-id": `+messageID)
 }
 params:=fmt.Sprintf("(%s);created=%d;expires=%d;keyid=\"%s\";nonce=\"%s\";tag=\"cda-v1\"",strings.Join(components," "),T,T+300,keyID,nonce)
 lines=append(lines,`"@signature-params": `+params)
 sig:=ed25519.Sign(private,[]byte(strings.Join(lines,"\n")))
 h=append(h,[2]string{"Signature-Input","cda="+params},[2]string{"sIGnature","cda=:"+base64.StdEncoding.EncodeToString(sig)+":"})
 return reqFixture{method,target,h,body}
}
func clone(f reqFixture)reqFixture{f.headers=append([][2]string(nil),f.headers...);f.body=bytes.Clone(f.body);return f}
func replaceHeader(f reqFixture,name,value string)reqFixture{
 f=clone(f);for i,h:=range f.headers{if strings.EqualFold(h[0],name){f.headers[i][1]=value;return f}}
 f.headers=append(f.headers,[2]string{name,value});return f
}
func removeHeader(f reqFixture,name string)reqFixture{
 f=clone(f);h:=f.headers[:0];for _,x:=range f.headers{if !strings.EqualFold(x[0],name){h=append(h,x)}};f.headers=h;return f
}
func wireOf(f reqFixture)[]byte{
 var b bytes.Buffer;fmt.Fprintf(&b,"%s %s HTTP/1.1\r\n",f.method,f.target)
 for _,h:=range f.headers{fmt.Fprintf(&b,"%s: %s\r\n",h[0],h[1])};b.WriteString("\r\n");b.Write(f.body);return b.Bytes()
}
func chunks(f reqFixture,wire []byte)reqFixture{
 f=removeHeader(f,"content-length");f.headers=append(f.headers,[2]string{"Transfer-Encoding","chunked"});f.body=wire;return f
}
func chunkedBody(data []byte)[]byte{
 var w bytes.Buffer
 for i:=0;i<len(data);{n:=3;if len(data)-i<n{n=len(data)-i};fmt.Fprintf(&w,"%x\r\n",n);w.Write(data[i:i+n]);w.WriteString("\r\n");i+=n}
 w.WriteString("0\r\n\r\n");return w.Bytes()
}
func TestActualTLSBoundary(t *testing.T){
 cfg,roots:=certs(t);b,e:=NewBoundary(origin,cfg);if e!=nil{t.Fatal(e)}
 ev:=evidence{Kind:"C03_4C1_ACTUAL_LOOPBACK_TLS_BOUNDARY",Runtime:runtime.Version(),PublicKey:base64.RawURLEncoding.EncodeToString(public),Scope:map[string]string{"origin":origin,"circleID":circle,"memberID":member,"keyID":keyID}}
 var names=map[string]bool{}
 test:=func(name string,wire []byte,status int,code string,expectedCore string,body []byte,fragment bool,serverName string,alpn []string,short bool){
  t.Helper();if names[name]{t.Fatal("duplicate witness",name)};names[name]=true
  result:=exchange(t,b,roots,wire,serverName,alpn,fragment,short)
  if status==200{
   if result.deny!=nil||result.env==nil{t.Fatalf("%s expected observation, got %+v",name,result.deny)}
   if !bytes.Equal(result.env.Body,body){t.Fatalf("%s content mismatch",name)}
   if result.env.ExternalOrigin!=origin||result.env.Authority!=authority||result.env.HTTPVersion!="1.1"{t.Fatal("wrong observed scope")}
  }else if result.env!=nil||result.deny==nil||result.deny.Status!=status||(code!=""&&result.deny.Code!=code){
   t.Fatalf("%s expected denial %d/%s, got %+v",name,status,code,result.deny)
  }
  ev.Observations=append(ev.Observations,observation{name,status,code,result.env,expectedCore,base64.StdEncoding.EncodeToString(body)})
 }
 run:=func(name string,wire []byte,status int,code string){test(name,wire,status,code,"",nil,false,authority,[]string{"http/1.1"},false)}
 pass:=func(name string,f reqFixture,body []byte,core string,fragment bool){test(name,wireOf(f),200,"",core,body,fragment,authority,[]string{"http/1.1"},false)}
 head:=signed("GET",path+"/head","",nil)
 appendReq:=signed("POST",path+"/messages?atHead=0","application/octet-stream",[]byte{0,1,2,255,128,10})
 pass("signed-head",head,nil,"verified-request",false)
 pass("signed-fragmented-append",appendReq,appendReq.body,"verified-request",true)
 pass("signed-chunked-append",chunks(appendReq,chunkedBody(appendReq.body)),appendReq.body,"verified-request",true)
 control:=signed("POST",path+"/activation","application/json",[]byte(`{"formationID":"`+idOf(9)+`","rosterCommitment":"`+base64.RawURLEncoding.EncodeToString(bytes.Repeat([]byte{1},32))+`"}`))
 pass("signed-json-control",control,control.body,"verified-request",false)
 provision:=signed("PUT",path,"application/json",[]byte("{}"))
 pass("signed-provision-opaque-to-ingress",provision,provision.body,"verified-request",false)
 fetch:=signed("GET",path+"/messages?after=18446744073709551615&limit=123456789012345678901234567890","",nil)
 pass("signed-fetch-full-uint64",fetch,nil,"verified-request",false)
 rawHeaders:=clone(head);rawHeaders.headers=append(rawHeaders.headers,[2]string{"X-Exact","   x \t "},[2]string{"x-exact",string([]byte{0x80,0xff})})
 pass("original-case-duplicates-ows-latin1",rawHeaders,nil,"verified-request",true)
 got:=ev.Observations[len(ev.Observations)-1].Envelope.HeaderOccurrences
 if got[len(got)-2]!=([2]string{"X-Exact","    x \t "})||got[len(got)-1]!=([2]string{"x-exact"," \u0080\u00ff"}){t.Fatalf("raw occurrences lost: %#v",got[len(got)-2:])}
 // Untrusted forwarded lookalikes are data only; pinned actual Host/SNI
 // and actual original target remain unchanged.
 look:=clone(head);look.headers=append(look.headers,[2]string{"Forwarded","host=evil.example;proto=http"},[2]string{"X-Forwarded-Host","evil.example"},[2]string{"X-CDA-Raw-Target","/bad"})
 pass("forwarded-lookalikes-not-authority",look,nil,"verified-request",false)
 tampered:=clone(appendReq);tampered.body[0]^=1
 pass("same-length-tampered-content-core-denial",tampered,tampered.body,"cda.authentication_failed",false)
 noProof:=reqFixture{"GET",path+"/head",[][2]string{{"Host",authority}},nil}
 pass("missing-proof-remains-core-decision",noProof,nil,"cda.authentication_required",false)
 test("no-ALPN-http11",wireOf(head),200,"","verified-request",nil,false,authority,nil,false)
 // All these targets carry the SAME valid signature for the canonical
 // Head request. They must never be repaired into that request.
 aliases:=[]struct{name,target string}{
  {"double-slash","/v1//circles/"+circle+"/head"},
  {"dot-segment",path+"/x/../head"},
  {"percent-unreserved",path+"/%68ead"},
  {"backslash",path+"\\head"},
  {"fragment",path+"/head#x"},
  {"absolute-form",origin+path+"/head"},
  {"nonascii",path+"/héad"},
  {"empty-query",path+"/head?"},
  {"unexpected-query",path+"/head?x=1"},
  {"multiple-query-separators",path+"/head?x=1?y=2"},
  {"query-escape",path+"/head?x=%31"},
 }
 for _,a:=range aliases{f:=clone(head);f.target=a.target;run("canonical-signature-alias-"+a.name,wireOf(f),400,"cda.invalid_request")}
 for _,target:=range []string{path+"/head/",path+"/HEAD","/unknown","/v1/circles/invalid/welcomes","/v1/circles/invalid/welcomes/?x=1",path+"/receipts/any","/v1/circles/invalid/read-markers"}{
  f:=clone(head);f.target=target;run("unassigned-"+target,wireOf(f),404,"cda.resource_not_found")
 }
 f:=clone(head);f.target=path+"/welcomes";f.method="POST";f.headers=append(f.headers,[2]string{"Content-Length","65536"});run("reserved-before-incomplete-body",wireOf(f),404,"cda.resource_not_found")
 f=clone(head);f.method="PATCH";run("unassigned-method",wireOf(f),404,"cda.resource_not_found")
 for _,name:=range []string{"Signature","Signature-Input","CDA-Member-ID","Host","Content-Length","Content-Digest","Content-Type","Transfer-Encoding","CDA-Message-ID"}{
  f:=clone(appendReq);if name=="Transfer-Encoding"{f=chunks(f,chunkedBody(f.body));f.headers=append(f.headers,[2]string{name,"chunked"})}else{
   for _,h:=range f.headers{if strings.EqualFold(h[0],name){f.headers=append(f.headers,[2]string{name,h[1]});break}}
  }
  status,code:=400,"cda.invalid_request";if name=="Signature"||name=="Signature-Input"||name=="CDA-Member-ID"{status,code=401,"cda.authentication_failed"}
  run("duplicate-"+name,wireOf(f),status,code)
 }
 run("wrong-host",wireOf(replaceHeader(head,"Host","other.example")),400,"cda.invalid_request")
 run("missing-host",wireOf(removeHeader(head,"Host")),400,"cda.invalid_request")
 test("wrong-SNI",wireOf(head),400,"cda.invalid_request","",nil,false,"other.example",[]string{"http/1.1"},false)
 test("unsupported-ALPN",nil,0,"tls_failed","",nil,false,authority,[]string{"h2"},false)
 run("HTTP-1.0",bytes.Replace(wireOf(head),[]byte("HTTP/1.1"),[]byte("HTTP/1.0"),1),400,"cda.invalid_request")
 run("obs-fold",bytes.Replace(wireOf(head),[]byte("\r\nCDA-Member-ID"),[]byte("\r\n\tfolded\r\nCDA-Member-ID"),1),400,"cda.invalid_request")
 run("whitespace-before-colon",bytes.Replace(wireOf(head),[]byte("hOsT:"),[]byte("hOsT :"),1),400,"cda.invalid_request")
 run("bare-LF",bytes.ReplaceAll(wireOf(head),[]byte("\r\n"),[]byte("\n")),400,"cda.invalid_request")
 run("NUL-header",bytes.Replace(wireOf(head),[]byte("hOsT:"),[]byte("hOsT:\x00"),1),400,"cda.invalid_request")
 for _,name:=range []string{"Authorization","Cookie","Range","If-Match","Content-Encoding","Trailer","Upgrade","Expect"}{run("forbidden-"+name,wireOf(replaceHeader(head,name,"x")),400,"cda.invalid_request")}
 run("conflicting-length-and-transfer",wireOf(replaceHeader(appendReq,"Transfer-Encoding","chunked")),400,"cda.invalid_request")
 run("combined-content-length",wireOf(replaceHeader(appendReq,"Content-Length","6, 6")),400,"cda.invalid_request")
 run("noncanonical-content-length",wireOf(replaceHeader(appendReq,"Content-Length","06")),400,"cda.invalid_request")
 run("unsupported-transfer-encoding",wireOf(replaceHeader(removeHeader(appendReq,"Content-Length"),"Transfer-Encoding","gzip, chunked")),400,"cda.invalid_request")
 run("unsupported-media",wireOf(replaceHeader(appendReq,"Content-Type","application/octet-stream; charset=utf-8")),415,"cda.unsupported_media_type")
 run("bodyless-with-content",wireOf(replaceHeader(head,"Content-Length","1")),400,"cda.invalid_request")
 run("bodyless-transfer-encoding",wireOf(replaceHeader(head,"Transfer-Encoding","chunked")),400,"cda.invalid_request")
 run("body-required-empty",wireOf(replaceHeader(appendReq,"Content-Length","0")),400,"cda.invalid_request")
 test("truncated-length",wireOf(replaceHeader(appendReq,"Content-Length","7")),400,"cda.invalid_request","",nil,false,authority,[]string{"http/1.1"},true)
 run("chunk-proof-trailer",wireOf(chunks(appendReq,[]byte("6\r\nabcdef\r\n0\r\nSignature: invalid\r\n\r\n"))),400,"cda.invalid_request")
 run("chunk-invalid-size",wireOf(chunks(appendReq,[]byte("Z\r\nabcdef\r\n0\r\n\r\n"))),400,"cda.invalid_request")
 run("chunk-LF",wireOf(chunks(appendReq,[]byte("6\nabcdef\r\n0\r\n\r\n"))),400,"cda.invalid_request")
 run("chunk-extension-not-qualified",wireOf(chunks(appendReq,[]byte("6;x=y\r\nabcdef\r\n0\r\n\r\n"))),400,"cda.invalid_request")
 run("buffered-pipeline-no-second-request",append(wireOf(head),wireOf(head)...),400,"cda.invalid_request")
 // Exact limits, no digest or key lookup in gateway.
 large:=bytes.Repeat([]byte{0x81},MaxAppend)
 pass("maximum-opaque-append",signed("POST",path+"/messages?atHead=0","application/octet-stream",large),large,"verified-request",false)
 run("append-length-over-limit",wireOf(replaceHeader(appendReq,"Content-Length","65537")),413,"cda.payload_too_large")
 over:=bytes.Repeat([]byte{0x81},MaxAppend+1)
 run("append-chunked-over-limit",wireOf(chunks(appendReq,chunkedBody(over))),413,"cda.payload_too_large")
 ctl:=bytes.Repeat([]byte{'x'},MaxControl)
 pass("maximum-control-bytes-no-json-parse",signed("POST",path+"/activation","application/json",ctl),ctl,"verified-request",false)
 run("control-length-over-limit",wireOf(replaceHeader(control,"Content-Length","16385")),413,"cda.payload_too_large")
 longTarget:=path+"/messages?after=0&limit="+strings.Repeat("9",MaxTarget-len(path+"/messages?after=0&limit="))
 pass("exact-target-bound",signed("GET",longTarget,"",nil),nil,"verified-request",false)
 f=clone(head);f.target=longTarget+"9";run("target-over-bound",wireOf(f),414,"cda.invalid_request")
 sum:=0;for _,h:=range head.headers{sum+=len(h[0])+1+len(h[1])}
 f=clone(head);f.headers=append(f.headers,[2]string{"X-Pad",strings.Repeat(" ",MaxHeaders-sum-len("X-Pad")-1)})
 pass("exact-original-header-octet-bound",f,nil,"verified-request",false)
 f.headers[len(f.headers)-1][1]+=" ";run("header-over-bound-hidden-in-OWS",wireOf(f),431,"cda.invalid_request")
 // Independent route comparison corpus includes every assigned route and
 // exact malformed/unassigned targets. Actual captured TLS positives above.
 for _,r:=range routes{
  target:=r.Path
  for _,param:=range []string{"circleID","memberID","newKeyID","subscriptionID"}{target=strings.ReplaceAll(target,"{"+param+"}",idOf(1))}
  if r.ID=="appendMessage"{target+="?atHead=0"};if r.ID=="fetchMessages"{target+="?after=0&limit=999"}
  got,d:=routeTarget(r.Method,target);if d!=nil||got.ID!=r.ID{t.Fatal("route catalogue failure",r.ID)}
  ev.RouteChecks=append(ev.RouteChecks,routeCheck{r.Method,target,r.ID,200})
 }
 for _,a:=range aliases{_,d:=routeTarget("GET",a.target);ev.RouteChecks=append(ev.RouteChecks,routeCheck{"GET",a.target,"",d.Status})}
 for _,target:=range []string{path+"/head/",path+"/welcomes/?x=1",path+"/receipts",path+"/messages?after=01",path+"/messages?after=18446744073709551616",path+"/messages?after=0&limit=0",path+"/messages?limit=1&after=0","/v1/circles/invalid/head"}{
  _,d:=routeTarget("GET",target);if d==nil{t.Fatal("expected invalid route",target)};ev.RouteChecks=append(ev.RouteChecks,routeCheck{"GET",target,"",d.Status})
 }
 // Only synthetic fixture bytes go into test evidence, never actual user data.
 if out:=os.Getenv("CDA_INGRESS_WITNESS_OUT");out!=""{
  if e=os.MkdirAll(filepath.Dir(out),0755);e!=nil{t.Fatal(e)}
  data,e:=json.Marshal(ev);if e!=nil{t.Fatal(e)}
  if e=os.WriteFile(out,data,0600);e!=nil{t.Fatal(e)}
 }
 t.Logf("C03_4C1_TLS_WITNESS_COMPLETE runtime=%s actualTLSExchanges=%d routeChecks=%d",runtime.Version(),len(ev.Observations),len(ev.RouteChecks))
}
