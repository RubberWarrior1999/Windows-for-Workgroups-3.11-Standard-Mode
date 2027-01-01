"""Compare two DOOM16 R10 SAMPLE DEMO logs. No assets required."""
from pathlib import Path
import argparse,hashlib,json
def sample(path):
 data=path.read_bytes()
 rows=[line.split() for line in data.decode('ascii').splitlines() if line.strip()]
 def field(key):
  return [tuple(map(int,line[2:]))for line in rows if line[1]==key]
 def need(ok,why):
  if not ok:raise ValueError(str(path)+' '+why)
 need(len(field('WIN16'))==1 and field('WIN16')[0][0]==19,'expected one Win16 Standard session')
 need([v[0] for v in field('MAP')]==[3],'expected E1M3')
 need(len(field('DETAIL'))==1 and field('DETAIL')[0] in [(1,3),(1,2)],'expected FAST or TINY')
 need(len(field('EXIT'))==1 and field('CLOSE_WAVE') and field('CLOSE_WAVE')[-1][0]==0,'incomplete session')
 opens=[(int(x[0]),int(x[2]))for x in rows if x[1]=='OPEN_WAVE']
 need([code for _,code in opens] in ([0],[4,0]),'unexpected audio history')
 need(field('PCM') and field('DONE'),'missing playback')
 need(not field('PAUSE'),'paused')
 need([v[0]for v in field('RATE')[:5]]==[16,32,48,64,80],'missing first 80 frames')
 need([v[0]for v in field('REPLAY')[:8]]==list(range(64,513,64)) and field('REPLAY')[7][1]==6,'not the same demo')
 signature=[field(key)[:11] for key in ('POS','INPUT','PLAYER')]
 need(all(len(a)==11 for a in signature),'incomplete samples')
 signature.append(field('REPLAY')[:8])
 mode='FAST' if field('DETAIL')[0][1]==3 else 'TINY'
 mark16=next(int(l[0]) for l in rows if l[1]=='RATE' and l[2]=='16')
 need(opens[-1][0]<mark16,'audio still unavailable at frame 16')
 elapsed=field('RATE')[4][1]
 span=elapsed-field('RATE')[0][1]
 need(span>0,'bad interval')
 need(elapsed>0,'bad elapsed time')
 return dict(mode=mode,frames=80,open_codes=[x[1] for x in opens],ms16_80=span,fps16_80=round(64000/span,4),ms=elapsed,fps=round(80000/elapsed,4),vga=bool(field('VGA')),sha256=hashlib.sha256(data).hexdigest()),signature
def compare(first,second):
 a,u=sample(first);b,v=sample(second)
 if a['mode']!=b['mode'] or u!=v:raise ValueError('different demo samples')
 if not a['vga'] or b['vga']:raise ValueError('expected VGA log, then SVGA log')
 return dict(vga=a,svga=b,change_percent=round((a['ms']/b['ms']-1)*100,2),post_percent=round((a['ms16_80']/b['ms16_80']-1)*100,2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('vga',type=Path);p.add_argument('svga',type=Path)
 a=p.parse_args()
 print(json.dumps(compare(a.vga,a.svga),indent=2))
