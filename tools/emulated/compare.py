#!/usr/bin/env python3
"""Compares pricolici-dump with nvme-cli, smartctl, hdparm and sg3_utils on the captures of run.sh.

usage: compare.py DUMP_PROGRAM OUT_DIRECTORY

Each check names the field, what pricolici says and what the reference tool says. Where the tools print
zero for "not reported", the expected value is None: that is this library's reading, and
the comment at the check says why.
"""
import json
import pathlib
import re
import subprocess
import sys

DUMP, OUT = sys.argv[1], pathlib.Path(sys.argv[2])
passed, failed, used = 0, [], set()


def check(where, got, want):
    global passed
    if got == want and type(got) is type(want):
        passed += 1
    else:
        failed.append(f"{where}: pricolici {got!r}, reference {want!r}")


def dump(kind, name):
    path = OUT / name
    if not path.exists() or path.stat().st_size == 0:
        return None
    used.add(name)
    run = subprocess.run([DUMP, "--json", kind, str(path)], capture_output=True, text=True, timeout=10)
    if run.returncode:
        failed.append(f"{name}: {run.stderr.strip()}")
        return None
    return plain(json.loads(run.stdout))


def plain(v):
    """Values without their state, wide integers as int, and None where there is no value."""
    if isinstance(v, dict):
        if set(v) <= {"state", "value"} and "state" in v:
            return plain(v["value"]) if v["state"] == "reported" else None
        return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [plain(x) for x in v]
    if isinstance(v, str) and (re.fullmatch(r"0x[0-9a-f]+", v)):
        return int(v, 16)
    if isinstance(v, str) and re.fullmatch(r"[0-9]+", v):
        return int(v)
    return v


def text(name):
    return (OUT / name).read_text(errors="replace")


def field(pattern, body, convert=str.strip):
    m = re.search(pattern, body, re.M)
    return convert(m.group(1)) if m else None


def number(s):
    return int(s, 0)


def nonzero(n):
    return n or None


def nvme(d):
    c, ref = dump("nvme-id-ctrl", f"{d}-id-ctrl.bin"), json.loads(text(f"{d}-id-ctrl.json"))
    for ours, theirs in {"vendor_id": "vid", "subsystem_vendor_id": "ssvid", "controller_id": "cntlid",
                         "admin_commands": "oacs", "namespaces": "nn"}.items():
        check(f"{d} {ours}", c[ours], ref[theirs])
    for ours, theirs in {"serial": "sn", "model": "mn", "firmware": "fr"}.items():
        check(f"{d} {ours}", c[ours], ref[theirs].strip())
    v = ref["ver"]
    check(f"{d} version", c["version"], f"{v >> 16}.{v >> 8 & 255}.{v & 255}")
    check(f"{d} controller type", c["controller_type"], {1: "io", 2: "discovery", 3: "administrative"}[ref["cntrltype"]])
    # Zero means that the threshold is not reported.
    check(f"{d} wctemp", c["warning_temperature_kelvin"], nonzero(ref["wctemp"]))
    check(f"{d} cctemp", c["critical_temperature_kelvin"], nonzero(ref["cctemp"]))
    check(f"{d} namespace management", c["namespace_management"], bool(ref["oacs"] & 8))
    # Zero is kept as a value when the controller supports Namespace Management.
    keep = (lambda n: n) if ref["oacs"] & 8 else nonzero
    check(f"{d} tnvmcap", c["total_capacity_bytes"], keep(ref["tnvmcap"]))
    check(f"{d} unvmcap", c["unallocated_capacity_bytes"], keep(ref["unvmcap"]))
    check(f"{d} sanicap", (c["sanitize"] or {}).get("raw", 0), ref["sanicap"])
    check(f"{d} fna", (c["format"] or {}).get("raw", 0), ref["fna"])

    n, ref = dump("nvme-id-ns", f"{d}-id-ns.bin"), json.loads(text(f"{d}-id-ns.json"))
    for ours, theirs in {"size_blocks": "nsze", "capacity_blocks": "ncap", "used_blocks": "nuse"}.items():
        check(f"{d} {ours}", n[ours], ref[theirs])
    check(f"{d} flbas", n["format_index"], ref["flbas"] & 15)
    check(f"{d} metadata extended", n["metadata_extended"], bool(ref["flbas"] & 16))
    check(f"{d} thin", n["thin_provisioning"], bool(ref["nsfeat"] & 1))
    check(f"{d} dps", n["protection"], ["none", "type1", "type2", "type3"][ref["dps"] & 7])
    check(f"{d} dlfeat", n["deallocated_read"], ["not_reported", "zeros", "ones"][ref["dlfeat"] & 7])
    check(f"{d} nvmcap", n["allocated_bytes"], nonzero(ref["nvmcap"]))
    zero = lambda s: None if set(s) == {"0"} else s
    for key in ("nguid", "eui64"):
        ours = n[key]
        check(f"{d} {key}", str(ours) if ours is not None else None, zero(ref[key]))
    formats = [{"ms": f["metadata_bytes"], "ds": f["data_shift"], "rp": ["best", "better", "good", "degraded"].index(f["performance"])} for f in n["formats"]]
    check(f"{d} formats", formats, ref["lbafs"])
    check(f"{d} size", n["size_bytes"], ref["nsze"] << ref["lbafs"][ref["flbas"] & 15]["ds"])

    s, ref = dump("nvme-smart", f"{d}-smart-log.bin"), json.loads(text(f"{d}-smart-log.json"))
    check(f"{d} critical warning", s["critical_warning"]["raw"], ref["critical_warning"])
    for ours, theirs in {"temperature_kelvin": "temperature", "available_spare_percent": "avail_spare",
                         "spare_threshold_percent": "spare_thresh", "percentage_used": "percent_used",
                         "host_reads": "host_read_commands", "host_writes": "host_write_commands",
                         "busy_minutes": "controller_busy_time", "power_cycles": "power_cycles",
                         "power_on_hours": "power_on_hours", "unexpected_power_losses": "unsafe_shutdowns",
                         "media_errors": "media_errors", "error_log_entries": "num_err_log_entries",
                         "warning_temperature_minutes": "warning_temp_time",
                         "critical_temperature_minutes": "critical_comp_time",
                         "thermal_1_transitions": "thm_temp1_trans_count",
                         "thermal_2_transitions": "thm_temp2_trans_count"}.items():
        check(f"{d} smart {ours}", s[ours], ref[theirs])
    # Zero means not reported for the two data unit counters.
    check(f"{d} smart units read", s["data_units_read"], nonzero(ref["data_units_read"]))
    check(f"{d} smart units written", s["data_units_written"], nonzero(ref["data_units_written"]))


