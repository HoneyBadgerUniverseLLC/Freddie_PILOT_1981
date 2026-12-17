# FREDDIE PILOT 1981

Recovered 6502 editor V3.0 (July 27, 1981) and interpreter V4.0 (August 22, 1981), written by James (Freddie) Temple. This separate December 2026 build restores the notebook machine code and repacks the later reviewed V4.2 repairs into a 4 KiB KIM-1 memory map. It retains the original line-at-a-time editor.

The original transcription is preserved unchanged, and the repaired edition is clearly distinguished. This is not a claim to have reconstructed every lost byte of the original working 1981 program.

## Files

| File | Purpose |
|---|---|
| [Original notebook hex transcription](transcription/pages.txt) | Preserved address/hex records and photo identifiers |
| [Original disassembly](docs/assembly/freddie-original-disassembly.lst) | Address, opcode, and reconstructed mnemonic listing; gaps identified |
| [Repaired 4 KiB disassembly](docs/assembly/freddie-4k-repaired.lst) | Exact repaired executable bytes and data with repair region headings |
| [Paper tape](dist/Freddie-PILOT-1981-4K-Repaired.ptp) | Checksummed ASCII KIM monitor load records |
| [Validation](VALIDATION.md) | Original monitor ROM load/GO tests, coverage and limitations |
| [Original notebook photographs](https://github.com/HoneyBadgerUniverseLLC/HB_PILOT/tree/b5ef0f704cc5438660aa27c5a64c79032366040d/freddie/original/photos) | The original photographed pages; retained in the existing historical archive |

The notebook originally recorded machine code. The mnemonic listing here is **a mechanical disassembly**, not a recovered original symbolic assembler source. The duplicate transcription pair at $0418 is removed from the decoded comparison view; $0787 and other missing addresses remain explicitly untranscribed. The raw transcription remains intact.

## Memory and hardware requirements

**Requires 4 KiB writable RAM ($0000–$0FFF), plus a KIM-1 monitor. Do not upload the full tape onto a stock KIM Uno.** Its $0400–$07FF region is EEPROM, not ordinary RAM, and the 4K address range is not available on that stock device.

| Range | Purpose |
|---|---|
| $00E0–$00E5 | Initialized editor text pointers |
| $0200 | Historical editor entry |
| $0500 | Historical interpreter entry |
| $0200–$09FF | Recovered code and packed repair routines |
| $0A00–$0ABF | Text buffer: 191 characters plus end marker |
| $0AC0–$0C5F, $0C8E–$0CFF, $0EA0–$0EFF | Packed repairs and initialized repair data |
| $0C60–$0C8D | Native return stack |
| $0D00–$0E9F | Bounded strings |
| $0F00–$0FFF | Numeric variable page |

The repaired tape deposits 2,640 bytes, including initialization data. The original editor had more text storage; the shorter buffer is a deliberate tradeoff to fit the repair routines and isolated variables in 4 KiB.

## Run the KIM-1 TTY emulator

The runner executes actual NMOS 6502 opcodes through py65. It boots the original monitor from its warm entry, loads the exact checksummed tape using the monitor's original LOAD parser, checks every loaded byte, then enters the editor via the monitor GO routine. Only hardware-facing GETCH and OUTCH are intercepted. It is a focused TTY runner, not a cycle-accurate general KIM-1 hardware or LED/keypad emulator. This release does not include any monitor ROM image.

1. Install Python 3 and the pinned emulator dependency.

   ```sh
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```

2. Obtain the correct KIM-1 ROM images separately. The tested files are available as separately maintained inputs in [the emu8 KIM-1 directory](https://github.com/alex-code1234/emu8/tree/master/kim1). Place them in the ignored local `rom/` directory or set `KIM_ROM_DIR`.

   | File | SHA-256 |
   |---|---|
   | KIM-1_65302.bin | `79c6dbd54aa3911f53c1068c4310aabceb7a6ce9714d1c402b73af76ea109237` |
   | KIM-1_65303.bin | `80f5c6393e0bbcfc8a5b68fd73858da34e6d6a415f32d4820f21edb52fecafec` |

   The emulator checks the sizes and hashes before starting. It does not download ROMs automatically.

3. Run the demonstration and enter the interactive editor:

   ```sh
   .venv/bin/python run_4k.py
   ```

   For interactive use on macOS or Linux, the runner uses a Unix terminal. On macOS, `Start-FREDDIE-PILOT-1981.command` runs the same emulator. For a noninteractive demonstration use `--demo-only`; use `--rom-dir /path/to/rom` to specify a separate ROM location.

## Original line-at-a-time editing

The demonstration enters a program by typing editor commands, not by directly calling a modern interpreter. The example below starts with an empty editor after a fresh tape load:

```text
>IT:HELLO 1981
>IE:
>B
T:HELLO 1981
>P
HELLO 1981
```

Press Return after each inserted PILOT line. `I` inserts text, `B` displays the first line, and `P` executes the program. Ctrl-C clears the text; `M` returns to the monitor. Ctrl-D exits the emulator. The original editor contains additional line navigation and search commands; not all edge cases are qualified. Use `0200 G` in the monitor to return to the editor.

The included automatic demonstration loads three short text lines, lists the first, runs the program, and returns to the editor.

## Paper tape on expanded KIM-1 hardware

The exact release tape can be transmitted as paced ASCII text to an expanded 4 KiB KIM-1 in TTY monitor LOAD mode. First back up any existing RAM, confirm the target memory map and serial settings, and type uppercase `L` in the monitor. Send the tape with approximately 10 ms per character and 100 ms per line. Confirm completion and readback before running. Launch at `0200 G` (editor); `0500 G` directly runs a previously entered program.

No original physical 1976 KIM-1 has been tested with this release, and no EEPROM or firmware was written.

## Reproduce the release

```sh
make build
make test
make demo
.venv/bin/python make_listings.py
```

`make build` regenerates the tape and compares it byte-for-byte with the distributed tape. The ROM input is required only for running the emulator and tests.

The original source is from the [HB PILOT historical archive](https://github.com/HoneyBadgerUniverseLLC/HB_PILOT/tree/b5ef0f704cc5438660aa27c5a64c79032366040d/freddie), including the V4.2 overlay at commit `11164de`. The 4K reconstruction adds packed repair relocation, native guards, and small monitor I/O adapters. See [NOTICE.md](NOTICE.md) for GPLv3, CC BY 4.0, and third-party notices.

[Download the 2026 restoration release](https://github.com/HoneyBadgerUniverseLLC/Freddie_PILOT_1981/releases/tag/v1.0.0).

Maintained by Honey Badger Universe LLC.
