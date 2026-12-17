"""FREDDIE PILOT V4.2: separately assembled expansion-RAM repair edition."""
from v41 import Terminal as V41
from reviewed_patches import asm, patch
from pathlib import Path
import argparse

NUMERIC = 0x1200
STRINGS = 0x1400
SEED = 0x16f0

def routine(t, start, end, lines):
    data = asm(start, lines)
    if start + len(data) > end:
        raise ValueError(f'Overlay overflow at {start:04X}')
    patch(t, start, data)

class Terminal(V41):
    def __init__(self, *args, seed=0xA5, **kwargs):
        if not 1 <= seed <= 255:
            raise ValueError('Seed must be 1..255')
        super().__init__(*args, **kwargs)
        # Relocate every indexed numeric access, including old unused Q store.
        for address in (0x618,0x6f6,0x746,0x782,0x78f,0x796,
                        0x7f7,0x937,0x989,0x99a,0x9e0):
            assert self.mem[address+1:address+3] == [0,8]
            patch(self,address+2,b'\x12')
        # Return stack in its own page; inherited depth guards still apply.
        patch(self,0x80f,b'\x13')
        patch(self,0x813,'4C 80 19')
        patch(self,0x822,'4C C0 19')
        patch(self,0x500,'20 00 16')
        patch(self,0x74c,'4C 00 17')
        patch(self,0x702,'4C 80 17')
        patch(self,0x967,'4C 00 18')
        patch(self,0x5ba,'4C 00 19')
        self.mem[SEED]=seed
        # Preserve original startup, clear relocated numeric/string storage.
        routine(self,0x1600,0x1680,[
            'JSR $07C8','LDA #$00','TAX','clear:',
            'STA $1200,X','STA $1400,X','STA $1500,X','INX','BNE @clear',
            'LDA $16F0','BNE @done','LDA #$A5','STA $16F0','done:','RTS'])
        # A-Z -> dedicated 16-byte slot at $1400-$159F. Pointer $D2/$D3.
        routine(self,0x1680,0x16c0,[
            'SEC','SBC #$41','BCC @bad','CMP #$1A','BCS @bad',
            'PHA','ASL A','ASL A','ASL A','ASL A','STA $D2',
            'PLA','LSR A','LSR A','LSR A','LSR A','CLC','ADC #$14',
            'STA $D3','RTS','bad:','JMP $1A00'])
        # Read at most 14 characters, discard overflow through CR. Backspace
        # removes one stored character; a leading backspace is ignored.
        routine(self,0x1700,0x1780,[
            'JSR $079D','JSR $07C3','JSR $1680','LDY #$00',
            'next:','STY $EC','JSR $1E5A','LDY $EC','CMP #$0D','BEQ @done',
            'CMP #$08','BEQ @back','CPY #$0E','BCS @next',
            'STA ($D2),Y','INY','JMP @next',
            'back:','CPY #$00','BEQ @next','DEY','JMP @next',
            'done:','LDA #$00','STA ($D2),Y','JMP $05A0'])
        routine(self,0x1780,0x1800,[
            'JSR $079D','JSR $07C3','JSR $1680','LDY #$00',
            'next:','CPY #$0E','BCS @done','LDA ($D2),Y','BEQ @done',
            'STY $EC','JSR $1EA0','LDY $EC','INY','JMP @next',
            'done:','JSR $079D','JMP $0589'])
        # Modern repair syntax Q:nn (ASCII 01..99), result in #Z.
        # 8-bit maximal LFSR, rejection sampling over 1..bound, then
        # subtract 1 and convert binary to packed decimal.
        routine(self,0x1800,0x1900,[
            'JSR $07A4','JSR $07C3','SEC','SBC #$30','CMP #$0A','BCS @bad',
            'STA $20','ASL A','ASL A','CLC','ADC $20','ASL A','STA $20',
            'JSR $079D','JSR $07C3','SEC','SBC #$30','CMP #$0A','BCS @bad',
            'CLC','ADC $20','BEQ @bad','STA $20','JSR $079D','JSR $07C3',
            'CMP #$0D','BNE @bad',
            'sample:','LDA $16F0','LSR A','BCC @store','EOR #$B8',
            'store:','STA $16F0','CMP $20','BCC @accept','BEQ @accept','JMP @sample',
            'accept:','TAX','DEX','LDA #$00','SED',
            'convert:','CPX #$00','BEQ @done','CLC','ADC #$01','DEX','JMP @convert',
            'done:','CLD','STA $125A','JMP $05A0','bad:','JMP $1A40'])
        # Plain A: answer storage $00..$2F; no underflow or overflow.
        routine(self,0x1900,0x1980,[
            'LDX #$00','next:','STX $EC','JSR $1E5A','LDX $EC',
            'CMP #$0D','BEQ @done','CMP #$08','BEQ @back',
            'CPX #$30','BCS @next','STA $00,X','INX','JMP @next',
            'back:','CPX #$00','BEQ @next','DEX','JMP @next',
            'done:','STX $E8','JMP $05A0'])
        # Native guards supplement the inherited emulator checks.
        routine(self,0x1980,0x19c0,[
            'LDA $D0','CMP #$8E','BCS @bad','LDY #$00',
            'LDA $E4','STA ($D0),Y','INC $D0','LDA $E5',
            'STA ($D0),Y','INC $D0','RTS','bad:','JMP $1A80'])
        routine(self,0x19c0,0x1a00,[
            'LDA $D0','CMP #$61','BCC @bad','DEC $D0','LDY #$00',
            'LDA ($D0),Y','STA $E5','DEC $D0','LDA ($D0),Y',
            'STA $E4','RTS','bad:','JMP $1A80'])
        for addr,msg in ((0x1a00,b'INVALID STRING VARIABLE'),
                         (0x1a40,b'INVALID Q BOUND'),
                         (0x1a80,b'RETURN STACK ERROR')):
            routine(self,addr,addr+0x20,[
                'LDX #$00','next:',f'LDA ${addr+0x20:04X},X','BEQ @end',
                'JSR $1EA0','INX','JMP @next','end:','JSR $1E2F','JMP $1C4F'])
            patch(self,addr+0x20,msg+b'\x00')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--program',type=Path)
    p.add_argument('--run',action='store_true')
    p.add_argument('--seed',type=int,default=0xA5)
    a=p.parse_args()
    t=Terminal(a.program.read_text() if a.program else '',
               0x500 if a.run else 0x200,interactive=True,seed=a.seed)
    try:
        print('\n['+t.run()+']')
    except (RuntimeError,EOFError,ValueError) as e:
        p.exit(1,str(e)+'\n')
