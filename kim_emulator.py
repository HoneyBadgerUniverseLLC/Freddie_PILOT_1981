"""Expanded 4 KiB KIM-1 TTY runner using original, separately supplied ROMs.

Derived from the MIT-licensed TesseraGrid KIM Uno ROM test harness.
This is a TTY-focused monitor emulator, not an RIOT cycle-accurate model.
Only hardware-facing GETCH and OUTCH are intercepted; all parser, tape
loader, hex conversion, GO, and FREDDIE PILOT instructions execute in py65.
"""
from collections import deque
from pathlib import Path
import hashlib, os
from py65.devices.mpu6502 import MPU

ROM_FILES = (
    ("KIM-1_65302.bin",0x1c00,"79c6dbd54aa3911f53c1068c4310aabceb7a6ce9714d1c402b73af76ea109237"),
    ("KIM-1_65303.bin",0x1800,"80f5c6393e0bbcfc8a5b68fd73858da34e6d6a415f32d4820f21edb52fecafec"),
)

class Memory(list):
    """4 KiB RAM and separately mapped RIOT workspace; ROM read-only."""
    def __setitem__(self,address,value):
        if isinstance(address,slice):
            raise ValueError("Unexpected block write after ROM initialization")
        if not (0<=address<0x1000 or 0x1700<=address<0x1800):
            raise ValueError(f"Write outside 4 KiB RAM / RIOT at ${address:04X}")
        super().__setitem__(address,value)

class Kim:
    def __init__(self,tty=True,rom_dir=None):
        if not tty: raise ValueError("This runner supports TTY mode only")
        rom_dir=Path(rom_dir or os.environ.get("KIM_ROM_DIR",Path(__file__).resolve().parent/"rom"))
        mem=[0]*65536
        for filename,address,expected in ROM_FILES:
            file=rom_dir/filename
            if not file.is_file():
                raise FileNotFoundError(f"Missing separately supplied KIM ROM: {file}")
            b=file.read_bytes()
            if len(b)!=1024 or hashlib.sha256(b).hexdigest()!=expected:
                raise ValueError(f"Wrong ROM revision or damaged file: {file}")
            mem[address:address+1024]=b
        self.m=MPU(memory=Memory(mem))
        m=self.m
        m.memory[0x1740]=0
        m.memory[0xf2]=0xff
        m.memory[0xf1]=0x20
        m.sp=0xff
        m.pc=0x1c4f
        self.input=deque()
        self.output=[]
        self.rom_opcodes=0
        self.app_opcodes=0

    def acc(self,value):
        self.m.a=value
        self.m.p=(self.m.p&~0x82)|(2 if value==0 else 0)|(value&0x80)

    def ret(self):
        self.m.pc=(self.m.stPopWord()+1)&65535

    def tick(self):
        m=self.m
        if m.pc==0x1e5a:
            self.acc(self.input.popleft())
            m.y=0xff
            self.ret()
        elif m.pc==0x1ea0:
            self.output.append(chr(m.a))
            self.acc(0xff)
            m.y=0xff
            self.ret()
        else:
            if not (0x200<=m.pc<0x1000 or 0x1800<=m.pc<0x2000):
                raise RuntimeError(f"Execution outside program RAM/ROM at ${m.pc:04X}")
            if m.pc>=0x1800:self.rom_opcodes+=1
            else:self.app_opcodes+=1
            m.step()

    def until(self,predicate,limit=2000000):
        for _ in range(limit):
            if predicate():return
            self.tick()
        raise RuntimeError(f"Instruction limit at ${self.m.pc:04X}")

    def send(self,data):
        self.input.extend(data)
        self.until(lambda:self.m.pc==0x1e5a and not self.input)
