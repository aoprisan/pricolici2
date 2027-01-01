# Open questions

Anything not verified against a primary source is listed here instead of being guessed in code.

## Access to the specifications (checked 2026-12-28)

| Needed for | Documents | State |
|---|---|---|
| Phase 1 | NVMe Base 2.4, NVM Command Set 1.3 | read; every offset checked against the text |
| Phase 2 | [ACS-3 working draft](https://people.freebsd.org/~imp/asiabsdcon2015/works/d2161r5-ATAATAPI_Command_Set_-_3.pdf), T13/2161-D Revision 5 (2013-10-28) | read: IDENTIFY DEVICE and IDENTIFY PACKET DEVICE, the log pages they copy, SMART READ DATA |
| Phase 2 | [WD Ultrastar DC HC550 SATA specification](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/product-manual-ultrastar-dc-hc550-sata-oem-spec.pdf), Revision 1.7 | read: IDENTIFY DEVICE words, SMART attribute and threshold tables |
| Phase 2 | ACS-3 as published, ACS-4 and later | **not read**: t13.org needs an account |
| Phase 3 | SPC-3, draft ISO/IEC 14776-453 (T10/08-309r0) | read: INQUIRY, VPD pages 00h, 80h and 83h, both sense formats |
| Phase 3 | T10/07-472r0, T10/08-356r5, T10/08-344r2 | read: proposals for VPD page B1h, READ CAPACITY(16) and the SAT sense data |
| Phase 3 | Seagate SCSI Commands Reference Manual, 100293068 Rev. L | read: a vendor document that follows SPC-6 and SBC-4 |
| Phase 2 | Seagate product manuals 100817550 Rev. M and 210048100 Rev. E | read: IDENTIFY DEVICE word lists |
| Phase 3 | SPC-4, SBC-3, SAT-3 and later | **not read**: t10.org asks for a visitor's details before a download |
| Phase 3 | NVM Express: SCSI Translation Reference 1.5 | read; it names SPC-4 and SBC-3 fields and values, but not byte offsets |

Specification documents are not committed to this repository.

## ATA offsets are checked against a draft

All IDENTIFY DEVICE fields match ACS-3 Revision 5, a working draft. Three things rest on other sources: the
CompactFlash signature 848Ah (implementations only), and the Host Protected Area and Device Configuration
Overlay bits, which ACS-3 only calls obsolete (implementations and the HC550 specification).
**To do:** compare with the published ACS-3 and with ACS-4, whose changes since the draft are not known here.

## SCSI fields still without a T10 document

The SCSI offsets were first taken from at least two agreeing implementations, and then found in the documents above. These rest on
Seagate's manual or on implementations alone: the ZONED field of page B1h, sense key Fh, designator types 9h
and Ah, and sense code 00h/1Dh. The proposals may differ from the final SBC-3 and SAT-3.

The SMART attribute and threshold tables are vendor specific in every current ATA standard. Their layout
follows SFF-8035i and ATA-3 by way of smartmontools and openSeaChest. The HC550 specification agrees, but it
calls the bytes after the normalized value, including `worst` and the raw value, vendor specific.

## Where the sources disagree

| Topic | Disagreement | Followed |
|---|---|---|
| NVMe command-specific status 12h | libnvme calls it "maximum namespace sanitize operations exceeded"; Base 2.4 Figure 104 gives that name to 3Ch, and calls 12h a firmware activation status | the specification |
| ATA word 69, extended sector count | smartmontools' own word table and openSeaChest use bit 3; the size calculation in smartmontools tests bit 2; Seagate's manual says bit 3 | bit 3 |
| ATA registers in fixed sense data | T10/08-344r2 Table 111 (2008) puts the highest LBA byte at 9 and the lowest at 11, and sg3_utils 2.10 as packaged prints them so; current sg3_utils, Linux 6.12 and smartmontools do the opposite, and an emulated drive behind Linux 6.8 returned the log address it was asked for in byte 9 | byte 9 is the lowest |
| ATA erase time words 89 and 90 of FFFFh | openSeaChest treats FFFFh as an invalid word; ACS-3 Tables A.41 and A.43 define it as more than 65532 minutes | the specification |

## Interpretations to confirm

- An ATA response counts as incomplete if word 0 bit 2 or word 2 says so. ACS-3 says that both words are
  always valid, but not what applies if they disagree.
- If word 83 is not marked as valid, a clear "supported" bit in words 49, 59, 69 or 128 counts as not reported. The
  standard says so only for words 82 and 83. A drive or bridge that answers with zeros is the case in mind.
- Words 59, 69, 128 and 169 of FFFFh count as not reported. ACS-3 defines no such value for them.
- NVMe total capacity (TNVMCAP) of zero counts as a value only if the controller supports Namespace
  Management. The namespace capacity (NVMCAP) of zero always counts as not reported.
- Linux 6.9 wrote the ATA registers of fixed sense data 5 to 8 bytes too late; Linux 6.12 does not. The
  decoder follows the standard layout, so fixed sense data captured under such a kernel is misleading.
- Standard INQUIRY data whose own length is under 36 bytes, and a B1h page under 60 bytes, are rejected.
  Very old devices may send them.
- READ CAPACITY(16) data may end after byte 15. The rest is reserved, and Linux 6.8 leaves it out for ATA drives.
- `SpareWarningDiffers` takes the NVMe spare warning bit to be set exactly while the spare is below its threshold. A
  controller that keeps the bit set after a recovery would be listed as a conflict.
- `NamespaceLargerThanDrive` compares NCAP times the block size, without metadata, with TNVMCAP.
- A VPD page that is cut short by the buffer is rejected. Sense data that is cut short is decoded as far
  as it goes and marked `truncated`.

## Fields left out

| Field | Reason |
|---|---|
| ATA SMART READ DATA bytes 364 to 366 and 371 | vendor specific in ACS-3; older standards kept the off-line collection time there |
| ATA IDENTIFY word 59 bit 11, and the meaning of the major version word 80 | not needed yet; word 59 is kept raw |
| Vendor meaning of SMART raw values | not standard; only a small, marked table of usual names exists |
| NVMe command-specific status codes from 80h up, and the key-value and fabrics codes | the meaning depends on the command |
| NVMe generic status 2Eh | Base 2.4 Figure 103 lists it, but its name did not survive the text extraction; `name()` gives `.None` |
| NVMe command-specific status 29h to 44h except 3Ch | for features outside this library |
| NVMe Power Personality and other new Identify fields | outside the scope of version 0.1 |
| SCSI VPD B1h bytes 6 and 8 to 63 except ZONED, including the "write after erase required" fields | found in only one source |
| READ CAPACITY(16) RC_BASIS and P_I_EXPONENT | not needed yet; without RC_BASIS, the capacity of a host-managed zoned device may be only part of it |
| SCSI support for the SANITIZE and FORMAT UNIT commands | none of the decoded pages reports it, so `DriveFacts` says nothing |
| Media type of NVMe drives | not decoded, so `DriveFacts` says nothing |
| Lock state of NVMe and SCSI drives | it needs a security protocol such as TCG |

## Real captures wanted

No decoder has seen data from a real drive, only from drives that QEMU emulates. The maintainer can make captures with the commands below. They only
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
