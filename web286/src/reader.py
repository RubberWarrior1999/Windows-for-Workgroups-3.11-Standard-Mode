"""Read-only text pages for WEB286 with per-destination checks."""
import html
from html.parser import HTMLParser
import http.client
import ipaddress
import socket
import ssl
import hashlib
import re
import time
from urllib.parse import urlsplit, urljoin, quote

class Problem(Exception):
    def __init__(self,code,message):
        super().__init__(message)
        self.code=code

class Reader(HTMLParser):
    def __init__(self,base=None):
        super().__init__(convert_charrefs=True)
        self.base=base
        self.links=[]
        self.linkbytes=0
        self.search=None
        self.form=None
        self.parts=[]
        self.skip=None
        self.title=False
        self.scripted=False
        self.body_text=[]
    def handle_starttag(self,tag,attrs):
        if self.skip:return
        if self.base and tag in ('a','form','input'):
            a={k:(v or '') for k,v in attrs}
            if tag=='a':
                target=self.absolute(a.get('href',''))
                if target:
                    if target not in self.links and len(self.links)<32 and self.linkbytes+len(target)+4<=2200:
                        self.links.append(target)
                        self.linkbytes+=len(target)+4
                    if target in self.links:self.parts.append(' [%d] '%(self.links.index(target)+1))
            elif tag=='form':
                self.form=None
                if a.get('method','get').lower()=='get':
                    dest=self.absolute(a.get('action') or self.base)
                    if dest and urlsplit(dest)[:2]==urlsplit(self.base)[:2]:
                        self.form=[dest.split('?')[0],None]
            elif self.form:
                kind=a.get('type','text').lower()
                if kind in ('submit','button','reset'):return
                if kind in ('search','text') and a.get('name') in ('q','s','query','search') and self.form[1] is None:
                    self.form[1]=a['name']
                else:self.form=None
        if tag in ('textarea','select'):self.form=None
        if tag=="script":self.scripted=True
        if tag in ("script","style","template","iframe","svg","noscript","audio","video","object"):
            self.skip=tag
            return
        if tag=="title":self.title=True
        if tag in ("p","br","hr","article","section","div","tr","li","title","h1","h2","h3","h4","h5","h6","nav","header","footer"):
            self.parts.append("\n")
        if tag=="img":
            alt=dict(attrs).get("alt") or ""
            if alt:self.parts.append(" "+alt+" ")
    def absolute(self,value):
        if not value or value.startswith('#') or len(value)>512:return
        try:
            target=urljoin(self.base,value).split('#')[0]
            u,h,port=parse(target)
            if len(target)>199 or (self.base.startswith('https:') and u.scheme!='https'):return
            return target
        except (ValueError,Problem):return
    def handle_endtag(self,tag):
        if self.skip:
            if tag==self.skip:self.skip=None
            return
        if tag=="title":self.title=False
        if tag=='form' and self.form:
            dest,key=self.form
            if key and not self.search and len(dest)<145:self.search=dest+'?'+key+'='
            self.form=None
        if tag in ("p","li","div","tr","h1","h2","h3","h4","title","article","section","nav","header"):
            self.parts.append("\n")
        if tag in ("td","span","a","button","label"):self.parts.append(" ")
    def handle_data(self,data):
        if not self.skip:
            s=re.sub(r"\s+"," ",data)
            self.parts.append(s)
            if not self.title:self.body_text.append(s)
    def result(self):
        text=" ".join(" ".join(self.body_text).split())
        if self.scripted and (not text or (len(text)<220 and re.search(r"enable javascript|javascript (is required|to run)|activa javascript",text,re.I))):
            raise Problem(422,"La pagina requiere JavaScript o no ofrece texto estatico.")
        if not text:raise Problem(415,"No hay texto compatible en la pagina.")
        return "".join(self.parts)