def ata(d):
    i = dump("ata-identify", f"{d}-identify.bin")
    if i is None:
        return
    hd, sm = text(f"{d}-hdparm.txt"), json.loads(text(f"{d}-smartctl.json"))
    if d.startswith("CD"):
        # hdparm reads this drive with the wrong command, and smartctl takes it for a SCSI device.
        check(f"{d} kind", i["kind"], "atapi")
        check(f"{d} model", i["model"], sm["scsi_model_name"].replace("QEMU ", "", 1) if "scsi_model_name" in sm else "QEMU DVD-ROM")
        return
    check(f"{d} kind", i["kind"], "ata")
    check(f"{d} model", i["model"], sm["model_name"])
    check(f"{d} serial", str(i["serial"]), sm["serial_number"])
    check(f"{d} firmware", i["firmware"], sm["firmware_version"])
    check(f"{d} hdparm model", i["model"], field(r"Model Number:(.*)", hd))
    check(f"{d} sectors", max(i["sectors_28"], i["sectors_48"]), sm["user_capacity"]["blocks"])
    check(f"{d} size", i["size_bytes"], sm["user_capacity"]["bytes"])
    check(f"{d} hdparm LBA28", i["sectors_28"], field(r"LBA +user addressable sectors: +(\d+)", hd, int))
    check(f"{d} hdparm LBA48", i["sectors_48"], field(r"LBA48 +user addressable sectors: +(\d+)", hd, int))
    check(f"{d} logical sector", i["logical_sector_bytes"], sm["logical_block_size"])
    check(f"{d} physical sector", i["physical_sector_bytes"], sm["physical_block_size"])
    want = sm.get("rotation_rate")
    check(f"{d} rotation", i["rotation"], {None: "not_reported", 0: "non_rotating"}.get(want, f"rpm({want})"))
    check(f"{d} trim", i["trim"], sm["trim"]["supported"])
    check(f"{d} SMART", i["smart"], "enabled" if sm["smart_support"]["enabled"] else "disabled")
    w = sm.get("wwn")
    check(f"{d} WWN", i["world_wide_name"], w and w["naa"] << 60 | w["oui"] << 36 | w["id"])
    check(f"{d} hdparm WWN", i["world_wide_name"], field(r"WWN Device Identifier: (\w+)", hd, lambda s: int(s, 16)))
    check(f"{d} security", i["security"] is not None, "Security:" in hd)
    check(f"{d} checksum", i["checksum"], "not_reported" if "Integrity word not set" in hd else "valid")

    a, t = dump("ata-smart", f"{d}-smart.bin"), dump("ata-thresholds", f"{d}-thresholds.bin")
    ref = sm["ata_smart_attributes"]
    check(f"{d} SMART revision", a["revision"], ref["revision"])
    limits = {x["id"]: x["threshold"] for x in t["thresholds"]}
    rows = [(x["id"], x["current"], x["worst"], limits[x["id"]], x["flags"], x["prefailure"], x["online"]) for x in a["attributes"]]
    check(f"{d} attributes", rows, [(x["id"], x["value"], x["worst"], x["thresh"], x["flags"]["value"],
                                     x["flags"]["prefailure"], x["flags"]["updated_online"]) for x in ref["table"]])
    raw = {x["id"]: x["raw_u48"] for x in a["attributes"]}
    check(f"{d} raw values", raw, {x["id"]: x["raw"]["value"] for x in ref["table"]})
    more, can = sm["ata_smart_data"], sm["ata_smart_data"]["capabilities"]
    check(f"{d} offline status", a["offline_status"], {"was completed without error": "completed", "was never started": "never_started"}[more["offline_data_collection"]["status"]["string"]])
    check(f"{d} self-test status", a["self_test"], {"completed without error": "no_error_or_no_status"}[more["self_test"]["status"]["string"]])
    for kind in ("short", "extended", "conveyance"):
        check(f"{d} {kind} test minutes", a[f"{kind}_test_minutes"], more["self_test"]["polling_minutes"].get(kind))
    c = a["offline_capability"]
    check(f"{d} capability bytes", [c["raw"], a["smart_capability"]], can["values"])
    for ours, theirs in {"execute_immediate": "exec_offline_immediate", "read_scanning": "offline_surface_scan", "self_test": "self_tests",
                         "conveyance_self_test": "conveyance_self_test", "selective_self_test": "selective_self_test"}.items():
        check(f"{d} {ours}", c[ours], can[f"{theirs}_supported"])
    check(f"{d} aborts on command", c["aborts_on_command"], can["offline_is_aborted_upon_new_cmd"])
    check(f"{d} error logging", a["error_logging"], can["error_logging_supported"])
    check(f"{d} SMART checksums", (a["checksum_valid"], t["checksum_valid"]), (True, True))


