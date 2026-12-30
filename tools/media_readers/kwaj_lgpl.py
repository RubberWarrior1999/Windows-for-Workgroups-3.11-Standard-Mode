"""Static media audit. Never runs any DOS/Windows executable from the media.

KWAJ LZH algorithm implemented with reference to libmspack kwajd.c,
Copyright (C) 2003-2023 Stuart Caie; method 3 by Jeff Johnson.
This file is distributed under LGPL-2.1-only; see COPYING.LIB.
https://github.com/kyz/libmspack/blob/master/libmspack/mspack/kwajd.c
"""
from pathlib import Path
import collections, hashlib, importlib.util, json, struct

ROOT = Path(__file__).resolve().parent
DOWNLOADS = ROOT.parent
def u16(b,p): return struct.unpack_from('<H',b,p)[0]
def u32(b,p): return struct.unpack_from('<I',b,p)[0]
def sha(b): return hashlib.sha256(b).hexdigest()
def save_json(path,obj): path.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')

class Bits:
    def __init__(self,data): self.data,self.at=data,0
    def read(self,n):
        if self.at+n>len(self.data)*8: raise EOFError('Truncated bit stream')
        value=0
        for _ in range(n):
            value=(value<<1)|((self.data[self.at//8]>>(7-self.at%8))&1)
            self.at+=1
        return value

class Huffman:
    def __init__(self,lengths):
        counts=collections.Counter(lengths)
        counts[0]=0
        self.table={}
        next_code={}
        code=0
        self.maximum=max(lengths)
        for bits in range(1,self.maximum+1):
            code=(code+counts[bits-1])<<1
            next_code[bits]=code
        for symbol,bits in enumerate(lengths):
            if bits:
                code=next_code[bits]
                if code >= (1<<bits): raise ValueError('Oversubscribed Huffman tree')
                self.table[(bits,code)]=symbol
                next_code[bits]+=1
    def decode(self,reader):
        code=0
        for n in range(1,self.maximum+1):
            code=(code<<1)|reader.read(1)
            result=self.table.get((n,code))
            if result is not None: return result
        raise ValueError('Invalid Huffman code')

def lengths(reader,kind,count):
    if kind==0: return [count.bit_length()-1]*count
    if kind not in (1,2,3): raise ValueError(('Unsupported Huffman type',kind))
    if kind==3: return [reader.read(4) for _ in range(count)]
    current=reader.read(4)
    result=[current]
    for _ in range(count-1):
        if kind==1:
            if reader.read(1):
                current=current+1 if reader.read(1)==0 else reader.read(4)
        else:
            select=reader.read(2)
            current=reader.read(4) if select==3 else current+select-1
        if not 0<=current<=15: raise ValueError('Invalid Huffman length')
        result.append(current)
    return result

def kwaj(data):
    assert data[:8]==b'KWAJ\x88\xf0\x27\xd1'
    method,offset,flags=u16(data,8),u16(data,10),u16(data,12)
    at=14
    wanted=None
    if flags&1: wanted=u32(data,at);at+=4
    if flags&2: at+=2
    if flags&4: at+=2+u16(data,at)
    parts=[]
    for flag in (8,16):
        if flags&flag:
            end=data.index(0,at)
            parts.append(data[at:end].decode('ascii'));at=end+1
    name='.'.join(parts)
    assert wanted is not None and wanted<16*1024*1024
    assert at<=offset<=len(data)
    if method==0: out=data[offset:]
    elif method==1: out=bytes(x^255 for x in data[offset:])
    elif method==3:
        reader=Bits(data[offset:])
        kinds=[reader.read(4) for _ in range(6)]
        trees=[Huffman(lengths(reader,k,n)) for k,n in zip(kinds,(16,16,32,64,256))]
        ring=bytearray(b' '*4096);pos=0;out=bytearray();literal_run=False
        while len(out)<wanted:
            length=trees[1 if literal_run else 0].decode(reader)
            if length:
                length+=2
                distance=(trees[3].decode(reader)<<6)|reader.read(6)
                literal_run=False
                for _ in range(length):
                    value=ring[(pos-distance)&4095]
                    out.append(value);ring[pos]=value;pos=(pos+1)&4095
            else:
                length=trees[2].decode(reader)+1
                literal_run=length!=32
                for _ in range(length):
                    value=trees[4].decode(reader)
                    out.append(value);ring[pos]=value;pos=(pos+1)&4095
        out=bytes(out)
    else: raise ValueError(('Unsupported KWAJ method',method))
    assert len(out)==wanted,(name,len(out),wanted)
    return name,out,f'KWAJ-{method}'


# Decoder-only extraction for portable media preparation; original license retained.
