# Validation — December 17, 2026

Original notebook transcription compared byte-for-byte with the existing HB PILOT archive. The unmodified historic photo archive remains in its original repository.

The release tape is the exact image James ran in the Mac Studio Terminal emulator on December 17, 2026. Independently rebuilt from the recovered 1981 machine bytes and the repaired V4.2 overlay, it has SHA-256:

`284f2c80e30e45c929574c89349bf0afad05b50612c8a3b3081df3f2e9a4a4e8`

## Reproducible tests

- Real KIM-1 monitor paper tape LOAD parsed the ASCII records and loaded all 2,640 addressed bytes exactly.
- Actual monitor GO executed the 6502 editor and interpreter. Only terminal I/O is intercepted; no host-side PILOT arithmetic/interpretation or host-side PILOT guards.
- The standalone runner rejects writes outside 4 KiB RAM and the mapped RIOT workspace, and treats monitor ROM as read-only.
- 28 application regression cases: text, yes/no and alternative matching, counters, BCD arithmetic, multiplication including zero, division including zero and remainder, numeric comparison, subroutines, missing E: marker termination, return-stack underflow, strings including bounds/invalid identifiers, bounded random values/invalid bounds, editor insert/list/run, Ctrl-C clear/reinsert/run, and native capacity guard.
- An additional interactive demonstration executed the reconstructed 1981 editor and program, then returned to the editor prompt.
- Original and corrected machine listings contain the addresses, hexadecimal bytes and decoded instructions. Original symbolic labels are not asserted to have been recovered.

See [standalone validation log](docs/validation/2026-12-17-standalone.log) and [demo transcript](docs/validation/demo.log).

## Limits

This is original KIM monitor execution with an emulated 6502, not physical KIM-1 qualification. The restored code includes reconstructed fixes/new behavior and is not an exact copy of the lost original working binary. Historical editor navigation, malformed input and other edge cases are not exhaustively qualified. The text buffer was deliberately shortened to fit the 4K packed repair. Stock KIM Uno hardware cannot load the complete tape.
