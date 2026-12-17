"""Create address/byte/mnemonic analysis listings without inventing original source."""
from pathlib import Path
from itertools import groupby
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
from terminal import load
import build_4k as b

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'docs/assembly'
OUT.mkdir(parents=True,exist_ok=True)

def runs(keys):
    for _,g in groupby(enumerate(sorted(keys)),lambda x:x[1]-x[0]):
        a=[x[1] for x in g];yield a[0],a[-1]+1

def listing(mem,start,end,code=True):
    d=Disassembler(MPU(memory=list(mem)))
    p=start;out=[]
    while p<end:
        n,ins=d.instruction_at(p) if code else (min(8,end-p),"")
        if not code or p+n>end or ins.startswith("???"):
            n=min(n,end-p)
            if code:n=1
            ins=".BYTE "+",".join(f"${v:02X}" for v in mem[p:p+n])
        h=' '.join(f'{v:02X}' for v in mem[p:p+n])
        out.append(f'{p:04X}  {h:<24s} {ins}')
        p+=n
    return out

mem,observed=load()
o=['; FREDDIE PILOT — original 1981 notebook bytes, analysis disassembly',
   '; Author: James (Freddie) Temple. Editor V3.0, interpreter V4.0.',
   '; NOT an original assembler source file or a runnable repaired image.',
   '; The exact transcription (including ambiguities) is transcription/pages.txt.',
   '; Duplicate transcription pair at $0418 removed, $0787 kept untranscribed;',
   '; all remaining gaps retained. No runtime repairs applied to this listing.',
   '; Mnemonics are mechanically decoded, not recovered symbolic labels.',
   '; ADDRESS  HEX BYTES                 INSTRUCTION','']
prev=None
for a,z in runs(observed):
    if prev is not None and a>prev:o.append(f'; GAP ${prev:04X}-${a-1:04X}: untranscribed; no bytes invented')
    o+=listing(mem,a,z);prev=z
(OUT/'freddie-original-disassembly.lst').write_text('\n'.join(o).rstrip()+'\n')

names={0x1000:'Match alternatives',0x1100:'Division dispatch',0x1140:'BCD division',
       0x1180:'Division diagnostic',0x11a0:'Division message',
       0x1600:'Native initialization',0x1680:'String slot address',
       0x1700:'Bounded string input',0x1780:'String output',
       0x1800:'Bounded random value',0x1900:'Bounded plain input',
       0x1980:'Return stack push',0x19c0:'Return stack pop',
       0x1a00:'Invalid string diagnostic',0x1a20:'Invalid string message',
       0x1a40:'Invalid bound diagnostic',0x1a60:'Invalid bound message',
       0x1a80:'Return error diagnostic',0x1aa0:'Return error message',
       0x16f0:'PRNG seed',0x3000:'Native statement scan guard',
       0x3040:'Editor capacity guard',0x3080:'Editor clear',
       0x3100:'Monitor OUTCH adapter',0x3140:'Monitor PRTBYT adapter',
       0x3180:'Monitor GETCH adapter',0x31c0:'Monitor GETBYT adapter',
       0x3200:'Monitor newline adapter',0x3240:'I/O scratch',
       0x3280:'Reconstructed startup message',0x32c0:'Reconstructed end message'}
mem=[0]*65536
for a,v in b.image.items():mem[a]=v
groups=[];claimed=set()
for old,n,code in b.regions:
    a=b.loc[old];groups.append((a,a+n,code,names[old]))
    claimed.update(range(a,a+n))
for a,z in runs(set(b.image)-claimed):
    groups.append((a,z,0x200<=a<0xa00,
                   'Retained original code with repaired bytes' if 0x200<=a<0xa00
                   else 'Initialized editor data'))
o=['; FREDDIE PILOT — 4 KiB repaired edition, exact loaded bytes',
   '; 2026 restoration based on recovered 1981 listings and V4.2 repair overlay.',
   '; Addresses are the final packed 4K RAM layout; code disassembled mechanically.',
   '; Data blocks are displayed as .BYTE rather than instructions.',
   '; ADDRESS  HEX BYTES                INSTRUCTION','']
for a,z,code,name in sorted(groups):
    o.append(f'; ${a:04X}-${z-1:04X}: {name}')
    o+=listing(mem,a,z,code);o.append('')
(OUT/'freddie-4k-repaired.lst').write_text('\n'.join(o).rstrip()+'\n')
