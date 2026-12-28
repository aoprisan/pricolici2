# pricolici

The pricolici is a shapeshifting undead wolf from Romanian folklore; here, one drive in three forms.

A [Blood](https://github.com/anomalyco/blood) library that decodes NVMe, ATA and SCSI/SAT structures:
raw bytes in, typed values out.

**Status: pre-alpha, and no protocol decoder exists yet.** So far there is a shared error type, a
128-bit counter and a test fixture format. The planned API is in [docs/DESIGN.md](docs/DESIGN.md).
Blood itself is pre-alpha too; this repository needs exactly version 0.0.25.

- **No I/O.** The library never opens a device or a file. You supply the bytes.
- **Decode only.** It does not build commands, destructive or otherwise.
- **No compliance claims.** It reports what a drive says. That is not proof of erasure, and nothing here
  is certified against any erasure standard.

## What has been tested

| Part | Synthetic data | Real hardware |
|---|---|---|
| Shared types, fixture reader | yes | not applicable |
| NVMe, ATA, SCSI/SAT decoders | not written | not written |

## Development

With Blood 0.0.25, Clang 16 or later and [just](https://github.com/casey/just):

```sh
just all
```

The rules for contributors are in [CLAUDE.md](CLAUDE.md).
