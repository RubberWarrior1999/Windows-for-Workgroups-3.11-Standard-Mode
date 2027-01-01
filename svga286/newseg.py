import struct
def word(b,o):return struct.unpack_from('<H',b,o)[0]
def hdr(b,s):
 h=struct.unpack_from('<I',b,60)[0];return h+word(b,h+34)+8*(s-1),word(b,h+50)
def segment(b,s):
 t,shift=hdr(b,s)
 off=word(b,t)<<shift;n=word(b,t+2)
 assert n and n==word(b,t+6) and word(b,t+4)&0x100
 end=off+n;r=word(b,end)
 return bytearray(b[off:end]),bytearray(b[end+2:end+2+8*r])
def newseg(b,s,code,reloc):
 b=bytearray(b);t,shift=hdr(b,s)
 b+=bytes((-len(b))%(1<<shift))
 assert len(code)<65536 and not len(reloc)%8
 struct.pack_into('<HH',b,t,len(b)>>shift,len(code));struct.pack_into('<H',b,t+6,len(code))
 b+=code+struct.pack('<H',len(reloc)//8)+reloc
 assert segment(b,s)==(code,reloc)
 return bytes(b)
def jump(at,dest):
 return b'\xe9'+struct.pack('<H',(dest-at-3)&65535)