def reduce_page(raw,mime,charset,base=None):
    if mime not in ("text/html","application/xhtml+xml","text/plain"):
        raise Problem(415,"Formato no compatible. Solo se puede leer HTML o texto.")
    if re.search(br'charset\s*=\s*["\x27]?utf-8',raw[:2048],re.I):charset="utf-8"
    if not charset:
        try:raw.decode("utf8");charset="utf8"
        except UnicodeDecodeError:charset="windows-1252"
    if charset.lower() not in ("utf8","utf-8","us-ascii","ascii","latin1","iso-8859-1","windows-1252","cp1252"):
        raise Problem(415,"Codificacion de texto no compatible.")
    text=raw.decode(charset,errors="replace")
    page=Reader(base)
    if mime!="text/plain":
        page.feed(text);page.close()
        text=page.result()
    if base:
        # Length-bounded ASCII metadata followed by CP1252 display text.
        header=['WEB3']+(['F '+page.search] if page.search else [])+['L '+url for url in page.links]
        prefix=('\r\n'.join(header)+'\r\n\r\n').encode('ascii')
        lines=[' '.join(row.split()) for row in text.replace('\x00',' ').splitlines() if row.strip()]
        if not lines:raise Problem(415,'No hay texto compatible en la pagina.')
        content='\r\n'.join(lines).encode('cp1252','replace')
        if len(content)+len(prefix)>7750:
            content=content[:7750-len(prefix)]+b'\r\n[Vista parcial]'
        return prefix+content
    result=bytearray(b"<html><body>")
    for row in text.splitlines():
        row=" ".join(row.split())
        if not row:continue
        row=html.escape(row,quote=False).encode("cp1252",errors="replace")
        remaining=7600-len(result)
        if len(row)+9>remaining:
            if remaining>30:result.extend(b"<p>"+row[:remaining-10]+b"</p>\r\n")
            result.extend(b"<p>[Vista parcial por limite de memoria]</p>\r\n")
            break
        result.extend(b"<p>"+row+b"</p>\r\n")
    if len(result)<=12:raise Problem(415,"No hay texto compatible en la pagina.")
    return bytes(result)+b"</body></html>"

def parse(address):
    if not address or len(address)>1024 or "\\" in address or any(ord(c)<33 or ord(c)>126 for c in address):
        raise Problem(400,"Direccion no valida. Usa un dominio y una ruta sin espacios.")
    try:
        u=urlsplit(address)
        port=u.port
        host=u.hostname or ""
    except ValueError:raise Problem(400,"Direccion no valida.")
    if u.scheme not in ("https","http") or port not in (None,443 if u.scheme=="https" else 80):
        raise Problem(400,"Solo se permiten HTTP y HTTPS en sus puertos habituales.")
    if u.username is not None or u.password is not None or "." not in host or len(host)>253 or not re.fullmatch(r"[a-z0-9.-]+",host) or host.endswith((".local",".localhost",".internal",".lan")):
        raise Problem(403,"Solo sitios publicos. No se permiten credenciales ni destinos locales.")
    return u,host,port or (443 if u.scheme=="https" else 80)

def local_addresses():
    try:
        import psutil
        addresses={ipaddress.IPv4Address(r.address) for rows in psutil.net_if_addrs().values()
                   for r in rows if r.family==socket.AF_INET}
    except Exception as exc:
        raise Problem(503,"No se pudieron comprobar las direcciones del anfitrion.") from exc
    if not addresses:raise Problem(503,"Sin inventario de red del anfitrion.")
    return addresses

