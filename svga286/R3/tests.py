"""Local-only test harness. No guest files are kept in the kit."""
from pathlib import Path
import json,hashlib,sys,tempfile,argparse
if not __debug__:raise RuntimeError('Pruebas deshabilitadas con -O')
here=Path(__file__).resolve().parent
K=here.parent
sys.path.insert(0,str(K))
import scan,overlap,verify,copies,cachetest,texttest,ms11,ms12,bl14,build
def test(ms,bl,nasm):
 with tempfile.TemporaryDirectory()as folder:
  verify.P=Path(folder)
  def profile(k,buf):
   d=verify.P/k;d.mkdir()
   (d/'TEST.DRV').write_bytes(buf)
   value=hashlib.sha256(buf).hexdigest()
   (d/'video.json').write_text(json.dumps(dict(extra=value)))
   return value
  hashes={k:profile(k,build.build(k,src,nasm))for k,src in [('bl22',bl),('ms15',ms),('ms16',ms),('ms17',ms)]}
  for k,mod,src in [('ms11',ms11,ms),('ms12',ms12,ms),('bl14',bl14,bl)]:
   profile(k,mod.build(src))
  return dict(builds=hashes,clipped_scan=scan.check(),stack=verify.stack(),overlap=overlap.check(),copies=copies.check('bl22'),text=texttest.test(),**cachetest.tests())
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('microsoft',type=Path);p.add_argument('cirrus',type=Path);p.add_argument('--nasm',default='nasm')
 a=p.parse_args()
 values=test(a.microsoft.read_bytes(),a.cirrus.read_bytes(),a.nasm)
 print(json.dumps(values,indent=2))
 if (K/'PRUEBAS.json').exists():assert values==json.loads((K/'PRUEBAS.json').read_bytes())
