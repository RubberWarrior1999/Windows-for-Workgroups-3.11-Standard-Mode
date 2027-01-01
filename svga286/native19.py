from native18 import build as prev
from rev3 import *
def build(src):
 e=Edit(prev(src),2)
 for a in [0x13f6,0x15e9]:
  # 16 KiB granularity for GD5428 in v1.5, 4 or 2 pages per window.
  body=x('b403 f7c70200 7402 b401 38e0 7302 88c4 28e0 c0e406 02fc')
  n=len(e.c)
  assert e.c[a:a+22]==x('f7c70200750881c300c02c03eb1681c300402c01eb0e')
  e.put(a,e.c[a:a+22],jump(a,n))
  e.c+=body+jump(n+len(body),a+36)
 # Signed area returned by IMUL in DX:AX. Keep high in CX during lookup.
 e.put(0x21f8,x('66c1e2108bd0'),x('8bca 8bd0'))
 # Compare high words signed, then low words unsigned.
 n=len(e.c)
 e.put(0x220e,x('668b04663bc27d3a'),jump(0x220e,n))
 e.c+=x('394c02 7f06 7c07 3914 7203')+jump(n+11,0x2250)+jump(n+14,0x2216)
 e.put(0x2216,x('6652'),x('5152'))
 e.put(0x221f,x('665a6652'),x('5a595152'))
 e.put(0x2228,x('66c1e2108bd06683fa007e21'),x('0bd2 7829 7506 0bc0 7423'))
 # Address callback only after its offset and selector have been written.
 e.out(0x2239,x('668916b817c43eb8172666c745086122000026668c4d0a'),
     x('8ec2 8bf8 26c745086122 268c4d0a 9c fa a3b817 8916ba17 9d'))
 return e.done()