def lan_address(text):
    addr=ipaddress.IPv4Address(text)
    if not any(addr in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
        raise ValueError("Se necesita una direccion IPv4 privada concreta.")
    return str(addr)

def pinned(host,port,timeout,allowed=frozenset()):
    try:
        literal=ipaddress.IPv4Address(host)
    except ValueError:
        addrs=[ipaddress.IPv4Address(item[4][0]) for item in
               socket.getaddrinfo(host,port,socket.AF_INET,socket.SOCK_STREAM)]
    else:
        addrs=[literal]
    if not addrs:raise socket.gaierror()
    local=local_addresses()
    for addr in addrs:
        if addr in local or addr.is_loopback or addr.is_link_local or addr.is_multicast or addr.is_unspecified or addr.is_reserved:
            raise Problem(403,"Acceso al anfitrion o destino reservado bloqueado.")
        if not addr.is_global and not (host==str(addr) and host in allowed):
            if host!=str(addr):
                raise Problem(403,"El DNS devolvio una IP no publica. La pasarela detuvo la conexion antes de contactar al sitio.")
            raise Problem(403,"Destino privado o reservado. Comprueba el DNS o el permiso local.")
    ip=str(addrs[0])
    s=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        s.settimeout(timeout)
        s.connect((ip,port))
        peer=ipaddress.IPv4Address(s.getpeername()[0])
        if str(peer)!=ip or peer in local_addresses():
            raise Problem(403,"Destino inesperado. Peticion cancelada.")
        return s
    except Exception:
        s.close()
        raise

def get(address,lan=(),interactive=False):
    start=time.monotonic()
    permitted=frozenset(map(lan_address,lan))
    first_host=parse(address)[1]
    allowed={first_host} & permitted
    try:
        for hop in range(5):
            u,host,port=parse(address)
            if allowed and host!=first_host:
                raise Problem(403,"Redireccion fuera del equipo autorizado.")
            timeout=12-(time.monotonic()-start)
            if timeout<=0:raise TimeoutError()
            if u.scheme=="https":
                context=ssl.create_default_context()
                c=http.client.HTTPSConnection(host,port,timeout=timeout,context=context)
            else:c=http.client.HTTPConnection(host,port,timeout=timeout)
            try:
                c.sock=pinned(host,port,timeout,allowed)
                if u.scheme=="https":
                    c.sock=context.wrap_socket(c.sock,server_hostname=host)
                path=quote(u.path or "/",safe="/%:@!$&'()*+,;=-._~")
                if u.query:path+="?"+quote(u.query,safe="/?%:@!$&'()*+,;=-._~")
                c.request("GET",path,headers={"User-Agent":"WEB286/2.0 (Win16 text reader)","Accept":"text/html,application/xhtml+xml;q=0.9","Accept-Encoding":"identity","Connection":"close"})
                with c.getresponse() as r:
                    if r.status in (301,302,303,307,308):
                        target=urljoin(address,r.getheader("Location",""))
                        if u.scheme=="https" and urlsplit(target).scheme!="https":
                            raise Problem(403,"El sitio intenta redirigir a una conexion sin TLS.")
                        address=target
                        continue
                    if r.status!=200:raise Problem(502,"El sitio respondio HTTP "+str(r.status)+".")
                    if r.getheader("Content-Encoding","identity").lower()!="identity":raise Problem(415,"Compresion de pagina no compatible.")
                    if r.length and r.length>1048576:raise Problem(413,"Pagina demasiado grande para este lector.")
                    raw=bytearray()
                    while True:
                        if time.monotonic()-start>16:raise TimeoutError()
                        block=r.read1(32768)
                        if not block:break
                        raw.extend(block)
                        if len(raw)>1048576:raise Problem(413,"Pagina demasiado grande para este lector.")
                    if r.length:raise Problem(502,"La pagina llego incompleta.")
                    mime=r.headers.get_content_type()
                    body=reduce_page(raw,mime,r.headers.get_content_charset(),address if interactive else None)
                    return body,dict(url=address,status=200,mime=mime,raw=len(raw),upstream_sha256=hashlib.sha256(raw).hexdigest(),bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),when=time.time())
            finally:c.close()
        raise Problem(508,"Demasiadas redirecciones.")
    except ssl.SSLCertVerificationError:
        try:ipaddress.IPv4Address(host)
        except ValueError:raise Problem(526,"El certificado no es valido para este sitio.")
        raise Problem(526,"No se pudo validar el certificado para esa IP. Usa el dominio del sitio.")
    except ssl.SSLError:raise Problem(526,"No se pudo verificar la conexion TLS.")
    except socket.gaierror:raise Problem(502,"No se pudo resolver el dominio.")
    except TimeoutError:raise Problem(504,"El sitio tardo demasiado en responder.")
    except (OSError,http.client.HTTPException):raise Problem(502,"Error de comunicacion con el sitio.")
    except (UnicodeError,ValueError,RecursionError):raise Problem(415,"La pagina contiene datos incompatibles.")
