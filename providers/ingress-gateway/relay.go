// C03.4C.2 local authenticated relay candidate. No listener deployment,
// membership authority, retry, cache, persistent state or credentials here.
package gateway

import (
 "bytes"
 "context"
 "crypto/sha256"
 "crypto/subtle"
 "crypto/tls"
 "crypto/x509"
 "encoding/json"
 "errors"
 "fmt"
 "io"
 "net"
 "net/http"
 "net/url"
 "strconv"
 "strings"
 "time"
)
const MaxEnvelopeBytes=393216
const maxResponseHeader=16384
const relayPath="/internal/relay"
const challenge="CDA-Signature realm=\"cda-v1\""
type Relay struct{ endpoint string; client *http.Client }

// Require both normal chain/hostname validation and exact peer pin; no
// ambient proxy, redirect, TLS resumption or automatic request replay.
// This constructor is for an explicitly configured private HTTPS endpoint,
// not a value derived from a public request.
func NewRelay(endpoint string, roots *x509.CertPool, identity tls.Certificate, serverPin [32]byte)(*Relay,error){
 u,e:=url.Parse(endpoint)
 if e!=nil||u==nil||u.Scheme!="https"||u.Host==""||u.User!=nil||u.Path!=relayPath||u.RawPath!=""||u.RawQuery!=""||u.ForceQuery||u.Fragment!=""||roots==nil||len(identity.Certificate)==0||identity.PrivateKey==nil||serverPin==([32]byte{}){
  return nil,errors.New("invalid private relay configuration")
 }
 tlsConfig:=&tls.Config{RootCAs:roots.Clone(),Certificates:[]tls.Certificate{identity},ServerName:u.Hostname(),MinVersion:tls.VersionTLS13,
  NextProtos:[]string{"http/1.1"},SessionTicketsDisabled:true,
  VerifyConnection:func(s tls.ConnectionState)error{
   if len(s.VerifiedChains)==0||len(s.PeerCertificates)==0||s.DidResume||s.NegotiatedProtocol!="http/1.1"{return errors.New("unqualified relay TLS")}
   digest:=sha256.Sum256(s.PeerCertificates[0].Raw)
   if subtle.ConstantTimeCompare(digest[:],serverPin[:])!=1{return errors.New("relay peer identity mismatch")}
   return nil
  }}
 transport:=&http.Transport{TLSClientConfig:tlsConfig,Proxy:nil,DisableKeepAlives:true,DisableCompression:true,
  ForceAttemptHTTP2:false,MaxResponseHeaderBytes:maxResponseHeader,
  DialContext:(&net.Dialer{Timeout:2*time.Second}).DialContext,TLSHandshakeTimeout:2*time.Second,ResponseHeaderTimeout:4*time.Second}
 return &Relay{endpoint,&http.Client{Transport:transport,Timeout:maxConnectionTime,CheckRedirect:func(*http.Request,[]*http.Request)error{return http.ErrUseLastResponse}}},nil
}

