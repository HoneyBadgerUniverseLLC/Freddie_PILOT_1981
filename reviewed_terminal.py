"""Reviewed edition of the recovered 1981 machine code."""
from terminal import Terminal as OriginalTerminal
from reviewed_patches import repairs
from pathlib import Path
import argparse
class Terminal(OriginalTerminal):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        repairs(self)
        # Guard against corrupted/missing end marker and invalid subroutine depth.
        original=self.cpu.step
        def guarded_step():
            c=self.cpu
            ptr=self.mem[0xe4]+256*self.mem[0xe5]
            if c.pc==0x055d and (not 0xa00<=ptr<=0xfff or self.mem[ptr]==0xff):
                c.pc=0x1c4f
                return
            if c.pc==0x0813 and self.mem[0xd0]>=0x8e:
                raise RuntimeError('PILOT return stack overflow')
            if c.pc==0x0822 and self.mem[0xd0]<=0x60:
                raise RuntimeError('PILOT return without USE')
            if c.pc==0x037e and self.mem[0xe2]+256*self.mem[0xe3]>=0xfff:
                raise RuntimeError('Editor text buffer full')
            return original()
        self.cpu.step=guarded_step
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--program',type=Path);p.add_argument('--run',action='store_true');a=p.parse_args()
    t=Terminal(a.program.read_text() if a.program else '',0x500 if a.run else 0x200,interactive=True)
    try:print('\n['+t.run()+']')
    except (RuntimeError,EOFError,ValueError) as e: p.exit(1,str(e)+'\n')
