"""Independent WEB286 packet and display check. Python 3.10+, standard library."""
from pathlib import Path
import hashlib, json, re, struct, sys

def sha(data):return hashlib.sha256(data).hexdigest()
def valid(b):
    if len(b)&1:b+=b'\0'
    n=sum(x[0] for x in struct.iter_unpack('!H',b))
    while n>>16:n=(n>>16)+(n&65535)
    return n==65535
def streams(path):
    cap=path.read_bytes()
    assert cap[:4]==bytes.fromhex('d4c3b2a1')
    data={};i=24
    while i<len(cap):
        n,k=struct.unpack_from('<II',cap,i+8);i+=16
        assert n==k and 14<=n<=1518 and n+i<=len(cap)
        frame=cap[i:i+n];i+=n
        if frame[12:14]!=b'\x08\0' or frame[23]!=6:continue
        ip=frame[14:]
        assert ip[0]==69 and valid(ip[:20])
        seg=ip[20:int.from_bytes(ip[2:4],'big')]
        assert valid(ip[12:20]+struct.pack('!HH',6,len(seg))+seg)
        sp,dp,seq,ack,size,flags=struct.unpack('!HHIIBB',seg[:14])
        server=sp==8080
        assert server or dp==8080
        assert ip[12:20]==bytes.fromhex('c0000201c0000202' if server else 'c0000202c0000201')
        port=dp if server else sp
        assert 18081<=port<19081
        data.setdefault(port,[]).append((int(server),seq,ack,flags,seg[(size>>4)*4:]))
    return data
def reassemble(packets):
    assert [p[0] for p in packets[:3]]==[0,1,0]
    assert [p[3]&0x17 for p in packets[:3]]==[2,18,16]
    seq=[packets[0][1],packets[1][1]];fin=[False,False]
    data=[bytearray(),bytearray()]
    # Captures on this wire are shorter than one sequence space. Several
    # segments can be in flight before an ACK for the first one arrives.
    ends=[{seq[0]}, {seq[1]}]
    acked=seq.copy()
    for side,s,a,f,body in packets:
        assert s==seq[side] and not f&4 and not (body and fin[side])
        if f&16:
            peer=1-side
            assert acked[peer]<=a<=seq[peer] and a in ends[peer]
            acked[peer]=a
        if f&1:assert not fin[side]
        seq[side]=(s+len(body)+bool(f&2)+bool(f&1))&0xffffffff
        ends[side].add(seq[side])
        data[side].extend(body)
        if f&1:fin[side]=True
    assert all(fin) and packets[-1][3]==16 and acked==seq
    return tuple(map(bytes,data))
def check(root):
    assert __debug__
    g=(root/'TRACE.LOG').read_bytes().decode('cp1252')
    assert 'flags=00000013' in g and 'CLEANUP_OK' in g
    http=[json.loads(x) for x in (root/'http.jsonl').read_text().splitlines()]
    flows=streams(root/'wire.pcap')
    logs=re.split(r'START \d+\r\n',g)[1:]
    assert len(flows)==len(logs)>0
    results=[]
    for index,log in enumerate(logs):
        port=18081+index
        packets=flows[port]
        req,resp=reassemble(packets)
        assert req.startswith(b'GET /read/') and req.endswith(b'\r\n\r\n')
        target=req.split(b' ')[1][6:].decode('ascii')
        assert b'\r\nHost: 192.0.2.1:8080\r\n' in req and b'\r\nX-WEB286: 3\r\n' in req
        start,=[j for j,r in enumerate(http) if r['what']=='GET' and r['port']==port]
        assert http[start]['sha']==sha(req) and http[start]['request'].encode('ascii')==req
        end=next((j for j in range(start+1,len(http)) if http[j]['what']=='SYN'), len(http))
        transfer=http[start+1:end]
        assert all(r['port'] in (0,port) for r in transfer)
        events=[int(x) for x in re.findall(r'EVENT (\d+) 0\r\n',log)]
        reads=[int(x) for x in re.findall(r'READ (\d+)',log)]
        assert events[:2]==[16,2] and events.count(1)==len(reads)
        assert sum(reads)==len(resp)
        assert all(0<x<=384 for x in reads)
        ix,ok,ms=map(int,re.search('END ([0-9]+) ([01]) ([0-9]+)',log).groups())
        assert ix==index
        prefix='P%03d'%index
        record=dict(index=index,url=target,guest_ms=ms,events=events,read_sizes=reads,packets=len(packets),
                    request=sha(req),response=sha(resp),opened=True,closed=True)
        if ok:
            assert events==[16,2]+[1]*len(reads)+[32] and len(reads)>1
            head,body=resp.split(b'\r\n\r\n',1)
            assert head.startswith(b'HTTP/1.0 200 ')
            assert b'Content-Length: '+str(len(body)).encode() in head.split(b'\r\n')
            assert [r['what'] for r in transfer]==['fetch','FIN','closed']
            fetch=transfer[0]
            assert fetch['address']==target and fetch['info']['status']==200
            assert fetch['body']==sha(body)==fetch['info']['sha256']
            assert fetch['size']==len(body) and len(fetch['info']['upstream_sha256'])==64
            assert any(r.get('sha')==sha(resp) and r['port']==port and r['what']=='FIN' for r in http)
            assert body==(root/(prefix+'.RX')).read_bytes()
            links,text=body.split(b'\r\n\r\n',1)
            assert links.startswith(b'WEB3') and len(text)>0
            assert text==(root/(prefix+'.TXT')).read_bytes()
            record.update(result='visible',length=len(body),text_sha256=sha(text),body_sha256=sha(body),links=links.count(b'\r\nL '),form=b'\r\nF ' in links)
        else:
            assert not (root/(prefix+'.TXT')).exists()
            if 'Carga cancelada' in log:record.update(result='cancel')
            elif 'Tiempo de espera agotado' in log:
                assert ms>=30000
                record.update(result='timeout')
            elif 'Respuesta incompleta' in log:
                assert 0<len(resp)<180 and events[-1]==32
                record.update(result='short')
            else:raise AssertionError('Unexpected client error at '+prefix)
            if record['result']=='short':
                assert [r['what'] for r in transfer]==['fetch','FIN','closed']
                assert transfer[1]['sha']==sha(resp) and transfer[0]['size']>len(resp)
            else:
                assert [r['what'] for r in transfer]==['client-close','closed-early']
                assert not resp and events==[16,2]
        results.append(record)
    return results
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),indent=2))
