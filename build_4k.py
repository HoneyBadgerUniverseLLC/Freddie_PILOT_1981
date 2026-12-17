"""Native 4K KIM-1 restoration. Relocate repaired code; preserve notebook archive."""
from pathlib import Path
from v42 import Terminal
from reviewed_patches import asm
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import json,hashlib
ROOT=Path(__file__).resolve().parent
t=Terminal()
mem=t.mem
obs=t.observed
# Remove dependencies on host-side initialization and guards. Keep work area
# below $1000; original text buffer shortened to 192 bytes (191 chars + end).
def put(a,b):
    if isinstance(b,str):b=bytes.fromhex(b)
    mem[a:a+len(b)]=b
    obs.update({a+i:v for i,v in enumerate(b)})
def routine(a,lines):
    b=asm(a,lines);put(a,b);return (a,len(b),True)
regions=[]
for a,b in [(0x1000,0x1059),(0x1100,0x1115),(0x1140,0x116c),
            (0x1180,0x1194),(0x11a0,0x11b1),
            (0x1680,0x169e),(0x1700,0x1733),(0x1780,0x17a4),
            (0x1800,0x1863),(0x1900,0x1928),(0x1980,0x1998),
            (0x19c0,0x19d8),(0x1a00,0x1a14),(0x1a20,0x1a38),
            (0x1a40,0x1a54),(0x1a60,0x1a70),(0x1a80,0x1a94),(0x1aa0,0x1ab3)]:
    regions.append((a,b-a,a not in (0x11a0,0x1a20,0x1a60,0x1aa0)))
# Native memory initialization: original interpreter reset plus clear numeric
# & exact string region. Keep scratch, code and native seed above $0E9F intact.
regions.append(routine(0x1600,[
    'CLD','JSR $07C8','LDA #$00','TAX','clear:',
    'STA $0F00,X','STA $0D00,X','INX','BNE @clear',
    'LDX #$9F','high:','STA $0E00,X','DEX','BPL @high',
    'LDA $16F0','BNE @done','LDA #$A5','STA $16F0','done:','RTS']))
put(0x16f0,b'\xa5');regions.append((0x16f0,1,False))
# Native guard at every statement scan and editor insert (formerly host-only).
regions.append(routine(0x3000,[
    'LDA $E5','CMP #$0A','BNE @end','LDA $E4','CMP #$C0','BCS @end','JSR $07C3','CMP #$FF','BEQ @end',
    'JMP $0560','end:','JMP $1C4F']))
regions.append(routine(0x3040,[
    'LDA $E3','CMP #$0A','BNE @full','LDA $E2','CMP #$BF','BCS @full',
    'JSR $045F','JMP $0381','full:','JMP $020A']))
# Editor clear resets all text pointers and is safe on a 256-byte buffer.
regions.append(routine(0x3080,[
    'LDA #$00','STA $E0','STA $E2','STA $E4',
    'LDA #$0A','STA $E1','STA $E3','STA $E5','LDY #$00','LDA #$FF',
    'STA ($E0),Y','JMP $020A']))
# Native monitor adapter: preserves the same registers as the historical
# restoration's emulator API. Only I/O calls are adapted, not calculation.
def preserve(a,rom):
    return routine(a,['PHP','PHA','TXA','PHA','TYA','PHA','TSX',
        'LDA $0103,X',f'JSR ${rom:04X}','PLA','TAY','PLA','TAX','PLA','PLP','RTS'])
def read(a,rom):
    return routine(a,['TXA','PHA','TYA','PHA',f'JSR ${rom:04X}',
        'STA $3240','PLA','TAY','PLA','TAX','LDA $3240','RTS'])
regions.extend([preserve(0x3100,0x1ea0),preserve(0x3140,0x1e3b),
                read(0x3180,0x1e5a),read(0x31c0,0x1f9d)])
regions.append(routine(0x3200,['PHP','PHA','LDA #$0D','JSR $3100',
                        'LDA #$0A','JSR $3100','PLA','PLP','RTS']))
# Dedicated RAM scratch, separate from code at $3000 above.
put(0x3240,b'\x00');regions.append((0x3240,1,False))
# Messages reconstructed, not claimed verbatim.
for a,s in [(0x3280,b'FREDDIE PILOT 1981 / 4K REPAIR\x00'),(0x32c0,b'END OF TEXT\x00')]:
    put(a,s);regions.append((a,len(s),False))
