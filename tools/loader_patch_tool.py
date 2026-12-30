"""Reproduce the tested EN loader from the user's exact original expanded media.

This tool contains no complete Microsoft binary. It is a loader component only,
not an installer or certification of an entire Windows for Workgroups port.
"""
from pathlib import Path
import argparse,hashlib,json,struct

MEDIA={
 'WIN.CNF':(13840,'6fab1f4f1cf7f050e82ed64fd71a9b26479d42e8892bdfc99193e0ef99395767'),
 'VGALOGO.LGO':(1280,'051b595494db5d2f531386a8a224f52d5e371589ce5d8b7298a5e0c5c4820d64'),
 'VGALOGO.RLE':(35784,'d2f44082006a452fc861075715926efd8ca8897d62ee5bb135bca4808c6ca112')}
ORIGINAL='e9c62b19634fd6bba9ad37245274ee5c87fb14730dc18f414a687eb476addb72'
CANDIDATE='24116bf9e6e79e1dbee0473ffef8c6960ebd84244ab89da7963a436fd199d7a3'
sha=lambda b:hashlib.sha256(b).hexdigest()

def originals(directory):
 parts=[]
 for name,(size,digest) in MEDIA.items():
  raw=(Path(directory)/name).read_bytes()
  if len(raw)!=size or sha(raw)!=digest:raise ValueError('Wrong original media component: '+name)
  parts.append(raw)
 data=b''.join(parts)
 if sha(data)!=ORIGINAL:raise ValueError('Original concatenation mismatch')
 return data

def patch(data):
 if sha(data)!=ORIGINAL or len(data)!=50904:raise ValueError('Wrong original loader')
 b=bytearray(data)
 # Original standard DOSX command prefix: restore the 286 kernel filename.
 if b[0x11cf]!=ord('3') or b[0x173a]!=0xff:raise ValueError('Unexpected loader precondition')
 b[0x11cf]=ord('2');b[0x173a]=0
 # Reuse the obsolete standard-mode refusal string for the existing /S stub.
 message=b'\r\nReal mode unavailable; use WIN /S.\r\n$';start,end=0x19c7,0x1a11
 stub_at=start+len(message)
 stub=bytes.fromhex('c6063a1800 c6063918ff c744fe2020')
 stub+=b'\xe9'+struct.pack('<h',0x2622-(stub_at+len(stub)+3))
 b[start:end]=(message+stub).ljust(end-start,b' ')
 b[0x268f:0x2695]=b'\xe9'+struct.pack('<h',stub_at-(0x268f+3))+b'\x90'*3
 result=bytes(b)
 if result[0x2b1e:0x2b5c]!=data[0x2b1e:0x2b5c] or result[13840:]!=data[13840:]:raise ValueError('Protected validator/logo changed')
 if sha(result)!=CANDIDATE:raise ValueError('Candidate does not match native-tested version')
 return result

def write_new(path,data):
 # Never replace an installation or an earlier recovery output.
 with Path(path).open('xb') as f:f.write(data)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=('build','verify','restore'));p.add_argument('--media',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--output',type=Path)
 a=p.parse_args();original=originals(a.media);expected=patch(original)
 if a.operation=='build':
  if a.output is not None:p.error('build uses --candidate as its new output')
  write_new(a.candidate,expected)
 else:
  if a.candidate.read_bytes()!=expected:raise ValueError('Candidate changed or wrong version; no action')
  if a.operation=='restore':
   if a.output is None:p.error('restore requires a new --output path')
   write_new(a.output,original)
  elif a.output is not None:p.error('verify does not write an output')
 print(json.dumps(dict(PASS=True,operation=a.operation,original_sha256=ORIGINAL,candidate_sha256=CANDIDATE,bytes=len(expected),scope='Loader component only; complete Standard Mode requires independently qualified system components. No reference installation overwritten.')))
if __name__=='__main__':main()
