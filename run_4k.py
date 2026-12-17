#!/usr/bin/env python3
"""Interactive original KIM-1 ROM + FREDDIE PILOT repaired 4K tape."""
import sys,termios,tty
from pathlib import Path
ROOT=Path(__file__).resolve().parent
from kim_emulator import Kim
from paper_tape import decode
import argparse
def flush(k):
    if k.output:
        s=''.join(k.output).replace('\x0c','\r\n').replace('\x00','')
        print(s,end='',flush=True);k.output.clear()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom-dir',type=Path,help='directory containing independently obtained KIM ROMs')
    p.add_argument('--tape',type=Path,default=ROOT/'dist/Freddie-PILOT-1981-4K-Repaired.ptp')
    p.add_argument('--demo-only',action='store_true')
    a=p.parse_args()
    k=Kim(rom_dir=a.rom_dir)
    image=a.tape.read_bytes()
    k.until(lambda:k.m.pc==0x1e5a)
    k.send(b'L'+image)
    data=decode(image)
    assert all(k.m.memory[a]==v for a,v in data.items())
    print('\nFREDDIE PILOT — James (Freddie) Temple, 1981')
    print('KIM-1  /  NMOS 6502 emulation  /  4 KiB RAM')
    print(f'Original monitor LOAD accepted {len(data)} bytes; verified every byte.')
    k.output.clear()
    k.send(b'0200 G')
    flush(k)
    print('\n[Demonstration: entering a short PILOT program through the editor.]')
    for code in ('IT:FREDDIE PILOT 1981\r','IT:45 YEARS LATER\r','IT:STILL RUNNING!\r','IE:\r'):
        print(code.rstrip('\r'))
        k.send(code.encode());flush(k)
    print('\n[B — list first line; P — execute.]')
    k.send(b'B');flush(k)
    k.send(b'P');flush(k)
    print(f'\n[Native app instructions: {k.app_opcodes:,}; original monitor instructions: {k.rom_opcodes:,}]')
    print('[Returning to the editor; your original code is ready for commands.]')
    k.send(b'0200 G');flush(k)
    if a.demo_only:return
    print('\nEditor: I = insert, B = beginning, P = execute, M = monitor. Ctrl-C clears text; Ctrl-D exits emulator.')
    fd=sys.stdin.fileno()
    old=termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        while True:
            ch=sys.stdin.read(1)
            if not ch or ch=='\x04':break
            if ch=='\n':ch='\r'
            if ch=='\x7f':ch='\x08'
            if ch=='\r':print('\r\n',end='',flush=True)
            elif ch=='\x08':print('\b \b',end='',flush=True)
            elif ' '<=ch<='~':print(ch,end='',flush=True)
            k.send(ch.encode('ascii',errors='ignore'));flush(k)
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,old)
        print('\nEmulator stopped.')
if __name__=='__main__':main()
