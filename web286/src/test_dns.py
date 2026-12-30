"""UDP resolver tests. Replays the layout sent by MS-DOS DNR 2.1."""
import ipaddress,socket,unittest
from unittest.mock import patch
import dnsbridge as dns
peer=('192.0.2.2',53)
query=bytes.fromhex("01000100000100000000000003756e6f04746573740000010001")
def ask():
    return query[:12]+b'\007example\003org'+query[-5:]
class Bridge(unittest.TestCase):
    def setUp(self):
        a=patch('dnsbridge.local_addresses',return_value={ipaddress.IPv4Address('192.168.0.10')})
        b=patch('socket.getaddrinfo')
        self.host=a.start()
        self.res=b.start()
        self.addCleanup(a.stop);self.addCleanup(b.stop)
    def records(self,*values):
        self.res.return_value=[(2,1,6,'',(s,0)) for s in values]
    def test_dnr(self):
        with patch('dnsbridge.lookup',return_value=(0,[b'\xc0\0\2\1'])) as lookup:
            packet=dns.respond(query,peer)
            lookup.assert_called_once_with('uno.test')
            self.assertEqual(packet,query[:2]+bytes.fromhex("81800001000100000000")+query[12:]+bytes.fromhex("c00c000100010000001e0004c0000201"))
        self.assertEqual(dns.respond(query,peer)[3]&15,5)
    def test_public(self):
        self.records('93.184.216.34','93.184.216.34')
        data=dns.respond(ask(),peer)
        self.res.assert_called_once_with("example.org.",None,socket.AF_INET,socket.SOCK_STREAM)
        self.assertEqual(data[6:8],b'\0\1')
        self.assertEqual(data[-4:],socket.inet_aton('93.184.216.34'))
    def test_errors(self):
        for error,status in [(socket.EAI_NONAME,3),(socket.EAI_AGAIN,2)]:
            self.res.side_effect=socket.gaierror(error,'DNS')
            data=dns.respond(ask(),peer)
            self.assertEqual((data[3]&15,data[6:8]),(status,b'\0\0'))
    def test_denials(self):
        for ip in ['192.168.0.1','127.0.0.1','169.254.1.1','224.0.0.1','10.1.2.3']:
            self.records('93.184.216.34',ip)
            self.assertEqual(dns.respond(ask(),peer)[3]&15,5)
        self.host.return_value.add(ipaddress.IPv4Address('93.184.216.34'))
        self.records('93.184.216.34')
        self.assertEqual(dns.respond(ask(),peer)[3]&15,5)
    def test_shape(self):
        self.assertIsNone(dns.respond(ask(),('192.0.2.3',53)))
        for i in range(len(query)):
            self.assertIsNone(dns.respond(query[:i],peer))
        for msg in [query+b'\0',query[:12]+b'\xc0\x0c'+query[-4:],query[:-3]+b'\x1c\0\1',query*25]:
            self.assertIsNone(dns.respond(msg,peer))
        self.res.assert_not_called()
if __name__=='__main__':unittest.main()
