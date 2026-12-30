"""Exercise the real R5 switch bytes and the 386 CPU test separately.
This is neither a 386 boot nor a model of Windows memory availability.
"""
import sys
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16
from unicorn.x86_const import (UC_X86_REG_AX as AX, UC_X86_REG_SI as SI,
    UC_X86_REG_SP as SP, UC_X86_REG_IP as IP, UC_X86_REG_EFLAGS as FLAGS)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from floppies import read, standard_alias, sha

def test(win):
    assert sha(win)=="0018d2350ed705ffd35fec11e5eed169caef0995d0f2335cdc46ec60c14fd2d4"
    def fresh():
        cpu=Uc(UC_ARCH_X86, UC_MODE_16)
        cpu.mem_map(0,65536)
        cpu.mem_write(256,win)
        cpu.reg_write(SP,0xf000)
        return cpu
    base=fresh()
    assert bytes(base.mem_read(0x1839,2))==bytes(2)
    base.emu_start(256+0x310c,256+0x312f,count=40)
    assert base.reg_read(AX)==0x386
    print("386-class real mode CPU check: 0386h")
    base.emu_start(256+0x273e,256+0x275a,count=8)
    assert base.reg_read(IP)==256+0x275a
    print("No switches: automatic checks at 275Ah")
    # For sufficient memory the real loader next tests enhanced eligibility.
    # Do not replace any hardware or RAM checks in the loader.
    assert win[0x275a:0x2764]==bytes.fromhex("e8d0047205e8db037342")
    for opt in ('s','2','3'):
        u=fresh()
        u.mem_write(0x81,('/'+opt).encode())
        u.reg_write(SI,0x83)
        u.reg_write(AX,ord(opt))
        u.emu_start(0x278b,0x2722,count=25)
        assert u.reg_read(IP)==0x2722
        assert bytes(u.mem_read(0x81,2))==b'  '
        assert bytes(u.mem_read(0x1839,2))==(b'\x00\xff' if opt=='3' else b'\xff\x00')
        dest=0x2b3d if opt=='3' else 0x2b1e
        u.emu_start(0x283e,dest+256,count=12)
        assert u.reg_read(IP)==dest+256
        print('/'+opt,hex(dest))
if __name__=='__main__':
    test(standard_alias(read(Path(sys.argv[1]).read_bytes())['WINDOWS/WIN.COM']))
