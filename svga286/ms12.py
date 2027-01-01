from ms11 import build as prev
from rev3 import *
def frame(pop):
 order=range(12,-1,-4) if pop else range(0,16,4)
 op=x('368f06' if pop else '36ff36')
 before=b''.join(b'\x66'+op+struct.pack('<H',a)for a in order)
 after=b''.join(op+struct.pack('<H',a+off)for a in order for off in ((0,2) if pop else (2,0)))
 return before,after
def build(src):
 e=Edit(prev(src),2)
 # The 16 bytes must be saved before BP is written at SS:000E.
 # No calls, private stack or flag changes. Restore in inverse order.
 e.out(0x1054,*frame(False));e.out(0x1137,*frame(True))
 e.branch(0x10b8)
 # Solid colour lookup table. Both halves are repetitions of the same word.
 # Keep DS:SI source and DS:DI destination (ES is not DS).
 body=x('8a56f88af28bc2 3246f68ae08bd8 b92000 ad23c333c289054747 e2f5 8b45fc 33db')
 # Loop starts at LODSW, 11 bytes back. Original AX is low word of last pair.
 e.put(0x1156,x('8a56f88af28bc266c1c2108bd03246f68ae08bc866c1c0108bc1668bd8b9100066ad6623c36633c266890583c704e2f06633db'),body)
 # Clear two words per dword. Valid zero fill must fit inside ES.
 e.put(0x11d1,x('6633c0f366ab'),x('03c933c0f3ab'))
 return e.done()