def scsi(d):
    i, ref = dump("scsi-inquiry", f"{d}-inquiry.bin"), text(f"{d}-inquiry.txt")
    check(f"{d} vendor", i["vendor"], field(r"Vendor identification: (.*)", ref))
    check(f"{d} product", i["product"], field(r"Product identification: (.*)", ref))
    check(f"{d} revision", i["revision"], field(r"Product revision level: (.*)", ref))
    for ours, theirs in {"qualifier": "PQual", "device_type": "PDT", "version": "version", "response_format": "Resp_data_format"}.items():
        check(f"{d} {ours}", i[ours], field(rf"\b{theirs}=(\w+)", ref, number))
    for ours, theirs in {"removable": "RMB", "protect": "Protect", "enclosure_services": "EncServ"}.items():
        check(f"{d} {ours}", i[ours], field(rf"\b{theirs}=(\d)", ref) == "1")
    check(f"{d} length", i["additional_length"] + 5, field(r"length=(\d+)", ref, int))

    p, ref = dump("scsi-vpd", f"{d}-vpd-0x00.bin"), text(f"{d}-vpd-0x00.txt")
    if p:
        names = {"Supported VPD pages": 0, "Unit serial number": 0x80, "Device identification": 0x83, "ATA information": 0x89,
                 "Block limits": 0xB0, "Block device characteristics": 0xB1, "Logical block provisioning": 0xB2,
                 "Concurrent positioning ranges": 0xB9}
        want = [n for line in ref.splitlines()[1:] for k, n in names.items() if line.strip().startswith(k)]
        check(f"{d} VPD pages", p["pages"], want)
    p, ref = dump("scsi-vpd", f"{d}-vpd-0x80.bin"), text(f"{d}-vpd-0x80.txt")
    if p:
        check(f"{d} unit serial", str(p["serial"]), field(r"Unit serial number: (.*)", ref))
    p, ref = dump("scsi-vpd", f"{d}-vpd-0x83.bin"), text(f"{d}-vpd-0x83.txt")
    if p:
        want, side = [], None
        for line in ref.splitlines():
            s = line.strip()
            if s in ("Addressed logical unit:", "Target port:", "Target device that contains addressed lu:"):
                side = {"A": "logical_unit", "T": "target_port"}[s[0]]
            elif m := re.match(r"designator type: ([^,\[]+)", s):
                want.append([side, m.group(1).strip().lower().replace(" ", "_"), None])
            elif m := re.match(r"(?:vendor specific: |vendor specific: |0x)(.+)", s):
                want[-1][2] = m.group(1).strip()
            elif want and want[-1][2] is None and s and "transport:" not in s:
                want[-1][2] = s
        got = [[x["association"], x["type"], str(x["data"]).removeprefix("hex:")] for x in p["designators"]]
        same = [(g[0], g[1], g[2]) for g in got if g[1] in ("naa", "vendor_specific")]
        check(f"{d} designators", same, [tuple(w) for w in want if w[1] in ("naa", "vendor_specific")])
        check(f"{d} designator count", len(got), len(want))
    p, ref = dump("scsi-vpd", f"{d}-vpd-0xb1.bin"), text(f"{d}-vpd-0xb1.txt")
    if p:
        rate = field(r"Nominal rotation rate: (\d+) rpm", ref)
        want = f"rpm({rate})" if rate else "non_rotating" if "Non-rotating" in ref else "not_reported"
        check(f"{d} B1h rotation", p["rotation"], want)
        check(f"{d} B1h zoned", p["zoned"], field(r"ZONED=(\d)", ref, int))
        check(f"{d} B1h form factor", p["form_factor"] == 0, "form factor not reported" in ref)

    c, ref = dump("scsi-capacity", f"{d}-capacity.bin"), text(f"{d}-capacity.txt")
    if c:
        for ours, pattern in {"last_block": r"Last LBA=(\d+)", "blocks": r"Number of logical blocks=(\d+)",
                              "block_bytes": r"Logical block length=(\d+)", "physical_exponent": r"block exponent=(\d+)",
                              "lowest_aligned_block": r"Lowest aligned LBA=(\d+)", "protection_field": r"p_type=(\d)"}.items():
            check(f"{d} capacity {ours}", c[ours], field(pattern, ref, int))
        for ours, name in {"protection_enabled": "prot_en", "unmap_managed": "lbpme", "unmapped_reads_zero": "lbprz"}.items():
            check(f"{d} capacity {ours}", c[ours], field(rf"{name}=(\d)", ref) == "1")
        # A block length of zero gives no size.
        check(f"{d} capacity size", c["size_bytes"], nonzero(field(r"Device size: (\d+)", ref, int)))


