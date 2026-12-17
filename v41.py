"""FREDDIE PILOT V4.1: a separate continuation of the 1981 interpreter."""
from reviewed_terminal import Terminal as ReviewedTerminal
from reviewed_patches import asm,patch
from pathlib import Path
import argparse

class Terminal(ReviewedTerminal):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        # The original C: parser falls through to its error handler at $0930.
        # Dispatch the new slash operator there, preserving +, -, and *.
        patch(self,0x0930,'4C 00 11')
        patch(self,0x1100,asm(0x1100,[
            'CMP #$2F','BEQ @divide','JMP $0571','divide:',
            'JSR $079D','LDX #$01','JSR $0978','JSR $1140','JMP $0503']))
        # Unsigned packed BCD division by repeated subtraction.
        # $10 dividend, $11 divisor, $12 quotient, $19 remainder.
        # The historical result store at $0995 writes to the selected variable.
        patch(self,0x1140,asm(0x1140,[
            'LDA $11','BEQ @zero','LDA #$00','STA $12','LDA $10','STA $19',
            'SED','loop:','LDA $19','CMP $11','BCC @done',
            'SEC','SBC $11','STA $19','CLC','LDA $12','ADC #$01',
            'STA $12','JMP @loop','done:','CLD','LDA $12','JMP $0995',
            'zero:','CLD','JMP $1180']))
        # Print an explicit diagnostic using the original KIM output interface.
        patch(self,0x1180,asm(0x1180,[
            'LDX #$00','next:','LDA $11A0,X','BEQ @end','JSR $1EA0',
            'INX','JMP @next','end:','JSR $1E2F','JMP $1C4F']))
        patch(self,0x11a0,b'DIVISION BY ZERO\x00')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--program',type=Path);p.add_argument('--run',action='store_true')
    a=p.parse_args()
    # .pilot files can contain raw historical ESC operands. The quiz uses
    # variable input instead, and needs no escape bytes in its source.
    t=Terminal(a.program.read_text() if a.program else '',0x500 if a.run else 0x200,interactive=True)
    try:print('\n['+t.run()+']')
    except (RuntimeError,EOFError,ValueError) as e:p.exit(1,str(e)+'\n')
