# Emulated drives

Boots a small Linux in QEMU with nine emulated drives, reads their structures with nvme-cli, smartctl, hdparm
and sg3_utils, and compares every value with what `pricolici-dump` prints. The bytes come from QEMU and from the
SAT layer of Linux, so they do not share the assumptions of the hand-made fixtures.

**This is not a test on real hardware.** QEMU's drives have no Security, Sanitize or HPA, report no
health problems and follow the standards more closely than real drives do.

```sh
sudo apt-get install qemu-system-x86 busybox-static cpio zstd nvme-cli smartmontools hdparm sg3-utils
blood build pricolici_dump.main -o pricolici-dump.out
tools/emulated/build.sh /tmp/emulated      # once
tools/emulated/run.sh /tmp/emulated        # about 20 seconds
python3 tools/emulated/compare.py ./pricolici-dump.out /tmp/emulated/out
```

It needs an Ubuntu 24.04 x86-64 host. The drives are files that `run.sh` creates in the work directory. No device
of the host is opened, not even `/dev/kvm`; the `/dev` names in `guest-init.sh` exist only inside the guest.

`fixture.py` turns a captured structure into a text fixture. Those in `fixtures/emulated` were made so.
