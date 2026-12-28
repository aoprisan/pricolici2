# Design proposal

Status: **proposed, waiting for review.** Only the parts marked "done" exist. Names and signatures may
change; no offset appears here because none has been checked against a specification yet.

## Layout

```text
package.blood            pin, caps: [], test_caps: [.Fs]             done
lib.blood                pricolici: DecodeError                      done
counter128.blood         pricolici: Counter128                       done
reported.blood           pricolici: Reported<T>, RawText             Phase 1
nvme/identify.blood      pricolici.nvme: controller and namespace    Phase 1
nvme/smart.blood         pricolici.nvme: SMART / Health log          Phase 1
nvme/sanitize.blood      pricolici.nvme: Sanitize Status log         Phase 1
nvme/status.blood        pricolici.nvme: completion status           Phase 1
ata/identify.blood       pricolici.ata: IDENTIFY DEVICE              Phase 2
ata/smart.blood          pricolici.ata: attributes and thresholds    Phase 2
ata/smart_names.blood    pricolici.ata: optional heuristic names     Phase 2
scsi/inquiry.blood       pricolici.scsi: INQUIRY and VPD pages       Phase 3
scsi/capacity.blood      pricolici.scsi: READ CAPACITY(16)           Phase 3
scsi/sense.blood         pricolici.scsi: sense, ATA Status Return    Phase 3
facts.blood              pricolici: DriveFacts                       Phase 4
pricolici-dump/          separate workspace member                   Phase 5
*_tests.blood            beside each file
fixtures/                text fixtures; the reader is test code      done
```

## Shared types

```blood
// done
pub enum DecodeError {
    Short { need: u64, got: u64 }
    Mismatch { at: u64, want: u64, got: u64 }
    BadLength { at: u64, declared: u64 }
}
pub struct Counter128 { pub lo: u64, pub hi: u64 }
pub fn Counter128.read_le(mut r: std.bytes.Reader) -> Option<Counter128>
pub fn Counter128.to_u64_checked(c: Counter128) -> u64 fails { std.Overflow }
// "$counter" shows decimal

// proposed
pub enum Reported<T> {
    Value(T)       // the device gave a value; it may be zero
    NotReported    // the field exists, but holds the spec's "not reported" value
    Unsupported    // the device says it lacks the feature or the field
}
pub struct RawText { pub raw: Vec<u8> }   // identity strings, kept byte for byte
pub fn RawText.text(t: RawText) -> Option<str>   // trimmed; .None if not printable ASCII
```

`NotReported` is used only where the spec defines such a value. Where a zero is ambiguous, the field
stays a plain number and its doc comment says so.

## Decoding

Each structure has one entry point, and the caller names the structure because the bytes often do not:

```blood
pub fn IdentifyController.decode(raw: [u8]) -> IdentifyController fails { pricolici.DecodeError }
```

- Trailing bytes are ignored, since transports pad.
- Enumerated fields decode to an enum ending in `Unknown(raw)`. Bit fields also keep their raw integer.
- A wrong ATA checksum is a value (`Checksum.Absent`, `.Valid`, `.Invalid`), not an error: the caller
  should still see what the drive sent.
- SCSI data shortened by the allocation length is normal, so those decoders report what arrived and
  whether it was cut short.

## Phase 1 API

```blood
namespace pricolici.nvme
IdentifyController.decode    // model, serial, firmware, capacity, sanitize/format/crypto-erase bits
IdentifyNamespace.decode     // sizes, LBA formats, format in use
SmartLog.decode              // Counter128 counters, temperatures, critical-warning bits
SanitizeStatus.decode        // state, progress, estimated times
CompletionStatus.from_raw    // status code type, code, do-not-retry, more

pub enum SanitizeState {
    NeverSanitized
    Completed
    InProgress
    Failed
    CompletedUnexpectedDeallocation
    Unknown(u8)
}
```

The list of sanitize states will follow the chosen spec revision, one case for each status it defines.

## Phases 2 to 4

- `pricolici.ata`: `IdentifyDevice.decode`, `SmartData.decode`, `SmartThresholds.decode`. Attribute raw
  values stay as bytes. `heuristic_name(id)` is separate, and no decoder calls it.
- `pricolici.scsi`: `Inquiry.decode`, `VpdPage.decode`, `Capacity16.decode`, `Sense.decode`.
- `pricolici.DriveFacts`: `from_nvme`, `from_ata`, `from_scsi`. Each field is a `Fact<T>`: a
  `Reported<T>` and the `Source` structure it came from. It holds no advice.

## Reference sources

Used for facts only; no code is copied. Licences as stated in each project on 2026-12-28.

| Source | Licence |
|---|---|
| libnvme (`src/nvme/types.h`) | LGPL-2.1-or-later |
| Linux `include/linux/nvme.h`, `include/scsi/scsi_proto.h` | GPL-2.0 |
| Linux `include/linux/ata.h` | GPL-2.0-or-later |
| smartmontools (`src/ataidentify.cpp`) | GPL-2.0-or-later |
| sg3_utils | mostly BSD 2-clause; check each file |

libnvme 1.x is in maintenance mode. Development moved to the nvme-cli repository, under `libnvme/`.
