"""IPv4 DNS helper. Dedicated isolated link, a single client and A/IN only."""
import socket,struct,ipaddress,re,argparse
from reader import local_addresses,Problem

def lookup(name):
    if name.endswith(('.lan','.local','.localhost','.internal','.localdomain','.home.arpa','.invalid','.test','.example','.onion')):
        return 5,[]
    try:
        answers=[]
        local=local_addresses()
        for row in socket.getaddrinfo(name+'.',None,socket.AF_INET,socket.SOCK_STREAM):
            addr=ipaddress.IPv4Address(row[4][0])
            if not addr.is_global or addr.is_multicast or addr.is_reserved or addr in local:
                return 5,[]
            if addr.packed not in answers:answers.append(addr.packed)
        return 0,answers[:4]
    except socket.gaierror as exc:
        return (3 if exc.errno in (socket.EAI_NONAME,11001) else 2),[]
    except (OSError,ValueError,Problem):
        return 2,[]

def respond(data,peer):
    if peer[0]!='192.0.2.2' or not 17<=len(data)<=512:return
    tx,flags,qn,an,ns,ar=struct.unpack('!6H',data[:12])
    if flags&~0x0100 or (qn,an,ns,ar)!=(1,0,0,0):return
    i=12
    labels=[]
    while i<len(data) and data[i]:
        end=i+1+data[i]
        if data[i]>63 or end>=len(data):return
        label=data[i+1:end]
        if not re.fullmatch(b'[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?',label):return
        labels.append(label)
        i=end
    if i+5!=len(data) or i-12>=255 or data[i:]!=b'\0\0\1\0\1':return
    if len(labels)<2 or labels[-1].isdigit():
        code,answers=5,[]
    else:
        code,answers=lookup(b'.'.join(labels).decode('ascii').lower())
    header=struct.pack('!6H',tx,0x8080|flags|code,1,len(answers),0,0)
    rr=struct.pack('!HHHIH',0xc00c,1,1,30,4)
    return header+data[12:]+b''.join(rr+ip for ip in answers)

def explain(query,reply):
    if not reply:return 'Consulta descartada'
    labels=[];i=12
    while query[i]:
        end=i+1+query[i]
        labels.append(query[i+1:end].decode('ascii'))
        i=end
    code=reply[3]&15
    cause={0:'OK',2:'SERVFAIL (fallo del resolvedor)',3:'NXDOMAIN (nombre inexistente)',
           5:'REFUSED (nombre restringido, destino no publico o del anfitrion)'}
    return '.'.join(labels)+' | '+cause.get(code,'Error '+str(code))+' | IPv4 '+str(reply[7])

def serve_one(s,link=None,diagnose=False):
    data,peer=s.recvfrom(65535)
    # For an isolated virtual Ethernet interface, use the link's fixed,
    # locally connected UDP peer. Never take the client identity from DNS.
    if link is not None:
        if peer!=link or peer[0]!='127.0.0.1' or s.getpeername()!=peer:
            return
        client=('192.0.2.2',53)
    else:
        client=peer
    reply=respond(data,client)
    if reply:
        if link is not None:s.send(reply)
        else:s.sendto(reply,peer)
        if diagnose:print(explain(data,reply),flush=True)
    return data,reply

def serve(diagnose=False):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('192.0.2.1',53))
        print('WEB286 DNS | 192.0.2.1 UDP 53 | Ctrl+C para salir',flush=True)
        while True:
            serve_one(s,diagnose=diagnose)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--diagnostico',action='store_true',help='Mostrar nombres y motivos en la consola local')
    try:serve(parser.parse_args().diagnostico)
    except KeyboardInterrupt:pass
