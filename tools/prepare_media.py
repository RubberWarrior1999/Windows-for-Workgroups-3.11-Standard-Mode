"""Read exact original floppy/SFX data without running DOS/Windows executables."""
import argparse,datetime,hashlib,importlib.util,json,sys,zipfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()

def safe_name(name):
    if not name or name in ('.','..') or any(x in name for x in '/\\:\x00') or Path(name).name!=name:
        raise ValueError('Only flat safe original-media names accepted')
    return name.upper()

def reader(filename,manifest):
    path=HERE/'media_readers'/filename
    if sha(path.read_bytes())!=manifest['reader_provenance'][filename]:
        raise ValueError('Pinned media reader changed: '+filename)
    spec=importlib.util.spec_from_file_location('portable_'+path.stem,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def exact(path,row):
    data=path.read_bytes()
    if len(data)!=row['bytes'] or sha(data)!=row['sha256']:
        raise ValueError('Wrong original edition/content: '+str(path))
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--wfw-disks',type=Path,required=True)
    p.add_argument('--windows-disks',type=Path,required=True)
    for key in ['wg1049','msclient1','msclient2']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if not __debug__:raise ValueError('Do not disable reader assertions with Python -O')
    out=a.output.resolve()
    if out.exists():raise ValueError('Output must be a new directory')
    manifest=json.loads((HERE/'ORIGINAL-MEDIA.json').read_bytes())
    if manifest['format']!='std286-original-media-v1':raise ValueError('Unsupported media recipe')
    floppy=reader('fat12_szdd.py',manifest);kwaj=reader('kwaj_lgpl.py',manifest)
    if sha((HERE/'media_readers/COPYING.LIB').read_bytes())!=manifest['reader_provenance']['COPYING.LIB']:
        raise ValueError('Decoder license missing/changed')
    payloads={};sources=[];records=[]
    def put(directory,name,data,source):
        name=safe_name(name);key=directory+'/'+name
        if key in payloads and payloads[key]!=data:raise ValueError('Divergent duplicate: '+key)
        payloads[key]=data
        records.append(dict(path=key,bytes=len(data),sha256=sha(data),source=source))
    def expand(directory,name,data,source):
        result=name
        if data.startswith(b'KWAJ\x88\xf0\x27\xd1'):
            result,data,_=kwaj.kwaj(data)
        elif data.startswith(b'SZDD\x88\xf0\x27\x33'):
            missing=chr(data[9]) if data[9] else {'.DO_':'S','.EX_':'E','.CO_':'M','.DL_':'L'}.get(Path(name).suffix.upper())
            if not missing or not name.endswith('_'):raise ValueError('Unknown SZDD original filename: '+name)
            result=name[:-1]+missing;data=floppy.szdd(data)
        elif name.endswith('_'):raise ValueError('Unsupported compression: '+name)
        put(directory,result,data,source)
    for kind,root in [('en',a.wfw_disks),('win311-en',a.windows_disks)]:
        root=root.resolve()
        if out==root or root.is_relative_to(out) or out.is_relative_to(root):raise ValueError('Output overlaps original media')
        for row in manifest['floppies'][kind]:
            choices=[x for x in root.iterdir() if x.name.casefold()==row['name'].casefold()]
            if len(choices)!=1:raise ValueError('Missing/ambiguous original floppy: '+row['name'])
            path=choices[0]
            if not path.resolve().is_relative_to(root):raise ValueError('Original floppy resolves outside selected directory')
            raw=exact(path,row);image,label,files=floppy.read_floppy(path)
            if image!=raw:raise ValueError('Original media changed while reading')
            source=kind+'/'+row['name'];sources.append(dict(source=source,bytes=len(raw),sha256=sha(raw)))
            for name,data in files:expand(kind,name,data,source)
    for key in ['wg1049','msclient1','msclient2']:
        path=getattr(a,key).resolve();data=exact(path,manifest['containers'][key])
        sources.append(dict(source=key,bytes=len(data),sha256=sha(data)))
        with zipfile.ZipFile(path) as archive:
            if sum(x.file_size for x in archive.infolist())>16*1024**2:raise ValueError('Unexpected SFX expansion size')
            names=set()
            for item in archive.infolist():
                name=safe_name(item.filename)
                if item.is_dir() or name in names:raise ValueError('Unexpected/duplicate SFX member')
                names.add(name);raw=archive.read(item)
                if key=='wg1049':put('wg1049',name,raw,key)
                else:
                    disk=key[-1];put('msclient-disk'+disk,name,raw,key)
                    expand('msclient-expanded'+disk,name,raw,key)
    if sum(len(x) for x in payloads.values())>128*1024**2:raise ValueError('Unexpected total expanded media size')
    out.mkdir(parents=True,exist_ok=False)
    for name,data in sorted(payloads.items()):
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(data)
    receipt=dict(PASS=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Original compressed-media extraction only. No SFX/guest executable run, no policy/accounts/user data generated; installation and native qualification remain separate.',source_manifest_sha256=sha((HERE/'ORIGINAL-MEDIA.json').read_bytes()),sources=sources,expanded_files=records,unique_files=len(payloads),expanded_bytes=sum(len(x) for x in payloads.values()),payload_distributable=False)
    (out/'MEDIA-PREPARED.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(dict(PASS=True,unique_files=len(payloads),expanded_bytes=receipt['expanded_bytes'])))

if __name__=='__main__':main()