type relayResult struct{ status int; headers http.Header; body []byte }
func problemResult(d *Rejection) relayResult{
 title:="Request denied."
 if d.Status==401{title="Authentication failed.";if d.Code=="cda.authentication_required"{title="Authentication required."}}
 if d.Status==404{title="Resource not found."}
 if d.Status==503{title="Provider unavailable."}
 body,_:=json.Marshal(map[string]any{"type":"about:blank","title":title,"status":d.Status,"code":d.Code})
 h:=http.Header{"Cache-Control":[]string{"no-store"},"Content-Type":[]string{"application/problem+json"}}
 if d.Status==401{h.Set("WWW-Authenticate",challenge)}
 return relayResult{d.Status,h,body}
}
func responseCap(op string,status int)int64{if op=="fetchMessages"&&status==200{return 1048576};return 16384}
func single(h http.Header,name string)(string,bool){v:=h.Values(name);return func()(string,bool){if len(v)!=1{return "",false};return v[0],true}()}
func validateRelayResponse(op string,response *http.Response)(relayResult,error){
 bad:=errors.New("invalid relay response")
 rule,ok:=responseRules[op][response.StatusCode]
 if !ok{return relayResult{},bad}
 h:=response.Header
 total:=0
 for k,values:=range h{for _,v:=range values{total+=len(k)+len(v);if total>maxResponseHeader{return relayResult{},bad}}}
 if cc,ok:=single(h,"Cache-Control");!ok||cc!="no-store"{return relayResult{},bad}
 for _,k:=range []string{"Content-Encoding","Content-Range","ETag","Last-Modified","Location","Set-Cookie","Trailer","Vary","Age","Expires","Content-Location","Refresh"}{if len(h.Values(k))>0{return relayResult{},bad}}
 if response.StatusCode==401{
  if v,ok:=single(h,"WWW-Authenticate");!ok||v!=challenge{return relayResult{},bad}
 }else if len(h.Values("WWW-Authenticate"))>0{return relayResult{},bad}
 if v,ok:=single(h,"Retry-After");ok{
  n,e:=strconv.ParseUint(v,10,64)
  if (response.StatusCode!=429&&response.StatusCode!=503)||!positive.MatchString(v)||e!=nil||n>7776000{return relayResult{},bad}
 }else if response.StatusCode==429||len(h.Values("Retry-After"))>0{return relayResult{},bad}
 if rule.Media==""{if len(h.Values("Content-Type"))!=0{return relayResult{},bad}}else if v,ok:=single(h,"Content-Type");!ok||v!=rule.Media{return relayResult{},bad}
 cap:=responseCap(op,response.StatusCode)
 if response.ContentLength>cap{return relayResult{},bad}
 body,e:=io.ReadAll(io.LimitReader(response.Body,cap+1))
 if e!=nil||int64(len(body))>cap||len(response.Trailer)!=0||(response.ContentLength>=0&&int64(len(body))!=response.ContentLength){return relayResult{},bad}
 if rule.Media==""{if len(body)!=0{return relayResult{},bad}}else{
  // The trusted backend also applies the shared strict JSON parser. This
  // is a projection guard, not a second application-schema validator.
  var object map[string]json.RawMessage
  if e=json.Unmarshal(body,&object);e!=nil||object==nil{return relayResult{},bad}
  if len(rule.Codes)>0{
   var code,kind,title string;var status int
   if json.Unmarshal(object["code"],&code)!=nil||json.Unmarshal(object["status"],&status)!=nil||json.Unmarshal(object["type"],&kind)!=nil||json.Unmarshal(object["title"],&title)!=nil||status!=response.StatusCode||kind!="about:blank"||title==""{return relayResult{},bad}
   matched:=false;for _,c:=range rule.Codes{if c==code{matched=true;break}};if !matched{return relayResult{},bad}
  }
 }
 // Never forward arbitrary backend fields, cookies, redirect, validators,
 // cache or internal routing/identity metadata. Preserve exact content.
 out:=http.Header{"Cache-Control":[]string{"no-store"}}
 for _,k:=range []string{"Content-Type","WWW-Authenticate","Retry-After"}{if v,ok:=single(h,k);ok{out.Set(k,v)}}
 return relayResult{response.StatusCode,out,body},nil
}
func(r *Relay) forward(ctx context.Context,env *Envelope)(relayResult,error){
 if r==nil||env==nil{return relayResult{},errors.New("missing relay")}
 // Marshal only the closed observational struct. External headers are
 // inert occurrence data, NEVER promoted to backend transport headers.
 body,e:=json.Marshal(env);if e!=nil||len(body)>MaxEnvelopeBytes{return relayResult{},errors.New("envelope bound")}
 req,e:=http.NewRequestWithContext(ctx,"POST",r.endpoint,bytes.NewReader(body));if e!=nil{return relayResult{},e}
 req.GetBody=nil // no automatic replay of this signed request
 req.Close=true;req.Header.Set("Content-Type","application/json");req.Header.Set("Cache-Control","no-store")
 response,e:=r.client.Do(req);if e!=nil{return relayResult{},e}
 defer response.Body.Close()
 return validateRelayResponse(env.Operation,response)
}
// ServeOne owns and closes exactly one first-ingress TLS connection. No
// retry after transport uncertainty. Complete bounded response validation
// before emitting any CDA success. Production listener/abuse limits and
// actual deployed backend identity remain unqualified.
func ServeOne(ctx context.Context,conn net.Conn,b *Boundary,r *Relay)error{
 defer conn.Close()
 ctx,cancel:=context.WithTimeout(ctx,maxConnectionTime);defer cancel()
 t,env,d:=b.Capture(ctx,conn)
 if d!=nil&&d.Status==0{return errors.New("TLS failed")}
 var result relayResult
 if d!=nil{result=problemResult(d)}else{
  var e error
  result,e=r.forward(ctx,env)
  if e!=nil{result=problemResult(unavailable())}
 }
 if e:=ctx.Err();e!=nil{return e}
 response:=&http.Response{StatusCode:result.status,Status:fmt.Sprintf("%d %s",result.status,http.StatusText(result.status)),Proto:"HTTP/1.1",ProtoMajor:1,ProtoMinor:1,Header:result.headers,Body:io.NopCloser(bytes.NewReader(result.body)),ContentLength:int64(len(result.body)),Close:true}
 return response.Write(t)
}
