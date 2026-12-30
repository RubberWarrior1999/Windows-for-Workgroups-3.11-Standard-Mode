import unittest
import socket
from unittest.mock import patch
import dnsbridge,reader
from test_dns import ask,peer
class Direct(unittest.TestCase):
    def test_reasons(self):
        for rc,desc in ((2,'SERVFAIL'),(3,'NXDOMAIN'),(5,'REFUSED')):
            with patch('dnsbridge.lookup',return_value=(rc,[])):
                q=ask()
                self.assertIn(desc,dnsbridge.explain(q,dnsbridge.respond(q,peer)))
    def test_refused_before_connect(self):
        with patch('socket.getaddrinfo',return_value=[(2,1,6,'',('192.0.0.1',443))]),patch('socket.socket')as s,patch('reader.local_addresses',return_value=set()):
            with self.assertRaises(reader.Problem) as e:reader.pinned('example.org',443,4)
            self.assertEqual(e.exception.code,403)
            self.assertIn('antes de contactar',str(e.exception))
            s.assert_not_called()
    def test_connected(self):
        with socket.socket(2,2) as dst,socket.socket(2,2) as src:
            for s in (src,dst):
                s.bind(('127.0.0.1',0));s.settimeout(2)
            dst.connect(src.getsockname());src.connect(dst.getsockname())
            with patch('dnsbridge.lookup',return_value=(3,[])):
                src.send(ask())
                self.assertIsNone(dnsbridge.serve_one(dst,('127.0.0.1',0)))
                src.send(ask())
                q,r=dnsbridge.serve_one(dst,src.getsockname())
                self.assertEqual((q,r),(ask(),src.recv(512)))
                self.assertEqual(r[3]&15,3)
    def test_normal(self):
        with socket.socket(2,2) as dst,socket.socket(2,2) as src:
            for s in (src,dst):
                s.bind(('127.0.0.1',0));s.settimeout(2)
            src.sendto(ask(),dst.getsockname())
            with patch('dnsbridge.lookup')as check:
                self.assertEqual(dnsbridge.serve_one(dst),(ask(),None))
                check.assert_not_called()
if __name__=='__main__':unittest.main()
