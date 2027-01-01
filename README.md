# pricolici

The pricolici is a shapeshifting undead wolf from Romanian folklore; here, one drive in three forms.

A [Blood](https://github.com/anomalyco/blood) library that decodes NVMe, ATA and SCSI/SAT structures:
raw bytes in, typed values out.

**Status: pre-alpha, and not yet tested on data from a real drive.** Blood itself is pre-alpha too; this
repository needs exactly version 0.0.30.

- **No I/O.** The library never opens a device or a file. You supply the bytes. The separate program
  `pricolici-dump` reads saved files, and refuses devices.
- **Decode only.** It does not build commands, destructive or otherwise.
- **No compliance claims.** It reports what a drive says. That is not proof of erasure, and nothing here
  is certified against any erasure standard.

## What it decodes

| Namespace | Structures |
|---|---|
| `pricolici.nvme` | Identify Controller, Identify Namespace, SMART / Health log, Sanitize Status log, completion status |
| `pricolici.ata` | IDENTIFY DEVICE, SMART attributes, thresholds, self-test status and capabilities |
| `pricolici.scsi` | standard INQUIRY, VPD pages 00h, 80h, 83h and B1h, READ CAPACITY(16), fixed and descriptor sense data with the ATA registers |
| `pricolici` | `DriveFacts`: what all of these say about one drive, each value with its source; where these claims contradict each other; what changed between two looks |
| `pricolici` | `leftover_limit`, `sample_size`: how much leftover data a random sample of blocks can miss |

```blood
let id = pricolici.ata.IdentifyDevice.decode(raw)?
match id.security {
    .Value(s) => "locked: ${s.locked}, frozen: ${s.frozen}"
    .Unsupported => "no Security feature set"
    .NotReported => "the drive does not say"
}
```

Short or malformed input gives a `pricolici.DecodeError`. Reserved values are kept as `Unknown(raw)`.

## What has been tested

| Part | Synthetic data | Drives emulated by QEMU | Real hardware |
|---|---|---|---|
| NVMe decoders | yes; offsets checked against the specification text and libnvme | yes; Identify and SMART compared with nvme-cli | **no** |
| ATA decoders | yes; IDENTIFY compared by hand with `hdparm --Istdin` | yes; compared with smartctl and hdparm | **no** |
| SCSI/SAT decoders | yes; all but READ CAPACITY compared by hand with sg3_utils | yes; compared with sg3_utils | **no** |
| `DriveFacts`, conflicts and differences | yes | partly | **no** |
| `pricolici-dump` | yes; the tables of `--explain` are compared with the decoders bit by bit | yes | **no** |

[`tools/emulated`](tools/emulated/README.md) makes that comparison: more than 400 values from nine emulated drives.
Emulated drives have no Security or Sanitize feature, so those parts are tested on synthetic data only.

The SCSI offsets were checked against a public draft of SPC-3, T10 proposals and a Seagate manual. The
ATA IDENTIFY offsets were checked against a public working draft of ACS-3 (2013), not the final standard or
ACS-4. The SMART tables are vendor specific and follow public implementations and a Western Digital manual.
[OPEN_QUESTIONS.md](OPEN_QUESTIONS.md) has the details.

## pricolici-dump

```sh
blood build pricolici_dump.main -o pricolici-dump.out
./pricolici-dump.out ata-identify identify.bin
./pricolici-dump.out --json facts nvme-id-ctrl=ctrl.bin nvme-id-ns=ns.bin nvme-smart=smart.bin
```

`facts` also lists contradictions, such as a serial number that differs between the drive and its USB adapter.
`--explain` shows where each value comes from:

```text
$ ./pricolici-dump.out --explain ata-identify identify.bin
security.erase_time: 582 min
    time for a normal erase, units of 2 minutes; word 89 = 8123h
```

`compare` lists what changed between two sets of files:

```sh
./pricolici-dump.out compare ata-identify=before.bin -- ata-identify=after.bin
```

`sample` answers this: of so many blocks, some were read at random and held no leftover data, so how many could
still hold some? Here, for a 1 TB drive with 10,000 blocks read:

```text
$ ./pricolici-dump.out sample 1953525168 10000
structure: sample
blocks: 1953525168
read_at_random: 10000
one_in: 20
fewer_than_blocks: 585137
assumes: every block was equally likely to be read, and the drive returned what is on its media
leaves_out: spare area, retired blocks and other places without an address
```

`one_in: 20` is 95 % confidence. An SSD stores data in more places than it has addresses for; this
says nothing about those.

None of these says whether data was erased.

It prints text, or one line of JSON. `--help` lists the types. In JSON:

- a field that a drive may leave out is an object: `{"state":"reported","value":…}`,
  `{"state":"not_reported"}` or `{"state":"unsupported"}`;
- integers wider than 32 bits are strings, because many JSON readers round them.

## Development

With Blood 0.0.30, Clang 16 or later (18 on arm64) and [just](https://github.com/casey/just):

```sh
just all
```

The rules for contributors are in [CLAUDE.md](CLAUDE.md).

## Licence

[MIT](LICENSE).
