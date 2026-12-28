#!/bin/sh
# Runs as init inside the virtual machine, never on the host. Every /dev name below is one of
# the emulated drives that run.sh creates. It only reads from them, except for a few writes
# to the first NVMe drive, so that its counters are not zero.
export PATH=/bin HOME=/tmp
mount -t proc none /proc
mount -t sysfs none /sys
mount -t devtmpfs none /dev
for m in $(cat /modules/order); do insmod "/modules/$m.ko"; done
sleep 5
cd /out || poweroff -f
uname -r > kernel.txt

# Linux numbers the drives in the order in which they answer, so files are named after serials.
for c in /sys/class/nvme/nvme*; do
    read -r serial < "$c/serial"
    if [ "$serial" = EMULATED-NVME-0 ]; then
        dd if=/dev/zero of="/dev/${c##*/}n1" bs=1024k count=3 conv=fsync 2>/dev/null
        dd if="/dev/${c##*/}n1" of=/dev/null bs=1024k count=5 2>/dev/null
    fi
done

nvme_drive() {
    d=/dev/$1
    read -r serial < "/sys/class/nvme/$1/serial"
    o=nvme${serial##*-}
    for page in id-ctrl smart-log; do
        nvme $page "$d" -o binary > "$o-$page.bin"
        nvme $page "$d" -o json > "$o-$page.json"
    done
    nvme id-ns "${d}n1" -o binary > "$o-id-ns.bin"
    nvme id-ns "${d}n1" -o json > "$o-id-ns.json"
}

scsi_drive() {
    d=/dev/$1
    n=$(sg_inq "$d" | sed -n 's/^ Unit serial number: \(EMULATED-\)\?\([A-Z0-9]*\)-\?\([0-9]*\).*/\2\3/p')
    case $1 in sr*) n=CD0 ;; esac
    sg_inq --raw "$d" > "$n-inquiry.bin"
    sg_inq "$d" > "$n-inquiry.txt"
    for page in 0x00 0x80 0x83 0xb1; do
        sg_vpd --raw --page=$page "$d" > "$n-vpd-$page.bin"
        sg_vpd --page=$page "$d" > "$n-vpd-$page.txt"
    done
    sg_readcap --16 --raw "$d" > "$n-capacity.bin"
    sg_readcap --16 "$d" > "$n-capacity.txt"
    hdparm -I "$d" > "$n-hdparm.txt"
    smartctl -x -j "$d" > "$n-smartctl.json"
    # A CD drive has to be asked with IDENTIFY PACKET DEVICE. It answers IDENTIFY DEVICE with zeros.
    sg_sat_identify --raw "$d" > "$n-identify.bin"
    case $n in CD*)
        mv "$n-identify.bin" "$n-blank-identify.bin"
        sg_sat_identify --packet --raw "$d" > "$n-identify.bin"
        return ;;
    esac
    # ATA PASS-THROUGH(16): SMART READ DATA (D0h) and SMART READ THRESHOLDS (D1h), both reads.
    sg_raw -r 512 -o "$n-smart.bin" "$d" 85 08 0e 00 d0 00 01 00 00 00 4f 00 c2 00 b0 00
    sg_raw -r 512 -o "$n-thresholds.bin" "$d" 85 08 0e 00 d1 00 01 00 00 00 4f 00 c2 00 b0 00
    # Sense data: SMART RETURN STATUS with CK_COND set, a read past the end, and an ATA
    # command that the drive refuses (READ LOG EXT of a log that does not exist).
    sg_raw -vvv "$d" 85 06 2c 00 da 00 00 00 00 00 4f 00 c2 00 b0 00 > "$n-sense-status.txt" 2>&1
    sg_raw -vvv -r 512 "$d" 88 00 00 ff ff ff ff ff ff 00 00 00 00 01 00 00 > "$n-sense-range.txt" 2>&1
    sg_raw -vvv -r 512 "$d" 85 09 2e 00 00 00 01 00 fe 00 00 00 00 40 2f 00 > "$n-sense-abort.txt" 2>&1
}

{
    for c in /sys/class/nvme/nvme*; do nvme_drive "${c##*/}" & done
    for p in /sys/block/sd* /sys/block/sr*; do [ -e "$p" ] && scsi_drive "${p##*/}" & done
    wait
} 2> /tmp/errors.txt
tar cf /tmp/out.tar .
dd if=/tmp/out.tar of=/dev/vda bs=64k 2>/dev/null
sync
echo GUEST-DONE
poweroff -f
