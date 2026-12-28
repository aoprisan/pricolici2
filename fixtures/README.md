# Fixtures

Each fixture is a text file, so a diff shows exactly which bytes changed and where they came from.
`fixture_tests.blood` reads them. See `format/example.hex`.

```text
pricolici-fixture 1
kind: synthetic
structure: format example
source: written by hand to show the file format
redacted: none
size: 8

# A comment
0000: de ad
0006: be ef
```

- The first line and the five headers are required, in this order. No value may be empty.
- `kind` is `synthetic` (built by hand from a spec), `emulated` (read from a drive that QEMU emulates) or
  `capture` (read from a real drive). Only the last kind says anything about real hardware.
- `structure` names what the bytes are.
- `source` is the spec and revision for a synthetic fixture. For the other two, it is the drive model, the
  tool and its version, and the command.
- `redacted` lists what was replaced, and any checksum recomputed because of it, or says `none`.
- `size` is the decimal length in bytes, at most 1 MiB.
- Data rows are `offset: bytes`, both in hexadecimal. Offsets only go up and rows cannot overlap.
- Bytes left out of a synthetic fixture are zero. The other kinds must list every byte, so that filler can
  never pass for real data.

Redact serials, WWNs, EUI-64 and NGUIDs before a capture is committed.
