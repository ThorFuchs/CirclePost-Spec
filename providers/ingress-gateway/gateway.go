// Package gateway is the isolated C03.4C.1 first-TLS boundary candidate.
// No public listener, backend relay, membership authority, database or
// deployment configuration. crypto/tls terminates TLS; net/http.ReadRequest
// parses HTTP and decodes framing. The bounded pre-parser witness preserves
// original bytes and rejects lossy/ambiguous representations; it is not a
// separate general HTTP parser or a second CDA authorization implementation.
package gateway

import (
 "bufio"
 "bytes"
 "context"
 "crypto/tls"
 "errors"
 "io"
 "net"
 "net/http"
 "net/url"
 "regexp"
 "strconv"
 "strings"
 "time"
)

const (
 MaxTarget = 4096
 MaxHeaders = 16384
 MaxControl = 16384
 MaxAppend = 65536
 // Transport engineering bounds, separate from advertised protocol caps.
 // No request exceeds this absolute deadline, even when fragmented.
 maxHeaderWire = 131072
 maxConnectionTime = 5 * time.Second
)
type route struct{ Method, Path, ID, Media string }
type Rejection struct{ Status int; Code string }
func reject(status int,code string)*Rejection{return &Rejection{status,"cda."+code}}
func invalid()*Rejection{return reject(400,"invalid_request")}
func unavailable()*Rejection{return reject(503,"provider_unavailable")}
func absent()*Rejection{return reject(404,"resource_not_found")}

// The envelope is an observation, NOT a proof of gateway identity or an
// admission token. No trust booleans. Header strings encode exact Latin-1
// octet views; JSON transport must preserve them. Body is owned exact
// decoded content; base64 JSON only for internal evidence/relay candidates.
type Envelope struct {
 Method string       `json:"method"`
 RawTarget string    `json:"rawTarget"`
 ExternalOrigin string `json:"externalOrigin"`
 Authority string    `json:"authority"`
 HTTPVersion string  `json:"httpVersion"`
 HeaderOccurrences [][2]string `json:"headerOccurrences"`
 Body []byte         `json:"body"`
 Operation string    `json:"operation"`
}
type Boundary struct{ origin,host,sni string; tlsConfig *tls.Config }

