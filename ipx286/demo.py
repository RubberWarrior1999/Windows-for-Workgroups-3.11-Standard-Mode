"""Compile the separate SDK example into a fresh output directory."""
import argparse
from pathlib import Path
import os,subprocess,shutil
from build import KIT,ne
p=argparse.ArgumentParser()
p.add_argument('watcom',type=Path)
p.add_argument('out',type=Path)
args=p.parse_args()
wat=args.watcom.resolve()
out=args.out.resolve()
out.mkdir()
shutil.copyfile(KIT/'tests/IXDEMO.C',out/'IXDEMO.C')
shutil.copyfile(KIT/'src/IPX286.H',out/'IPX286.H')
env=dict(os.environ,WATCOM=str(wat),INCLUDE=';'.join(str(i) for i in (out,wat/'h',wat/'h/win')),
         PATH=str(wat/'binnt64')+os.pathsep+os.environ['PATH'])
subprocess.run([str(wat/'binnt64/wcl.exe'),'-bt=windows','-ml','-2','-we','-w4','-fe=IXDEMO.EXE',
                'IXDEMO.C','-l=windows'],cwd=out,check=True,env=env,timeout=60)
print(ne((out/'IXDEMO.EXE').read_bytes()))
