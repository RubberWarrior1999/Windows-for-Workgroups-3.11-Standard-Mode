from stage3 import second
def fourth(src):
 b=bytearray(second('bl',src))
 old=bytes.fromhex('66c1e0108bc266c1c01066c1e80a663d000400007f06')
 alt=bytes.fromhex('5251b90a00d1ead1d8e2fa0bd2595a750b3d00047706')
 i=0xee0+0x214
 assert b[i:i+len(old)]==old and len(old)==len(alt)
 b[i:i+len(old)]=alt
 return bytes(b)