// Only a deployment-owned pinned canonical HTTPS DNS origin is accepted.
// Certificate provisioning/identity and actual listener exclusivity remain
// separate qualification gates. No origin derived from incoming headers.
func NewBoundary(origin string,config *tls.Config)(*Boundary,error){
 u,e:=url.Parse(origin)
 if e!=nil||u==nil||u.Scheme!="https"||u.User!=nil||u.Host==""||origin!="https://"+u.Host||
  u.Host!=strings.ToLower(u.Host)||len(origin)>512||u.Port()=="443"||net.ParseIP(u.Hostname())!=nil||!dnsHost(u.Hostname())||config==nil||len(config.Certificates)==0{
  return nil,errors.New("invalid pinned HTTPS DNS origin or TLS configuration")
 }
 if port:=u.Port();port!=""{
  n,e:=strconv.ParseUint(port,10,16);if e!=nil||n==0||strconv.FormatUint(n,10)!=port{return nil,errors.New("invalid port")}
 }else if u.Host!=u.Hostname(){return nil,errors.New("invalid authority")}
 c:=config.Clone()
 c.MinVersion=tls.VersionTLS12;c.NextProtos=[]string{"http/1.1"}
 // No alternative config callback may silently change TLS/ALPN policy.
 c.GetConfigForClient=nil;c.GetCertificate=nil
 return &Boundary{origin,u.Host,u.Hostname(),c},nil
}
func dnsHost(host string)bool{
 if len(host)>253||host==""{return false}
 for _,label:=range strings.Split(host,"."){
  if len(label)==0||len(label)>63||label[0]=='-'||label[len(label)-1]=='-'{return false}
  for _,c:=range []byte(label){if !(c>='a'&&c<='z'||c>='0'&&c<='9'||c=='-'){return false}}
 }
 return true
}
func token(s string)bool{
 if s==""{return false}
 for _,c:=range []byte(s){
  if !(c>='a'&&c<='z'||c>='A'&&c<='Z'||c>='0'&&c<='9'||strings.ContainsRune("!#$%&'*+-.^_|~\x60",rune(c))){return false}
 };return true
}
func valueOK(v string)bool{for _,c:=range []byte(v){if c!=9&&(c<32||c==127){return false}};return true}
func latin1(v string)string{r:=make([]rune,len(v));for i,b:=range []byte(v){r[i]=rune(b)};return string(r)}
func trim(v string)string{return strings.Trim(v," \t")}
var id=regexp.MustCompile("^[A-Za-z0-9_-]{21}[AQgw]$")
var pathChars=regexp.MustCompile("^/[A-Za-z0-9_/-]*$")
var queryChars=regexp.MustCompile("^[A-Za-z0-9_=&-]+$")
var digits=regexp.MustCompile("^(0|[1-9][0-9]*)$")
var positive=regexp.MustCompile("^[1-9][0-9]*$")
var receiptSegments=map[string]bool{"receipts":true,"delivery-receipts":true,"read-receipts":true,"endpoint-receipts":true,"acknowledgements":true,"acks":true,"cursors":true,"read-markers":true}
func routeTarget(method,target string)(route,*Rejection){
 if len(target)>MaxTarget{return route{},reject(414,"invalid_request")}
 if !token(method){return route{},invalid()}
 path,q,hasQuery:=strings.Cut(target,"?")
 if !pathChars.MatchString(path)||strings.Contains(path,"//")||(hasQuery&&!queryChars.MatchString(q)){return route{},invalid()}
 seg:=strings.Split(strings.TrimPrefix(path,"/"),"/")
 if len(seg)>=4&&seg[0]=="v1"&&seg[1]=="circles"&&seg[2]!=""{
  if seg[3]=="welcomes"&&(len(seg)==4||len(seg)==5&&seg[4]==""){return route{},absent()}
  for _,s:=range seg[3:]{if receiptSegments[s]{return route{},absent()}}
 }
 for _,r:=range routes{
  parts:=strings.Split(strings.TrimPrefix(r.Path,"/"),"/")
  if method!=r.Method||len(parts)!=len(seg){continue}
  matched:=true
  for i,s:=range parts{if !strings.HasPrefix(s,"{")&&s!=seg[i]{matched=false;break}}
  if !matched{continue}
  for i,s:=range parts{if strings.HasPrefix(s,"{")&&!id.MatchString(seg[i]){return route{},invalid()}}
  switch r.ID{
  case "appendMessage":
   v,ok:=strings.CutPrefix(q,"atHead=");n,e:=strconv.ParseUint(v,10,64)
   if !hasQuery||!ok||!digits.MatchString(v)||e!=nil||n==^uint64(0){return route{},invalid()}
  case "fetchMessages":
   v,ok:=strings.CutPrefix(q,"after=");a,l,hasLimit:=strings.Cut(v,"&limit=")
   _,e:=strconv.ParseUint(a,10,64)
   if !hasQuery||!ok||!digits.MatchString(a)||e!=nil||(hasLimit&&!positive.MatchString(l)){return route{},invalid()}
  default:if hasQuery{return route{},invalid()}
  }
  return r,nil
 }
 return route{},absent()
}
type rawHead struct{ bytes []byte; method,target string; occurrences [][2]string; fields map[string][]string }
func readHead(br *bufio.Reader)(rawHead,*Rejection){
 var h rawHead;h.fields=map[string][]string{}
 line,err:=br.ReadSlice('\n')
 if err!=nil{if err==bufio.ErrBufferFull{return h,reject(414,"invalid_request")};return h,invalid()}
 if len(line)>MaxTarget+256{return h,reject(414,"invalid_request")}
 if !bytes.HasSuffix(line,[]byte("\r\n")){return h,invalid()}
 parts:=strings.Split(string(line[:len(line)-2])," ")
 if len(parts)!=3||!token(parts[0])||parts[2]!="HTTP/1.1"||parts[1]==""{return h,invalid()}
 h.method,h.target=parts[0],parts[1]
 if len(h.target)>MaxTarget{return h,reject(414,"invalid_request")}
 h.bytes=append(h.bytes,line...)
 total:=0
 for{
  line,err=br.ReadSlice('\n')
  if err!=nil{if err==bufio.ErrBufferFull{return h,reject(431,"invalid_request")};return h,invalid()}
  if len(h.bytes)+len(line)>maxHeaderWire{return h,reject(431,"invalid_request")}
  if !bytes.HasSuffix(line,[]byte("\r\n")){return h,invalid()}
  h.bytes=append(h.bytes,line...)
  if len(line)==2{break}
  name,val,ok:=strings.Cut(string(line[:len(line)-2]),":")
  // No obs-fold, whitespace before colon, control octets or invalid name.
  if !ok||!token(name)||!valueOK(val){return h,invalid()}
  // Preserve all bytes after the colon (including OWS) for the existing
  // verifier's conservative original-occurrence byte accounting.
  total+=len(name)+len(val)
  if total>MaxHeaders{return h,reject(431,"invalid_request")}
  h.occurrences=append(h.occurrences,[2]string{name,latin1(val)})
  key:=strings.ToLower(name);h.fields[key]=append(h.fields[key],trim(val))
 }
 return h,nil
}
type frame struct{ cap int; length int64; chunked bool }
func checkFrame(h rawHead,r route)(frame,*Rejection){
 f:=frame{}
 if r.Media!=""{f.cap=MaxControl;if r.ID=="appendMessage"{f.cap=MaxAppend}}
 for k,values:=range h.fields{
  if k=="authorization"||k=="cookie"||k=="range"||k=="content-encoding"||k=="trailer"||strings.HasPrefix(k,"if-"){return f,invalid()}
  // Candidate narrow HTTP/1.1 transport profile. No upgrade/tunnel or
  // provisional expect flow. Explicit compatibility gate before enablement.
  if k=="upgrade"||k=="expect"||k=="proxy-authorization"||k=="proxy-connection"||k=="te"{return f,invalid()}
  if k=="connection"{for _,v:=range values{if !strings.EqualFold(v,"close")&&!strings.EqualFold(v,"keep-alive"){return f,invalid()}}}
 }
 for _,k:=range []string{"content-type","content-digest","content-length","transfer-encoding","cda-message-id"}{if len(h.fields[k])>1{return f,invalid()}}
 if r.ID!="appendMessage"&&len(h.fields["cda-message-id"])>0{return f,invalid()}
 lengths,tes:=h.fields["content-length"],h.fields["transfer-encoding"]
 if len(lengths)>0&&len(tes)>0{return f,invalid()}
 if len(lengths)==1{
  v:=lengths[0]
  if !digits.MatchString(v){return f,invalid()}
  if len(v)>5{if f.cap==0{return f,invalid()};return f,reject(413,"payload_too_large")}
  n,e:=strconv.ParseInt(v,10,64);if e!=nil{return f,invalid()}
  if n>int64(f.cap){if f.cap==0{return f,invalid()};return f,reject(413,"payload_too_large")}
  f.length=n
 }
 if len(tes)==1{
  if f.cap==0||!strings.EqualFold(tes[0],"chunked"){return f,invalid()}
  f.chunked=true;f.length=-1
 }
 if f.cap==0{
  if len(h.fields["content-type"])>0||len(h.fields["content-digest"])>0{return f,invalid()}
 }else{
  if len(h.fields["content-type"])!=1||h.fields["content-type"][0]!=r.Media{return f,reject(415,"unsupported_media_type")}
  if !f.chunked&&f.length==0{return f,invalid()}
 }
 for _,k:=range []string{"signature","signature-input","cda-member-id"}{if len(h.fields[k])>1{return f,reject(401,"authentication_failed")}}
 return f,nil
}
// Bound bytes consumed by the established transfer decoder, including chunk
// framing overhead and any read-ahead. Store only a bounded owned capture.
type capture struct{ reader io.Reader; remaining int; bytes []byte }
func(c *capture)Read(p []byte)(int,error){
 if c.remaining<=0{return 0,errors.New("bounded wire capture exhausted")}
 if len(p)>c.remaining{p=p[:c.remaining]}
 n,e:=c.reader.Read(p);c.remaining-=n;c.bytes=append(c.bytes,p[:n]...);return n,e
}
var hexDigits=regexp.MustCompile("^[0-9A-Fa-f]+$")
// A validation-only witness of strict chunk wire form against the bytes
// actually decoded by net/http. Never used to decode/forward a second body.
// C.1 supports basic RFC chunking only: extensions are not yet qualified.
func exactChunkWire(wire,decoded []byte)bool{
 offset:=0
 for{
  j:=bytes.Index(wire,[]byte("\r\n"));if j<=0||j>16{return false}
  s:=string(wire[:j]);if !hexDigits.MatchString(s){return false}
  size,e:=strconv.ParseUint(s,16,64);if e!=nil{return false}
  wire=wire[j+2:]
  if size==0{return offset==len(decoded)&&bytes.Equal(wire,[]byte("\r\n"))}
  if size>uint64(len(decoded)-offset)||size>uint64(len(wire))||len(wire)-int(size)<2{return false}
  n:=int(size);if !bytes.Equal(wire[:n],decoded[offset:offset+n])||!bytes.Equal(wire[n:n+2],[]byte("\r\n")){return false}
  offset+=n;wire=wire[n+2:]
 }
}
// Capture exactly ONE request from an actual TLS connection. Caller owns
// the socket and MUST close after the request/response. No second request,
// retry, routing lookup, or persistent side effect is performed here.
// A deployment listener still needs bounded concurrent connections and
// admission/abuse policy; this local component has no listening API.
func(b *Boundary) Capture(ctx context.Context,conn net.Conn)(*tls.Conn,*Envelope,*Rejection){
 t:=tls.Server(conn,b.tlsConfig)
 deadline:=time.Now().Add(maxConnectionTime)
 if d,ok:=ctx.Deadline();ok&&d.Before(deadline){deadline=d}
 if err:=t.SetDeadline(deadline);err!=nil{return t,nil,unavailable()}
 if err:=t.HandshakeContext(ctx);err!=nil{return t,nil,&Rejection{0,"tls_failed"}}
 state:=t.ConnectionState()
 if !state.HandshakeComplete||state.ServerName!=b.sni||
  (state.NegotiatedProtocol!=""&&state.NegotiatedProtocol!="http/1.1"){return t,nil,invalid()}
 br:=bufio.NewReaderSize(t,maxHeaderWire)
 h,denial:=readHead(br);if denial!=nil{return t,nil,denial}
 hosts:=h.fields["host"]
 if len(hosts)!=1||hosts[0]!=b.host{return t,nil,invalid()}
 r,denial:=routeTarget(h.method,h.target);if denial!=nil{return t,nil,denial}
 f,denial:=checkFrame(h,r);if denial!=nil{return t,nil,denial}
 // ReadRequest is the single maintained HTTP/body parser; compare its
 // result with the exact bounded original head, not its normalized URL.
 capWire:=f.cap+4096
 if f.chunked{capWire=8*f.cap+8192}
 seen:=&capture{reader:br,remaining:capWire}
 input:=bufio.NewReader(io.MultiReader(bytes.NewReader(h.bytes),seen))
 req,err:=http.ReadRequest(input)
 if err!=nil{return t,nil,invalid()}
 if req.Method!=h.method||req.RequestURI!=h.target||req.Proto!="HTTP/1.1"||req.Host!=b.host||req.URL.IsAbs()||req.URL.Host!=""||req.ContentLength!=f.length{return t,nil,invalid()}
 if f.chunked{
  if len(req.TransferEncoding)!=1||req.TransferEncoding[0]!="chunked"{return t,nil,invalid()}
 }else if len(req.TransferEncoding)!=0{return t,nil,invalid()}
 // Cross-check every security/header occurrence the parser exposes.
 // Host and framing are special parser fields checked separately above.
 for k,vs:=range h.fields{
  if k=="host"||k=="content-length"||k=="transfer-encoding"{continue}
  actual:=req.Header.Values(k)
  if len(vs)!=len(actual){return t,nil,invalid()}
  for i,v:=range vs{if v!=actual[i]{return t,nil,invalid()}}
 }
 content,err:=io.ReadAll(io.LimitReader(req.Body,int64(f.cap)+1))
 if len(content)>f.cap{return t,nil,reject(413,"payload_too_large")}
 if err!=nil||len(req.Trailer)!=0{return t,nil,invalid()}
 if f.cap>0&&len(content)==0{return t,nil,invalid()}
 if f.chunked{
  if !exactChunkWire(seen.bytes,content){return t,nil,invalid()}
 }else if int64(len(content))!=f.length||!bytes.Equal(seen.bytes,content){return t,nil,invalid()}
 // No buffered pipelined bytes are passed downstream. The caller closes
 // this connection, so later input never becomes another request.
 if br.Buffered()!=0||input.Buffered()!=0{return t,nil,invalid()}
 if content==nil{content=[]byte{}}
 return t,&Envelope{h.method,h.target,b.origin,b.host,"1.1",h.occurrences,content,r.ID},nil
}
