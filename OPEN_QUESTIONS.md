# Open questions

Anything not verified against a primary source is listed here instead of being guessed in code.

## Access to the specifications (checked 2026-12-28)

| Needed for | Documents | State |
|---|---|---|
| Phase 1 | NVMe Base 2.4, NVM Command Set 1.3 | read; every offset checked against the text |
| Phase 2 | ATA ACS | **not read**: t13.org answered automated downloads with a bot check or 403 |
| Phase 3 | SPC, SBC, SAT | **not read**: t10.org asks for a visitor's details before a download |
| Phase 3 | NVM Express: SCSI Translation Reference 1.5 | read; it names SPC-4 and SBC-3 fields and values, but not byte offsets |

Specification documents are not committed to this repository.

## ATA and SCSI offsets are second-hand

Each ATA and SCSI field was included only if at least two independent public implementations agree on
its position and meaning. The revisions cited in the doc comments are those that the
implementations name. **To do:** someone with the documents should check the doc comments of
`ata/*.blood` and `scsi/*.blood` against ACS-4 Table 55, SPC-4, SBC-3 and SAT-3.

The SMART attribute and threshold tables are vendor specific in every current ATA standard. Their layout
follows SFF-8035i and ATA-3 by way of smartmontools and openSeaChest.

## Where the sources disagree

| Topic | Disagreement | Followed |
|---|---|---|
| NVMe command-specific status 12h | libnvme calls it "maximum namespace sanitize operations exceeded"; Base 2.4 Figure 104 gives that name to 3Ch, and calls 12h a firmware activation status | the specification |
| ATA word 69, extended sector count | smartmontools' own word table and openSeaChest use bit 3; the size calculation in smartmontools tests bit 2 | bit 3 |
| ATA registers in fixed sense data | sg3_utils 2.10 as packaged prints LBA bytes 9 to 11 the other way round from current sg3_utils, the Linux kernel and smartmontools | byte 9 is the lowest |
| ATA erase time words 89 and 90 of FFFFh | openSeaChest treats FFFFh as an invalid word; by the bit layout it would mean "more than 65532 minutes" | not reported |

## Interpretations to confirm

- NVMe total capacity (TNVMCAP) of zero counts as a value only if the controller supports Namespace
  Management. The namespace capacity (NVMCAP) of zero always counts as not reported.
- Standard INQUIRY data whose own length is under 36 bytes, and a B1h page under 60 bytes, are rejected.
  Very old devices may send them.
- A VPD page that is cut short by the buffer is rejected. Sense data that is cut short is decoded as far
  as it goes and marked `truncated`.

## Fields left out

| Field | Reason |
|---|---|
| ATA SMART READ DATA outside the attribute table (self-test status, times, capabilities) | not asked for, and not cross-checked |
| ATA IDENTIFY word 59 bit 11, and the meaning of the major version word 80 | not needed yet; word 59 is kept raw |
| Vendor meaning of SMART raw values | not standard; only a small, marked table of usual names exists |
| NVMe command-specific status codes from 80h up, and the key-value and fabrics codes | the meaning depends on the command |
| NVMe generic status 2Eh | Base 2.4 Figure 103 lists it, but its name did not survive the text extraction; `name()` gives `.None` |
| NVMe command-specific status 29h to 44h except 3Ch | for features outside this library |
| NVMe Power Personality and other new Identify fields | outside the scope of version 0.1 |
| SCSI VPD B1h bytes 6 and 8 to 63 except ZONED, including the "write after erase required" fields | found in only one source |
| READ CAPACITY(16) RC_BASIS and P_I_EXPONENT | not needed yet |
| SCSI support for the SANITIZE and FORMAT UNIT commands | none of the decoded pages reports it, so `DriveFacts` says nothing |
| Media type of NVMe drives | not decoded, so `DriveFacts` says nothing |
| Lock state of NVMe and SCSI drives | it needs a security protocol such as TCG |

## Real captures wanted

No decoder has seen data from a real drive. The maintainer can make captures with the commands below. They only
read. Replace the device names, and keep the files out of the repository until they are redacted.

```sh
nvme id-ctrl /dev/nvme0 -o binary > id-ctrl.bin
nvme id-ns /dev/nvme0n1 -o binary > id-ns.bin
nvme smart-log /dev/nvme0 -o binary > smart.bin
nvme sanitize-log /dev/nvme0 -o binary > sanitize.bin
sg_sat_identify --raw /dev/sda > identify.bin
sg_inq --raw /dev/sda > inquiry.bin
sg_vpd --page=0x83 --raw /dev/sda > vpd83.bin
sg_vpd --page=0xb1 --raw /dev/sda > vpdb1.bin
sg_readcap --16 --raw /dev/sda > readcap16.bin
```

For comparison: the same commands with `-o json` (nvme-cli), `smartctl -x -j`, and sg3_utils without `--raw`.

## To decide

1. **A licence** for this repository. None has been chosen.
