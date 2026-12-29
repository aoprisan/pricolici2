# pricolici

A Blood library of pure storage-protocol codecs: NVMe, ATA and SCSI/SAT. Raw bytes in, typed
values out. It is the base for later drive diagnostics and erasure verification tools.

## Hard rules

- The library does no I/O: no device access, ioctl, FFI, `std.Unsafe` or host capabilities. The only
  exception is the separate `pricolici-dump` program, which reads saved files and refuses devices.
- Decode and inspect only. Never write encoders for destructive commands (NVMe Format/Sanitize, ATA
  Security Erase/Sanitize, SCSI SANITIZE/FORMAT UNIT, TCG revert), not even as examples.
- Never open anything under `/dev`. If a real capture is needed, give the maintainer the command to run.
- Device bytes are untrusted. Short or malformed input returns a typed error, never a trap.
- Reserved or unknown values are preserved (`.Unknown(raw)`), never guessed.
- "Not reported", "zero" and "unsupported" stay distinct.
- Report facts only: no recommended erase method, no claim of erasure compliance or certification.

## Toolchain

- Blood 0.0.26, pinned in `workspace.blood`. 0.0.26 refuses `toolchain` in a member package.
- The language is pre-alpha: do not trust memory for syntax or `std` names. Read `share/skill/SKILL.md`
  in the installed toolchain, then `blood guide language`, `bytes`, `testing` and `packages`.
- Look a signature up before calling it: `blood map --sig 'std.bytes.Reader*'`.
- Done means `just all`, which runs `blood check --all-errors`, `blood test`, `blood lint` and the
  purity check. Report the real summary lines.
- Run tests from the repository root; fixture paths are relative to it.

## Spec discipline

- Sources: NVMe Base and NVM Command Set specs, ATA ACS, SCSI SPC/SBC, SAT.
- Cross-check offsets against public headers in nvme-cli/libnvme, the Linux kernel and smartmontools.
  Use them for facts only. Do not copy code. Licences are listed in `docs/DESIGN.md`.
- Every decoded field has a doc comment with spec name, revision and byte or word offset.
- An offset that cannot be verified is left out and listed in `OPEN_QUESTIONS.md`, never filled in
  from memory.

## Code conventions

- One namespace per protocol: `pricolici.nvme`, `pricolici.ata`, `pricolici.scsi`. Shared types are in
  `pricolici`. No protocol namespace depends on another.
- Entry points look like `T.decode(raw: [u8]) -> T fails { pricolici.DecodeError }`.
- Check a length before indexing, or read with `std.bytes.Reader`, whose methods return `Option`.
- Integer arithmetic traps on overflow. Bound device values before calculating with them.
- Tests go in `*_tests.blood`; the purity check skips those files.

## Tests

- Fixtures use the text format in `fixtures/README.md` and say whether they are synthetic, emulated or captured.
  Never present a synthetic fixture as real.
- Redact serials, WWNs, EUI-64 and NGUIDs before committing, and recompute the ATA checksum if redaction
  changes it.
- Every decoder has a property test over arbitrary bytes at every length from 0 to full size.
- Every multi-byte field has a boundary test using distinct byte values, so endianness mistakes show.
- `tools/emulated` compares the decoders with the reference tools on drives that QEMU emulates.
- Real captures are compared with `nvme-cli -o json`, `smartctl -j` and `sg3_utils` output.

## Phases

All are done: 0 scaffold, 1 NVMe, 2 ATA, 3 SCSI/SAT, 4 `DriveFacts`, 5 `pricolici-dump`. Added since: emulated
drives, conflicts and differences, `--explain`, sampling. A new or moved field also needs its line in
`pricolici-dump/explain.blood`. The layout and API are in `docs/DESIGN.md`. Next: real captures, and the
checks listed in `OPEN_QUESTIONS.md`.
