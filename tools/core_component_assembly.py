"""Reproduce a private component tree from exact user-supplied original media.

This is an offline component assembler, not a bootable system installer. No
Microsoft payload, DOS system disk, mailbox, policy or credential is embedded.
"""
from pathlib import Path, PurePosixPath
import argparse, datetime, hashlib, importlib.util, json, sys
sys.dont_write_bytecode=True

HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()

def relative_name(name):
    p=PurePosixPath(name)
    if not name or p.as_posix()!=name or p.is_absolute() or any(x in ('','.','..')for x in p.parts) or '\\'in name or ':'in name:
        raise ValueError('Unsafe component path')
    return p

def load_tool(name,digest):
    p=HERE/name
    if sha(p.read_bytes())!=digest:
        raise ValueError('Pinned patch tool changed: '+name)
    spec=importlib.util.spec_from_file_location('component_'+p.stem,p)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def resolve_source(root,name,size,digest):
    part=relative_name(name)
    # Locate exact case-insensitive DOS names while rejecting ambiguous copies.
    path=root
    for component in part.parts:
        matches=[p for p in path.iterdir() if p.name.casefold()==component.casefold()]
        if len(matches)!=1:
            raise ValueError('Missing/ambiguous original media file: '+name)
        path=matches[0]
    if not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError('Original input resolves outside selected media')
    data=path.read_bytes()
    if len(data)!=size or sha(data)!=digest:
        raise ValueError('Wrong original edition/content: '+name)
    return data

def prepare(recipe,roots):
    if recipe['format']!='std286-private-components-v1':
        raise ValueError('Unsupported recipe')
    files={}
    names=set()
    for row in recipe['original_files']:
        name=relative_name(row['path']).as_posix()
        if name.casefold()in names:
            raise ValueError('Duplicate destination')
        names.add(name.casefold())
        choices=[]
        for src in row['original_sources']:
            root=roots.get(src['media'])
            if root is None:
                continue
            try:
                data=resolve_source(root,src['name'],row['bytes'],row['sha256'])
            except (OSError,ValueError):
                continue
            choices.append(data)
        if not choices or any(data!=choices[0]for data in choices):
            raise ValueError('No exact supplied original for '+name)
        files[name]=choices[0]
    loader=load_tool('loader_patch_tool.py',recipe['tools']['loader_patch_tool.py'])
    clipbook=load_tool('clipbook_topics_patch.py',recipe['tools']['clipbook_topics_patch.py'])
    for name in loader.MEDIA:
        size,digest=loader.MEDIA[name]
        resolve_source(roots['en'],name,size,digest)
    # The qualified loader tool requires these three exact uppercase names.
    parts=[resolve_source(roots['en'],name,*loader.MEDIA[name])for name in loader.MEDIA]
    files['WINDOWS/WIN.COM']=loader.patch(b''.join(parts))
    raw=resolve_source(roots['en'],'CLIPBRD.EXE',79360,recipe['original_ClipBook_sha256'])
    candidate,proof=clipbook.patch(raw)
    for name in ('WINDOWS/CLIPBRD.EXE','WINDOWS/SYSTEM/CLIPBRD.EXE'):
        files[name]=candidate
    system=load_tool('system_probe_patch.py',recipe['tools']['system_probe_patch.py'])
    files['WINDOWS/SYSTEM/SYSTEM.DRV'],system_proof=system.candidate(files['WINDOWS/SYSTEM/SYSTEM.DRV'])
    proof=dict(ClipBook=proof,SYSTEM_probe=system_proof)
    expected=recipe['assembled_files']
    if set(files)!={row['path']for row in expected}:
        raise ValueError('Assembly file set mismatch')
    for row in expected:
        data=files[row['path']]
        if len(data)!=row['bytes'] or sha(data)!=row['sha256']:
            raise ValueError('Assembly mismatch: '+row['path'])
    return files,proof

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation',choices=['audit','assemble','verify'])
    p.add_argument('--recipe',type=Path,default=HERE/'COMPONENT-RECIPE.json')
    p.add_argument('--wfw311',type=Path,required=True)
    p.add_argument('--windows311',type=Path,required=True)
    p.add_argument('--wg1049',type=Path,required=True)
    p.add_argument('--msclient',type=Path,required=True)
    p.add_argument('--freedos-share',type=Path,required=True)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    recipe=json.loads(a.recipe.read_bytes())
    roots={k:v.resolve(strict=True)for k,v in {'en':a.wfw311,'win311-en':a.windows311,'wg1049':a.wg1049,'msclient':a.msclient,'freedos-share':a.freedos_share}.items()}
    if not all(v.is_dir()for v in roots.values()):
        p.error('Every media argument must be an expanded original directory')
    target=a.output.resolve()if a.output else None
    if a.operation!='audit'and target is None:
        p.error('assemble/verify require --output')
    if a.operation=='audit'and target is not None:
        p.error('audit writes no output')
    if target and any(target.is_relative_to(root)or root.is_relative_to(target)for root in roots.values()):
        p.error('Output must be separate from all original media trees')
    if a.operation=='assemble'and target.exists():
        raise FileExistsError('Never overwrite an installation or previous output')
    files,proof=prepare(recipe,roots)
    manifest=''.join(sha(data)+'  '+name+'\n'for name,data in sorted(files.items()))
    if a.operation=='assemble':
        target.mkdir(parents=False,exist_ok=False)
        for name,data in sorted(files.items()):
            out=target.joinpath(*relative_name(name).parts)
            out.parent.mkdir(parents=True,exist_ok=True)
            with out.open('xb')as f:f.write(data)
        (target/'ASSEMBLED-SHA256SUMS.txt').write_text(manifest,encoding='utf8')
        (target/'ASSEMBLY-RECEIPT.json').write_text(json.dumps(dict(PASS=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope=__doc__,recipe_sha256=sha(a.recipe.read_bytes()),files=len(files),component_patch_proofs=proof,bootable_installer=False,RC_approved=False),indent=2),encoding='utf8')
    if a.operation in ('assemble','verify'):
        for name,data in files.items():
            out=target.joinpath(*relative_name(name).parts)
            if not out.resolve().is_relative_to(target)or out.read_bytes()!=data:
                raise ValueError('Written component differs: '+name)
        actual={x.relative_to(target).as_posix()for x in target.rglob('*')if x.is_file()}
        if actual!=set(files)|{'ASSEMBLED-SHA256SUMS.txt','ASSEMBLY-RECEIPT.json'}:
            raise ValueError('Unexpected files in component output')
        if (target/'ASSEMBLED-SHA256SUMS.txt').read_text(encoding='utf8')!=manifest:
            raise ValueError('Output manifest changed')
        receipt=json.loads((target/'ASSEMBLY-RECEIPT.json').read_bytes())
        if receipt.get('PASS')is not True or receipt.get('recipe_sha256')!=sha(a.recipe.read_bytes())or receipt.get('files')!=len(files)or receipt.get('component_patch_proofs')!=proof or receipt.get('bootable_installer')is not False or receipt.get('RC_approved')is not False:
            raise ValueError('Output receipt changed or mismatched')
    print(json.dumps(dict(PASS=True,operation=a.operation,files=len(files),payload_bytes=sum(map(len,files.values())),recipe_sha256=sha(a.recipe.read_bytes()),bootable_installer=False,RC_approved=False)))

if __name__=='__main__':
    main()
