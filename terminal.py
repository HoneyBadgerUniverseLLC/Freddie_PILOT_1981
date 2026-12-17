from pathlib import Path
from py65.devices.mpu6502 import MPU
from collections import deque
import argparse, sys
ROOT=Path(__file__).resolve().parent
def load():
    mem=[0]*65536
    observed={}
    for line in (ROOT/'transcription/pages.txt').read_text().splitlines():
        page,addr,data=line.split(maxsplit=2)
        a=int(addr,16)
        raw=bytes.fromhex(data)
        if page=='1610':
            off=0x418-a
            assert raw[off:off+2]==bytes.fromhex('A5 E5')
            raw=raw[:off]+raw[off+2:]
        if page=='1622':
            # Notebook skips address $0787. Last instruction begins $0788.
            raw=raw[:-3]+bytes([0])+raw[-3:]
        for i,v in enumerate(raw):
            if page=='1622' and a+i==0x787: continue
            if a+i in observed: raise ValueError(f'overlap {a+i:04X}')
            observed[a+i]=v
            mem[a+i]=v
    return mem, observed

class Terminal:
    def __init__(self, program='', entry=0x200, keys=None, interactive=False):
        self.mem,self.observed=load()
        self.cpu=MPU(memory=self.mem,pc=entry)
        self.cpu.sp=0xff
        self.keys=deque(keys or '')
        self.interactive=interactive
        self.out=[]
        self.mem[0x100:0x100+len(b'FREDDIE PILOT [restored]\x00')]=b'FREDDIE PILOT [restored]\x00'
        self.mem[0x1c7:0x1c7+len(b'END OF TEXT\x00')]=b'END OF TEXT\x00'
        self.mem[0xe0:0xe6]=[0,10,0,10,0,10]
        # Restoration patch: after insertion return to prompt rather than
        # scanning backward from the end marker. Original bytes retained in pages.txt.
        self.mem[0x39d:0x39f]=[0x0a,0x02]
        data=program.replace('\r\n','\n').replace('\r','\n').replace('\n','\r').encode('ascii')
        if data and not data.endswith(b'\r'): data+=b'\r'
        if len(data)>=0x600: raise ValueError('program too long')
        self.mem[0xa00:0xa00+len(data)+1]=data+b'\xff'
        end=0xa00+len(data)
        self.mem[0xe2:0xe4]=[end&255,end>>8]
        self.steps=0
    def emit(self,s):
        self.out.append(s)
        if self.interactive: print(s,end='',flush=True)
    def char(self):
        if not self.keys:
            if not self.interactive: raise EOFError('terminal input exhausted')
            line=input()
            caller=self.mem[0x100+((self.cpu.sp+1)&255)] | (self.mem[0x100+((self.cpu.sp+2)&255)]<<8)
            self.keys.extend((line or '\r') if caller==0x214 and not line.startswith('I') else line+'\r')
        return ord(self.keys.popleft())&127
    def rts(self):
        self.cpu.pc=(self.cpu.stPopWord()+1)&65535
    def run(self,limit=500000):
        c=self.cpu
        for i in range(limit):
            self.steps=i
            pc=c.pc
            if pc==0x1c4f: return 'monitor'
            if pc in (0x1ea0,0x1e2f,0x1e5a,0x1f9d,0x1e3b,0x1e88):
                if pc==0x1ea0: self.emit(chr(c.a))
                elif pc==0x1e2f: self.emit('\r\n')
                elif pc==0x1e5a:
                    try: c.a=self.char()
                    except EOFError: return 'input'
                elif pc==0x1f9d:
                    try: c.a=int(chr(self.char())+chr(self.char()),16)
                    except EOFError: return 'input'
                elif pc==0x1e3b: self.emit(f'{c.a:02X}')
                self.rts()
                continue
            if pc not in self.observed: raise RuntimeError(f'execution entered untranscribed address {pc:04X}')
            c.step()
        raise RuntimeError(f'instruction budget exhausted at {c.pc:04X}')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--program',type=Path)
    p.add_argument('--run',action='store_true')
    args=p.parse_args()
    t=Terminal(args.program.read_text() if args.program else '',0x500 if args.run else 0x200,interactive=True)
    try: print('\n['+t.run()+']')
    except (RuntimeError, EOFError, ValueError) as e: print('\n'+str(e),file=sys.stderr); sys.exit(1)
