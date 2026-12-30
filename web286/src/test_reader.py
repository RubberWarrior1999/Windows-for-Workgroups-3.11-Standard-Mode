"""Offline checks. No DNS or external requests."""
import io
import unittest
import socket
from unittest.mock import patch
import reader
import gateway

class Endpoint:
    def __init__(self,request):
        self.source=io.BytesIO(request)
        self.output=bytearray()
    def makefile(self,*args):return self.source
    def sendall(self,b):self.output.extend(b)
    def settimeout(self,n):pass

class Tests(unittest.TestCase):
    def setUp(self):
        fake=patch('reader.local_addresses',return_value={reader.ipaddress.IPv4Address("192.168.0.10")})
        self.local=fake.start()
        self.addCleanup(fake.stop)
    def error(self,code,fn,*args):
        with self.assertRaises(reader.Problem)as m:fn(*args)
        self.assertEqual(code,m.exception.code)
    def test_public(self):
        for address in ['file:///x','http://u:p@example.org','https://host.local','https://example.org:8000','https://e.invalid\\x','http://e.example/\r\n']:
            with self.assertRaises(reader.Problem):reader.parse(address)
        self.assertEqual(reader.parse("https://example.org/a?b=3")[1],"example.org")
        for ip in ['127.0.0.1','192.168.1.1','192.0.2.1','10.1.2.3','169.254.1.2','0.0.0.0','224.0.0.1']:
            with patch('socket.getaddrinfo',return_value=[(0,0,0,0,(ip,80))]),patch('socket.socket')as c:
                self.error(403,reader.pinned,'e.invalid',80,1)
                c.assert_not_called()
    def test_format(self):
        self.error(415,reader.reduce_page,b'PNG','image/png',None)
        self.error(422,reader.reduce_page,b'<title>A</title><script>code</script>','text/html',None)
        self.error(415,reader.reduce_page,b'','text/plain',None)
        text=reader.reduce_page('<h1>Prueba</h1><script>hidden()</script><p>Español &amp; a</p>'.encode(),'text/html','UTF-8')
        self.assertNotIn(b'hidden',text)
        self.assertIn(b'Espa\xf1ol &amp; a',text)
        self.assertIn(b'Vista parcial',reader.reduce_page(b'a'*20000,'text/plain',None))
    def test_connection(self):
        for exc,code in [(socket.gaierror(),502),(TimeoutError(),504),(reader.ssl.SSLError(),526)]:
            with patch('reader.pinned',side_effect=exc):
                self.error(code,reader.get,'https://example.org/')
    def test_server(self):
        for value,status in [(None,200),(reader.Problem(415,'Formato'),415),(reader.Problem(422,'JavaScript'),422)]:
            ep=Endpoint(b'GET /read/https://example.org/a?b=3 HTTP/1.0\r\nHost: 192.0.2.1:8080\r\n\r\n')
            with patch('gateway.get',side_effect=value,return_value=(b'<p>Test</p>',{}))as cb:
                gateway.FixedHandler(ep,('192.0.2.2',1234),None)
                cb.assert_called_once_with('https://example.org/a?b=3',())
                h,b=ep.output.split(b'\r\n\r\n')
                self.assertTrue(h.startswith(('HTTP/1.0 '+str(status)).encode()))
                self.assertIn(('Content-Length: '+str(len(b))).encode(),h)
        self.assertFalse(gateway.PrivateHTTP.verify_request(None,None,('192.0.2.3',10)))
if __name__=='__main__':unittest.main()