def sense(d, what):
    ref = text(f"{d}-sense-{what}.txt")
    rows = re.search(r"Raw sense data.*?\n((?:\s+[0-9a-f]{2}(?: +[0-9a-f]{2})*\s*\n)+)", ref)
    if not rows:
        return
    name = f"{d}-sense-{what}.bin"
    (OUT / name).write_bytes(bytes.fromhex("".join(rows.group(1).split())))
    s = dump("scsi-sense" if what == "range" else "scsi-sense-ata", name)
    if s is None:
        return
    form, when, key = re.search(r"(Fixed|Descriptor) format, (current|deferred); +Sense key: (.*)", ref).groups()
    check(f"{name} format", s["format"], form.lower())
    check(f"{name} deferred", s["deferred"], when == "deferred")
    check(f"{name} key", s["key"], key.strip().lower().replace(" ", "_"))
    known = {(0x20, 0): "Invalid command operation code", (0x21, 0): "Logical block address out of range",
             (0x24, 0): "Invalid field in cdb", (0, 0x1D): "ATA pass through information available",
             (0, 0): "No additional sense information"}
    code = (s["asc"], s["ascq"])
    check(f"{name} code", known.get(code, code), field(r"Additional sense: (.*)", ref))
    m = re.search(r"ATA Status Return: extend=(\d) error=(\w+)\s+count=(\w+) lba=(\w+) device=(\w+) status=(\w+)", ref)
    if m:
        a = s["ata_registers"]
        check(f"{name} registers", [int(a["extend"])] + [a[k] for k in ("error", "count", "lba", "device", "status")],
              [int(m.group(1))] + [int(x, 0) for x in m.groups()[1:]])


drives = sorted({p.name.split("-")[0] for p in OUT.glob("*-*.bin")})
for d in drives:
    if d.startswith("nvme"):
        nvme(d)
        continue
    scsi(d)
    ata(d)
    if not d.startswith("CD"):
        for what in ("status", "range", "abort"):
            sense(d, what)
blank = dump("ata-identify", "CD0-blank-identify.bin")
if blank:
    # All zeros: nothing marks the data as valid, so no feature may be called unsupported.
    raw = json.loads(subprocess.run([DUMP, "--json", "ata-identify", str(OUT / "CD0-blank-identify.bin")], capture_output=True, text=True).stdout)
    check("blank IDENTIFY security", raw["security"], {"state": "not_reported"})
    check("blank IDENTIFY sanitize", raw["sanitize"], {"state": "not_reported"})
unused = sorted(p.name for p in OUT.glob("*.bin") if p.stat().st_size and p.name not in used)
if unused:
    failed.append(f"captured but not compared: {', '.join(unused)}")
expected = ["ATA0", "ATA1", "CD0", "QM00005", "SCSI0", "USB0", "nvme0", "nvme1", "nvme2"]
if drives != expected:
    failed.append(f"drives: found {drives}, expected {expected}")
for line in failed:
    print("FAIL", line)
print(f"{len(drives)} drives, {len(used)} structures, {passed} checks passed, {len(failed)} failed")
sys.exit(1 if failed or passed < 100 else 0)
