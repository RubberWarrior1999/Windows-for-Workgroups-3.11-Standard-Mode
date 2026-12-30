import math,struct
from fat16 import read,short

def replace_path(image,path,data):
    before=read(image);assert path in before
    out=bytearray(image);v=struct.unpack_from('<I',image,454)[0]*512
    sec,spc,res,nf,rn,total,media,fn=struct.unpack_from('<HBHBHHBH',image,v+11)
    assert sec==512 and nf==2
    fs=v+res*sec;fat=bytearray(image[fs:fs+fn*sec]);assert fat==image[fs+fn*sec:fs+2*fn*sec]
    rs=v+(res+nf*fn)*sec;ds=rs+math.ceil(rn*32/sec)*sec
    def chain(c):
        result=[]
        while c<0xfff8:
            assert c>=2 and c not in result;result.append(c);c=struct.unpack_from('<H',fat,c*2)[0]
        return result
    entries=[rs+i*32 for i in range(rn)]
    parts=path.split('/')
    for i,name in enumerate(parts):
        matches=[at for at in entries if image[at:at+11]==short(name)];assert len(matches)==1
        entry=matches[0];first=struct.unpack_from('<H',image,entry+26)[0]
        if first==0:
            assert i==len(parts)-1 and not(image[entry+11]&0x10)
            assert struct.unpack_from('<I',image,entry+28)[0]==0
            clusters=[]
        else:clusters=chain(first)
        if i+1<len(parts):
            assert image[entry+11]&0x10
            entries=[ds+(c-2)*spc*sec+n for c in clusters for n in range(0,spc*sec,32)]
    need=math.ceil(len(data)/(spc*sec));more=need-len(clusters)
    if more>0:
        count=(v+total*sec-ds)//(spc*sec)
        extra=[c for c in range(2,count+2) if struct.unpack_from('<H',fat,c*2)[0]==0][:more]
        assert len(extra)==more
        if clusters:struct.pack_into('<H',fat,clusters[-1]*2,extra[0])
        else:struct.pack_into('<H',out,entry+26,extra[0])
        for i,c in enumerate(extra):struct.pack_into('<H',fat,c*2,extra[i+1] if i+1<len(extra) else 0xffff)
        clusters+=extra
    for i,c in enumerate(clusters):
        at=ds+(c-2)*spc*sec;out[at:at+spc*sec]=data[i*spc*sec:(i+1)*spc*sec].ljust(spc*sec,b'\0')
    for i in range(nf):out[fs+i*fn*sec:fs+(i+1)*fn*sec]=fat
    struct.pack_into('<I',out,entry+28,len(data))
    expected=dict(before);expected[path]=data
    assert read(out)==expected and out[:v+512]==image[:v+512]
    return bytes(out)
