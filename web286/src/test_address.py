"""Offline HTTP and TLS identity tests with in-memory responses only."""
import io
import ipaddress
import ssl
import unittest
from unittest.mock import patch,MagicMock
import reader

SAMPLE="93.184.216.34"
LAN="192.168.0.1"
HOST="192.168.0.10"
def response(ip,redirect=None):
    sock=MagicMock()
    sock.getpeername.return_value=(ip,80)
    data=b'HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 4\r\n\r\nTest'
    if redirect:data=b'HTTP/1.0 302 Found\r\nLocation: '+redirect.encode()+b'\r\n\r\n'
    sock.makefile.return_value=io.BytesIO(data)
    return sock

class Addresses(unittest.TestCase):
    def setUp(self):
        def mock(name,**kwargs):
            p=patch(name,**kwargs)
            self.addCleanup(p.stop)
            return p.start()
        self.local=mock("reader.local_addresses",return_value={ipaddress.IPv4Address(HOST)})
        self.resolve=mock("socket.getaddrinfo",return_value=[(2,1,6,'',(SAMPLE,443))])
        self.connect=mock("socket.socket")
        self.tls=mock("ssl.create_default_context").return_value
        self.tls.wrap_socket.side_effect=lambda sock,server_hostname:sock
    def failcode(self,code,url,allowed=()):
        with self.assertRaises(reader.Problem) as err:reader.get(url,allowed)
        self.assertEqual(code,err.exception.code)
        return str(err.exception)
    def test_ip_and_domain(self):
        for name in (SAMPLE,'example.org'):
            s=self.connect.return_value=response(SAMPLE)
            body,meta=reader.get('https://'+name+'/')
            self.assertIn(b'Test',body)
            self.assertEqual(meta['status'],200)
            s.connect.assert_called_once_with((SAMPLE,443))
            self.assertIn(b'Host: '+name.encode()+b'\r\n',s.sendall.call_args.args[0])
            self.tls.wrap_socket.assert_called_with(s,server_hostname=name)
        self.resolve.assert_called_once_with('example.org',443,2,1)
    def test_cert(self):
        self.connect.return_value=response(SAMPLE)
        self.tls.wrap_socket.side_effect=ssl.SSLCertVerificationError()
        self.assertIn('dominio',self.failcode(526,'https://'+SAMPLE+'/'))
    def test_lan(self):
        self.failcode(403,'http://'+LAN+'/')
        self.failcode(403,'http://'+HOST+'/',[HOST])
        self.connect.assert_not_called()
        s=self.connect.return_value=response(LAN)
        self.assertIn(b'Test',reader.get('http://'+LAN+'/',[LAN])[0])
        s.connect.assert_called_once_with((LAN,80))
        self.resolve.assert_not_called()
    def test_host_public(self):
        self.local.return_value.add(ipaddress.IPv4Address(SAMPLE))
        self.failcode(403,'https://example.org/')
        self.failcode(403,'http://'+SAMPLE)
        self.connect.assert_not_called()
    def test_dns(self):
        for ip in [LAN,HOST]:
            self.resolve.return_value=[(2,1,6,'',(SAMPLE,443)),(2,1,6,'',(ip,443))]
            self.failcode(403,'https://example.org/',[LAN])
        self.connect.assert_not_called()
    def test_redirect(self):
        for ip,target in [(SAMPLE,LAN),(SAMPLE,HOST),(LAN,SAMPLE),(LAN,HOST)]:
            self.connect.reset_mock()
            self.connect.return_value=response(ip,'http://'+target+'/')
            self.failcode(403,'http://'+ip+'/',[LAN])
            self.connect.assert_called_once()
    def test_change(self):
        s=self.connect.return_value=response(HOST)
        self.failcode(403,'http://'+SAMPLE+'/')
        s.sendall.assert_not_called()
    def test_gateway(self):
        from test_reader import Endpoint
        from gateway import FixedHandler
        from types import SimpleNamespace
        for ip,status in [(HOST,403),(SAMPLE,200),(LAN,200)]:
            with self.subTest(ip=ip):
                self.connect.reset_mock()
                s=self.connect.return_value=response(ip)
                ep=Endpoint(('GET /read/http://'+ip+'/ HTTP/1.0\r\nHost: 192.0.2.1:8080\r\nConnection: close\r\n\r\n').encode())
                FixedHandler(ep,('192.0.2.2',18081),SimpleNamespace(allowed_lan=(HOST,LAN)))
                h,b=ep.output.split(b'\r\n\r\n',1)
                self.assertTrue(h.startswith(('HTTP/1.0 '+str(status)).encode()))
                self.assertIn(('Content-Length: '+str(len(b))).encode(),h)
                if status==200:
                    self.assertIn(b'<p>Test</p>',b)
                    s.connect.assert_called_once_with((ip,80))
                else:self.connect.assert_not_called()
    def test_address_changed_after_connection(self):
        self.local.side_effect=[set(),{ipaddress.IPv4Address(LAN)}]
        s=self.connect.return_value=response(LAN)
        self.failcode(403,'http://'+LAN+'/',[LAN])
        s.sendall.assert_not_called()
if __name__=="__main__":unittest.main()
