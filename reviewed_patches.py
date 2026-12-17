from terminal import Terminal
from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU
# Assemble small replacement routines with symbolic branch labels resolved by a two-pass helper.
def asm(start,lines):
 a=Assembler(MPU()); labels={}; pc=start
 for line in lines:
  if line.endswith(':'): labels[line[:-1]]=pc; continue
  s=line
  if '@' in s: s=s.split('@')[0]+f'${pc:04X}'
  pc+=len(a.assemble(s,pc))
 pc=start; out=[]
 for line in lines:
  if line.endswith(':'):continue
  if '@' in line:
   op,label=line.split('@'); line=op+f'${labels[label]:04X}'
  b=a.assemble(line,pc);out+=b;pc+=len(b)
 return bytes(out)
def patch(t,addr,b):
 if isinstance(b,str):b=bytes.fromhex(b)
 t.mem[addr:addr+len(b)]=b;t.observed.update({addr+i:v for i,v in enumerate(b)})
def repairs(t):
 # Conditional dispatch: Y and N share dispatcher at 05EA.
 patch(t,0x05de,'A5 EA C9 01 F0 06 20 A4 07 4C A0 05')
 patch(t,0x05ea,'20 A4 07')
 # Conditional dispatch jumps currently increment past the nested opcode. Replace with NOPs.
 for a in (0x05ff,0x0605,0x060b,0x0804): patch(t,a,'EA EA EA')
 # When condition false skip full nested statement, not merely scan to its colon.
 patch(t,0x05e4,'4C D0 08 EA EA EA')
 patch(t,0x08d0,asm(0x08d0,['JSR $07C3','CMP #$0D','BEQ @done','CMP #$FF','BEQ @done','JSR $079D','JMP $08D0','done:','JMP $05A0']))
 # N: invert condition by comparing to zero, then branch directly to common dispatcher or skip.
 patch(t,0x0672,'4C C0 08 EA EA EA EA')
 patch(t,0x08c0,asm(0x08c0,['LDA $EA','BEQ @yes','JMP $05E4','yes:','JMP $05EA']))
 # Variable output returns to text loop, not input entry.
 patch(t,0x0700,'89');patch(t,0x0737,'89')
 # Zero initializes X.
 patch(t,0x0779,'20 A4 07 20 C3 07 AA A9 00 9D 00 08 4C A0 05')
 # 0779-0787 includes original one-byte hole, no overlap with B at 0788.
 # Literal arithmetic operands consume escape + literal. Pointer position already correct.
 # Missing zero multiplication branch. Rebuild BCD decrement in a scratch area.
 patch(t,0x09a7,'4C A0 08')
 patch(t,0x08a0,asm(0x08a0,['LDA #$00','STA $12','loop:','LDA $11','BEQ @done','SED','SEC','SBC #$01','STA $11','CLC','LDA $12','ADC $10','STA $12','CLD','JMP @loop','done:','LDA $12','JMP $0995']))
 # Match: compare each comma-delimited prefix, scan to CR on failure or success.
 patch(t,0x067e,'4C 00 10')
 patch(t,0x1000,asm(0x1000,['JSR $07A4','next:','LDX #$00','char:','JSR $07C3','CMP #$2C','BEQ @good','CMP #$0D','BEQ @end','CPX $E8','BCS @miss','CMP $00,X','BNE @miss','INX','JSR $079D','JMP @char','end:','CPX #$00','BEQ @bad','good:','LDA #$01','STA $EA','JMP @finish','miss:','JSR $07C3','CMP #$0D','BEQ @bad','CMP #$2C','BEQ @advance','JSR $079D','JMP @miss','advance:','JSR $079D','JMP @next','bad:','LDA #$00','STA $EA','finish:','JSR $07C3','CMP #$0D','BEQ @exit','CMP #$FF','BEQ @exit','JSR $079D','JMP @finish','exit:','JMP $05A0']))
 # A separate end-of-program guard is provided by reviewed_terminal.py.
 # Match helper resides in expansion RAM at $1000, beyond the original text buffer.
