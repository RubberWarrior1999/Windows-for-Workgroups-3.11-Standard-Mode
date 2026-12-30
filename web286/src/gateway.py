"""Read-only text gateway on a dedicated, host-only link."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from reader import get, Problem, lan_address, local_addresses
import argparse

class FixedHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def setup(self):
        self.request.settimeout(6)
        super().setup()
    def do_GET(self):
        if self.client_address[0]!="192.0.2.2" or not self.path.startswith("/read/") or self.headers.get("Host")!="192.0.2.1:8080":
            self.send_error(404);return
        address=self.path[6:]
        if hasattr(self.server,'allow_url') and not self.server.allow_url(address):
            self.send_error(403);return
        interactive=self.headers.get('X-WEB286')=='3'
        try:
            opts={'interactive':True} if interactive else {}
            body,info=get(address,getattr(self.server,'allowed_lan',()),**opts)
            code=200
        except Problem as ex:
            code=ex.code
            body=str(ex).encode("cp1252",errors="replace")
            info={'status':code}
        if hasattr(self.server,'report'):self.server.report(address,info,body)
        print("HTTP",code,len(body),"bytes",flush=True)
        self.send_response(code)
        self.send_header("Content-Type","text/html" if code==200 and not interactive else "text/plain")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Connection","close")
        self.end_headers()
        for i in range(0,len(body),512):
            self.wfile.write(body[i:i+512])
    def log_message(self,*args):
        pass

class PrivateHTTP(HTTPServer):
    def verify_request(self,request,address):
        return address[0]=="192.0.2.2"

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lan",type=lan_address,action="append",default=[],
                        help="Autorizar una IPv4 privada literal de otro equipo")
    args=parser.parse_args()
    if set(args.lan)&set(map(str,local_addresses())):
        parser.error("La direccion indicada pertenece al anfitrion.")
    with PrivateHTTP(("192.0.2.1",8080),FixedHandler) as server:
        server.allowed_lan=tuple(args.lan)
        print("WEB286 | 192.0.2.1:8080 | Cliente 192.0.2.2 | Ctrl+C para salir")
        try:server.serve_forever()
        except KeyboardInterrupt:pass