# Known original code modifications.
put(0x055d,'4C 00 30')
put(0x037e,'4C 40 30')
put(0x025d,'4C 80 30')
put(0x0270,'0B') # editor clear loop ends when page $0B reached
# Move numeric indexed storage to $0Fxx, return stack to $0C60-$0C8D.
for a in (0x618,0x6f6,0x746,0x782,0x78f,0x796,0x7f7,0x937,0x989,0x99a,0x9e0):
    assert mem[a+1:a+3]==[0,0x12],hex(a)
    put(a+2,b'\x0f')
put(0x080f,b'\x0c')
# String slot address construction is a high-byte immediate.
for a in range(0x1680,0x169e-1):
    if mem[a:a+2]==[0x69,0x14]:put(a+1,b'\x0d')
# Match seed and helper absolute target addresses after packing.
# Fixed full pages: $0A text, $0D/$0E00-9F strings, $0F numeric.
# Allocate every repair block in proven original holes or spare expansion.
free=[[0x489,0x500],[0x83a,0x8a0],[0x9e4,0xa00],[0xac0,0xc60],
      [0xc8e,0xd00],[0xea0,0xf00],[0x8e4,0x8f0],[0x8ca,0x8d0],[0x8be,0x8c0]]
loc={}
for old,n,code in sorted(regions,key=lambda r:-r[1]):
    opts=[i for i,(a,b) in enumerate(free) if b-a>=n]
    if not opts:raise RuntimeError(f'Cannot place {old:04X}, {n} bytes: {free}')
    i=min(opts,key=lambda i:free[i][1]-free[i][0]);a,b=free[i]
    loc[old]=a;free[i][0]+=n
def relocate(addr):
    if addr==0x125a:return 0xf5a
    for old,n,_ in regions:
        if old<=addr<old+n:return loc[old]+addr-old
    return addr
io={0x1ea0:loc[0x3100],0x1e3b:loc[0x3140],0x1e5a:loc[0x3180],0x1f9d:loc[0x31c0],0x1e2f:loc[0x3200]}
# Preserve native ROM calls inside the adapter shims, redirect app calls
# and all absolute in-block references (branches retain displacement).
d=Disassembler(MPU(memory=mem))
def fix(src,n,adapter=False):
    b=bytearray(mem[src:src+n]);p=src
    while p<src+n:
        size,ins=d.instruction_at(p)
        if p+size>src+n:raise RuntimeError((hex(p),ins))
        if size==3:
            a=mem[p+1]+256*mem[p+2]
            new=relocate(a)
            if not adapter and mem[p] in (0x20,0x4c):new=io.get(a,new)
            if new!=a:b[p-src+1:p-src+3]=new.to_bytes(2,'little')
        p+=size
    return b
image={a:mem[a] for a in obs if 0x200<=a<0xa00}
# Use exact original core code spans, excluding the known skipped bytes.
# Patch absolute subroutine calls, including scanner and insertion guards.
for a in sorted(image):
    if image[a] in (0x20,0x4c) and a+1 in image and a+2 in image:
        dest=image[a+1]+256*image[a+2]
        new=io.get(dest,relocate(dest))
        if new!=dest: image[a+1],image[a+2]=new&255,new>>8
# Correct historical reconstructed message pointers; no stack-page messages.
for a,old in [(0x204,0x3280),(0x2cd,0x32c0)]:
    locaddr=loc[old];image[a]=locaddr&255;image[a+2]=locaddr>>8
# All copied routines move together, including absolute jumps and data.
for old,n,code in regions:
    dest=loc[old]
    b=fix(old,n,old in (0x3100,0x3140,0x3180,0x31c0)) if code else bytes(mem[old:old+n])
    assert not any(dest+i in image for i in range(n)),hex(dest)
    image.update({dest+i:x for i,x in enumerate(b)})
# Loader sets editor start, end and cursor; no monitor scratch or stack data.
for a,v in enumerate((0,10,0,10,0,10),0xe0):image[a]=v
image[0xa00]=0xff
assert max(image)<0x1000
# Encode sparse KIM monitor paper-tape records.
from paper_tape import tape
out=ROOT/'build';out.mkdir(exist_ok=True)
p=out/'Freddie-PILOT-1981-4K-Repaired.ptp';p.write_bytes(tape(image))
(out/'image.json').write_text(json.dumps({f'{a:04X}':v for a,v in sorted(image.items())},indent=2))
(out/'relocation.json').write_text(json.dumps({f'{a:04X}':f'{b:04X}' for a,b in sorted(loc.items())},indent=2))
print(f'{p.name}: {len(image)} loaded bytes, {len(p.read_bytes())} tape bytes, SHA256 {hashlib.sha256(p.read_bytes()).hexdigest()}')
print('Remaining holes:',[(hex(a),hex(b)) for a,b in free])
