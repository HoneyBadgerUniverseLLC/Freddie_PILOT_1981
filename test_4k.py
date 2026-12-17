from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parent
from kim_emulator import Kim
from paper_tape import tape,decode
image={int(a,16):v for a,v in json.loads((ROOT/'build/image.json').read_text()).items()}
ptp=(ROOT/'build/Freddie-PILOT-1981-4K-Repaired.ptp').read_bytes()
assert decode(ptp)==image
assert ptp==(ROOT/'dist/Freddie-PILOT-1981-4K-Repaired.ptp').read_bytes()
def load(img=image):
    k=Kim(tty=True)
    k.until(lambda:k.m.pc==0x1e5a)
    k.send(b'L'+tape(img))
    errors=[(hex(a),v,k.m.memory[a]) for a,v in img.items() if k.m.memory[a]!=v]
    assert not errors,errors[:20]
    return k
def run(src='',keys='',entry=0x500):
    im=dict(image)
    s=src.replace('\n','\r').encode('ascii')
    if s and not s.endswith(b'\r'):s+=b'\r'
    assert len(s)<=191
    im.update({0xa00+i:b for i,b in enumerate(s+b'\xff')})
    end=0xa00+len(s);im[0xe2],im[0xe3]=end&255,end>>8
    k=load(im)
    k.input.extend(f'{entry:04X} G'.encode())
    k.until(lambda:k.m.pc==entry)
    k.output.clear()
    k.input.extend(keys.encode('ascii'))
    try:k.until(lambda:k.m.pc==0x1c4f,limit=350000)
    except Exception as e:
        print('FAIL state',hex(k.m.pc),'output',repr(''.join(k.output)[-150:]),'input',list(k.input)[:20]);raise
    lines=[x for x in ''.join(k.output).replace('\x0c','').replace('\x00','').splitlines() if x]
    return k,lines
k=load()
print(f'PASS original ROM loader: {len(image)} exact bytes, all below $1000')
cases=[
('text','T:ONE\nT:TWO\nE:','',['ONE','TWO']),
('yes','A:\nM:YES,\nY:T:OK\nN:T:NO\nE:','YES\r',['OK']),
('no','A:\nM:YES,\nY:T:OK\nN:T:NO\nE:','NO\r',['NO']),
('alternative','A:\nM:ONE,TWO\nY:T:OK\nN:T:NO\nE:','TWO\r',['OK']),
('counter','Z:A\nB:A\nT:#A\nE:','',['01']),
('add','C:A=\x1b\x03+\x1b\x04\nT:#A\nE:','',['07']),
('subtract','C:A=\x1b\x09-\x1b\x04\nT:#A\nE:','',['05']),
('multiply','C:A=\x1b\x03*\x1b\x04\nT:#A\nE:','',['12']),
('multiply zero','C:A=\x1b\x03*\x1b\x00\nT:#A\nE:','',['00']),
('subroutine','U:A\nT:BACK\nE:\n%A:T:SUB\nR:','',['SUB','BACK']),
('end marker guard','T:LAST','',['LAST']),
('division','A:#A\nA:#B\nC:C=A/B\nT:#C\nE:','2406',['04']),
('division by zero','C:A=\x1b\x03/\x1b\x00\nE:','',['DIVISION BY ZERO']),
('string variables','A:$A\nA:$Z\nT:$A/$Z\nE:','HELLO\rWORLD\r',['HELLO/WORLD']),
('string limit','A:$A\nA:$B\nT:$A/$B\nE:','12345678901234567890\rOK\r',['12345678901234/OK']),
('comparison','A:#A\nA:#B\nX:A>B\nY:T:YES\nN:T:NO\nE:','0504',['YES']),
('return underflow','R:','',['RETURN STACK ERROR']),
('random bound','Q:01\nT:#Z\nE:','',['00']),
]
for name,src,keys,expected in cases:
    k,lines=run(src,keys)
    assert lines==expected,(name,lines,expected)
    print('PASS',name,lines)
k,lines=run(keys='IT:HELLO 1981\rIE:\rBP',entry=0x200)
assert 'HELLO 1981' in ' '.join(lines),lines
print('PASS editor enter, list, execute:',lines)
for name,src,keys,expected in [
    ('invalid string','A:$1\nE:','',['INVALID STRING VARIABLE']),
    ('empty strings','T:[$A]\nA:$A\nT:[$A]\nE:','\r',['[]','[]']),
    ('leading backspace','A:\nM:AC\nY:T:OK\nN:T:NO\nE:','\x08AB\x08C\r',['OK']),
    ('random invalid','Q:00\nE:','',['INVALID Q BOUND']),
    ('comparison less','A:#A\nA:#B\nX:A<B\nY:T:YES\nN:T:NO\nE:','0399',['YES']),
    ('decimal multiply','C:A=\x1b\x02*\x1b\x12\nT:#A\nE:','',['24']),
    ('division remainder','C:A=\x1b\x25/\x1b\x04\nT:#A\nE:','',['06']),
]:
    k,lines=run(src,keys)
    assert lines==expected,(name,lines,expected)
    print('PASS',name,lines)
k,lines=run(keys='IT:OLD\r\x03IT:NEW\rIE:\rBP',entry=0x200)
assert lines[-1]=='>NEW',lines
print('PASS editor clear, replace program, execute:',lines)
# Exercise native buffer guard with a full buffer and stop at editor prompt.
im=dict(image)
im.update({0xa00+i:ord('X') for i in range(191)})
im[0xabf]=0xff
im[0xe2]=0xbf;im[0xe3]=0x0a
k=load(im);k.input.extend(b'0200 G');k.until(lambda:k.m.pc==0x200)
k.input.extend(b'I')
k.until(lambda:k.m.pc==0x20a and not k.input,limit=100000)
# The first prompt may be reached before command input; ensure I was consumed.
assert k.m.memory[0xabf]==0xff
assert k.m.memory[0xe2]==0xbf
print('PASS native editor full-buffer guard preserves end marker and pointer')
print('PASS 4K native restoration; no host-side PILOT guards or simulated arithmetic')
