# Design

Everything below exists. The API is pre-alpha and may change.

## Layout

```text
workspace.blood          toolchain pin, the two members
package.blood            library: caps: [], test_caps: [.Fs]
lib.blood                pricolici: DecodeError
counter128.blood         pricolici: Counter128
reported.blood           pricolici: Reported<T>, RawText
nvme/identify.blood      pricolici.nvme: IdentifyController
nvme/namespace.blood     pricolici.nvme: IdentifyNamespace, LbaFormat
nvme/smart.blood         pricolici.nvme: SmartLog
nvme/sanitize.blood      pricolici.nvme: SanitizeStatus
nvme/status.blood        pricolici.nvme: CompletionStatus
ata/identify.blood       pricolici.ata: IdentifyDevice
ata/smart.blood          pricolici.ata: SmartData, SmartThresholds
ata/smart_names.blood    pricolici.ata: heuristic_attribute_name
scsi/inquiry.blood       pricolici.scsi: Inquiry and the VPD pages
scsi/capacity.blood      pricolici.scsi: Capacity16
scsi/sense.blood         pricolici.scsi: Sense, AtaRegisters
facts.blood              pricolici: DriveFacts
conflicts.blood          pricolici: DriveFacts.conflicts
differences.blood        pricolici: DriveFacts.differences
sampling.blood           pricolici: leftover_limit, sample_size
pricolici-dump/          separate member: the command line program
*_tests.blood            tests; the fixture reader is fixture_tests.blood
fixtures/                text fixtures
tools/emulated/          comparison with the reference tools on emulated drives
```

`facts.blood`, `conflicts.blood` and `differences.blood` are the only library files that use more than one
protocol namespace.

## Decoding

Each structure has one entry point, and the caller names the structure because the bytes often do not:

```blood
pub fn IdentifyController.decode(raw: [u8]) -> IdentifyController fails { pricolici.DecodeError }
```

- Trailing bytes are ignored, since transports pad.
- Enumerated fields decode to an enum ending in `Unknown(raw)`. Bit fields also keep their raw integer.
- `Reported<T>` is `Value`, `NotReported` (the field holds the value that means so) or `Unsupported` (the
  device says it lacks the feature). Where a zero is ambiguous, the field stays a plain number and its doc
  comment says so.
- A wrong ATA checksum is a value, not an error: the caller should still see what the drive sent.
- Sense data that is cut short is decoded as far as it goes and marked `truncated`. Other SCSI
  structures must be complete.
- Numbers calculated from device values, such as capacities, use 128-bit products and cannot overflow.

## DriveFacts

```blood
let f = pricolici.DriveFacts.new()
f.add_ata_identify(id)
f.add_scsi_capacity(cap)
```

Each topic is a list with one `Fact` for every structure that covers it: a `Reported<T>` and its `Source`.
So a USB bridge and the drive behind it can disagree in plain sight. An empty list means that no structure
given so far covers the topic. There is no verdict, no preferred source and no recommended erase method.

`f.conflicts()` lists where these claims contradict each other. Each conflict has a `Rule`, whose doc comment
gives the clause that it comes from, and two claims. It is not a verdict:

- A conflict often has a harmless cause. A USB bridge may give its own name, and firmware makers get fields wrong.
- No conflict proves nothing. A drive can be wrong and consistent.
- A value that is not reported, or a blank text, never conflicts.

`before.differences(after)` lists what changed between two looks at a drive. It compares a structure
only if both sides have it. A changed serial number may mean that these are two drives. Neither function says
whether data was erased.

## Sampling

`leftover_limit(total, sampled, one_in)` is a calculation only: the library reads no blocks. A sample without
replacement follows the hypergeometric distribution. The function replaces it by two simpler upper bounds, takes the
better one and rounds up, so the result is never too small. The tests compare it with the exact distribution
for every sample of up to 40 blocks, and for four large drives calculated separately.

## pricolici-dump

It resolves the path, and refuses `/dev`, `/proc`, `/sys` and anything that is not a regular file before it
opens anything. Files over 1 MiB are refused too. Exit status: 0 done, 1 bad input, 2 bad command line.

`--explain` looks each printed value up in the tables of `explain.blood`, which give its bytes or bits, the bits
that decide whether and how it is read, and its name in the specification. The tables repeat what the decoders do, so
a test compares the two: it flips every bit of random structures, and checks that a value changes only
with the bits that the table names, and that every bit named as the value can change it.

## Reference documents

The specifications and vendor manuals are listed in [OPEN_QUESTIONS.md](../OPEN_QUESTIONS.md). None is
copied into this repository.

## Reference sources

Used for facts only; no code is copied. Licences as stated in each project on 2026-12-28.

| Source | Licence |
|---|---|
| libnvme (`src/nvme/types.h`) | LGPL-2.1-or-later |
| Linux `include/linux/nvme.h`, `include/scsi/scsi_proto.h`, `drivers/ata/libata-scsi.c`, `drivers/scsi/*.c` | GPL-2.0; check each file |
| Linux `include/linux/ata.h` | GPL-2.0-or-later |
| smartmontools (`ataidentify.cpp`, `atacmds.*`, `scsiata.cpp`, `drivedb.h`) | GPL-2.0-or-later |
| hdparm (`identify.c`) | "freely distributable", as its header says |
| openSeaChest (`opensea-operations`, `opensea-transport`) | MPL-2.0 |
| sg3_utils | mostly BSD 2-clause; check each file |

libnvme 1.x is in maintenance mode. Development moved to the nvme-cli repository, under `libnvme/`.
