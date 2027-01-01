"""Reproduce an experimental driver from a user-supplied original."""
from pathlib import Path
import hashlib,importlib,sys,tempfile,subprocess,json
def sha(data):return hashlib.sha256(data).hexdigest()
def build(name,src,nasm='nasm'):
 if not __debug__:raise RuntimeError("Use Python without -O")
 from patch286 import sources
 import rev3
 profile={'bl22':('bl1','cltext2'),'ms17':('ms1','glyph3'),'ms16':('ms1','glyph3'),'ms15':('ms1','glyph2')}
 target,asm=profile[name]
 if sha(src)!=sources[target]:raise ValueError("SHA-256 del original incorrecto")
 here=Path(__file__).resolve().parent
 manifest=json.loads((here/'builds.json').read_bytes())[name]
 module=importlib.import_module(name)
 with tempfile.TemporaryDirectory()as folder:
  work=Path(folder);(work/'R3').mkdir();out=work/'R3'/(asm+'.bin')
  subprocess.run([nasm,'-f','bin',str(here/'R3'/(asm+'.asm')),'-o',str(out)],check=True)
  if sha(out.read_bytes())!=manifest['code']:raise ValueError('Código NASM diferente')
  renderer=importlib.import_module("ms16") if name=="ms17" else module
  before=renderer.P
  try:
   renderer.P=work
   result=module.build(src)
  finally:renderer.P=before
 if sha(result)!=manifest['output']:raise ValueError('Resultado distinto del verificado')
 return result
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser()
 p.add_argument('revision',choices=['ms17','bl22','ms16','ms15'])
 p.add_argument('original',type=Path)
 p.add_argument('output',type=Path)
 p.add_argument('--nasm',default='nasm')
 args=p.parse_args()
 result=build(args.revision,args.original.read_bytes(),args.nasm)
 with args.output.open('xb')as f:f.write(result)
 print(sha(result))
