"""Slice released STL files into a ready-to-print Bambu Studio 3MF (project + G-code), for one build.

Usage:
    python slice_bambu.py --printer P1S --out builds/B001/B001_print_P1S.3mf \\
        --part "make_files/LSN-0001_base_rev_A.stl:2" --part "make_files/LSN-0002_lid_rev_A.stl:2:flip"

--part STL:COUNT[:flip]   the released STL (from appendix A02), how many to print, and "flip" to
                          print it upside down (rotated 180 degrees about X, e.g. a lid with its
                          flat top on the bed). Repeat for each part.
--printer P1S | H2S       the printer (Bambu Lab, 0.4 mm nozzle). Profiles are Bambu's own system
                          presets: 0.20 mm Standard, Bambu PETG HF, Textured PEI plate.
--filament NAME           a Bambu system filament preset instead of PETG HF for that printer.
--accept-warnings         write the plate even if Bambu Studio warns about it (e.g. floating regions
                          that need supports). Only after a human has looked at the warning.
--log PRINT_LOG.csv       add one row per part to the build's print log (builds/B00n/print_log.csv),
                          state "sliced"; print_log.py (organization add-on) updates it from the
                          printer as the plate prints.

Everything lands on one plate (Bambu arranges it). The 3MF holds the plate's G-code, so it can be
sent to the printer as is, and the settings it was sliced with, so the print can be repeated.
Objects are named after the part (e.g. "LSN-0001 base rev A"), never after a local path.
Needs Bambu Studio installed. Standard-library Python only.
"""
import argparse
import csv
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

STUDIO = r"C:\Program Files\Bambu Studio"
PROFILES = os.path.join(STUDIO, "resources", "profiles", "BBL")
PRINTERS = {
    "P1S": {"machine": "Bambu Lab P1S 0.4 nozzle", "process": "0.20mm Standard @BBL X1C",
            "filament": "Bambu PETG HF @BBL P1S 0.4 nozzle"},
    "H2S": {"machine": "Bambu Lab H2S 0.4 nozzle", "process": "0.20mm Standard @BBL H2S",
            "filament": "Bambu PETG HF @BBL H2S"},
}
PLATE = "Textured PEI Plate"   # PETG does not release from the cool plate


def find(kind, name):
    for dp, _, fs in os.walk(os.path.join(PROFILES, kind)):
        if name + ".json" in fs:
            return os.path.join(dp, name + ".json")
    sys.exit(f"Bambu preset not found: {kind}/{name}")


def flat(kind, name):
    """A system preset with its 'inherits' chain resolved (the CLI needs full settings)."""
    d = json.load(open(find(kind, name), encoding="utf-8"))
    base = flat(kind, d["inherits"]) if d.get("inherits") else {}
    base.update(d)
    base.pop("inherits", None)
    return base


def machine_templates(machine):
    """The printer's own G-code (start, end, layer change, filament change, timelapse, ...).

    Bambu keeps it in separate files, '<machine> template <key>.json', that the GUI merges in.
    Without them the CLI falls back to a generic start G-code that heats the nozzle to 205 C and
    starts printing (a PETG first layer then does not extrude)."""
    out = {}
    folder = os.path.join(PROFILES, "machine")
    for fn in sorted(os.listdir(folder)):
        if fn.startswith(machine + " template ") and fn.endswith(".json"):
            t = json.load(open(os.path.join(folder, fn), encoding="utf-8"))
            out.update({k: v for k, v in t.items() if k.endswith("_gcode")})
    if "machine_start_gcode" not in out:
        sys.exit(f"No start G-code template found for '{machine}': refusing to slice with a generic one.")
    return out


def check_start(gcode, first_layer_temp):
    """Stop if the plate would start printing before the nozzle reaches the first-layer temperature."""
    lines = gcode.splitlines()
    first = next((i for i, l in enumerate(lines) if "; layer num/total_layer_count: 1" in l
                  or l.startswith("; CHANGE_LAYER")), len(lines))
    sets = [l for l in lines[:first] if l.startswith(("M104 ", "M109 "))]
    temps = [int(float(m)) for l in sets for m in re.findall(r"S([\d.]+)", l.split(";")[0])]
    if not temps or temps[-1] < int(first_layer_temp) - 5:
        sys.exit(f"Start G-code sets the nozzle to {temps[-1] if temps else 'no'} C before layer 1, not "
                 f"{first_layer_temp} C: not writing the plate.")


def read_stl(path):
    b = open(path, "rb").read()
    if b[:5] == b"solid" and b"facet" in b[:400]:
        sys.exit(f"{path}: ASCII STL; export binary STL")
    n = struct.unpack("<I", b[80:84])[0]
    return [(list(struct.unpack("<12f", b[84 + i * 50:84 + i * 50 + 48])), b[84 + i * 50 + 48:84 + i * 50 + 50])
            for i in range(n)]


def write_stl(path, tris, header):
    out = bytearray(header.encode()[:80].ljust(80, b" ") + struct.pack("<I", len(tris)))
    for v, attr in tris:
        out += struct.pack("<12f", *v) + attr
    open(path, "wb").write(out)


def part_name(stl):
    # LSN-0001_base_rev_A.stl -> "LSN-0001 base rev A"
    return os.path.splitext(os.path.basename(stl))[0].replace("_", " ")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--printer", required=True, choices=sorted(PRINTERS))
    ap.add_argument("--part", action="append", required=True, metavar="STL:COUNT[:flip]")
    ap.add_argument("--out", required=True)
    ap.add_argument("--filament")
    ap.add_argument("--log")
    ap.add_argument("--accept-warnings", action="store_true")
    args = ap.parse_args()

    presets = dict(PRINTERS[args.printer])
    if args.filament:
        presets["filament"] = args.filament
    work = tempfile.mkdtemp(prefix="slice_")
    try:
        files = {}
        for kind, name in presets.items():
            d = flat(kind, name)
            if kind == "machine":
                d.update(machine_templates(name))
            d["from"], d["name"] = "system", name
            if kind == "process":
                d["curr_bed_type"] = PLATE
            files[kind] = os.path.join(work, kind + ".json")
            json.dump(d, open(files[kind], "w", encoding="utf-8"), indent=1)

        models, logged = [], []
        for spec in args.part:
            m = re.match(r"^(.+?\.stl)(?::(\d+))?(?::(flip))?$", spec, re.I)
            if not m:
                sys.exit(f"--part {spec!r}: expected STL:COUNT[:flip]")
            stl, count, flip = m.group(1), int(m.group(2) or 1), bool(m.group(3))
            name = part_name(stl) + (" (flipped)" if flip else "")
            local = os.path.join(work, name + ".stl")
            tris = read_stl(stl)
            if flip:
                zmin = 1e9
                for v, _ in tris:
                    for k in (0, 3, 6, 9):
                        v[k + 1], v[k + 2] = -v[k + 1], -v[k + 2]
                    zmin = min(zmin, v[5], v[8], v[11])
                for v, _ in tris:
                    for k in (5, 8, 11):
                        v[k] -= zmin
            write_stl(local, tris, name)
            models += [os.path.basename(local)] * count
            logged.append((os.path.basename(stl).split("_")[0], name, count))

        out_name = os.path.basename(args.out)
        cmd = [os.path.join(STUDIO, "bambu-studio.exe"), "--slice", "0", "--arrange", "1",
               "--load-settings", files["machine"] + ";" + files["process"],
               "--load-filaments", files["filament"], "--export-3mf", out_name, "--outputdir", work] + models
        subprocess.run(cmd, cwd=work, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
        res = json.load(open(os.path.join(work, "result.json"), encoding="utf-8"))
        if res.get("return_code") != 0:
            sys.exit(f"Bambu Studio: {res.get('error_string')} (code {res.get('return_code')})")
        # Bambu Studio's slicing warnings (the ones its window shows), e.g. "floating regions": a part
        # lying the wrong way up, or one that needs supports. Stop unless a human accepted them.
        warns = [(p.get("id"), p.get("warning_message")) for p in res.get("sliced_plates", []) if p.get("warning_message")]
        for pid, msg in warns:
            print(f"  WARNING, plate {pid}: {msg}")
        if warns and not args.accept_warnings:
            sys.exit("Bambu Studio warned about the plate: not writing it. Re-orient the part (e.g. :flip) or fix the "
                     "design; use --accept-warnings only after a human has looked at it.")
        sliced = os.path.join(work, out_name)
        fil = json.load(open(files["filament"], encoding="utf-8"))
        first_temp = (fil.get("nozzle_temperature_initial_layer") or ["0"])[0]
        with zipfile.ZipFile(sliced) as zz:
            for g in sorted(n for n in zz.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)):
                check_start(zz.read(g).decode(errors="replace"), first_temp)      # every plate, not only the first
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        shutil.copyfile(sliced, args.out)

        z = zipfile.ZipFile(args.out)
        info = z.read("Metadata/slice_info.config").decode()
        # One <plate> block per plate: when the parts do not fit on one, Bambu Studio adds plates.
        plates = []
        for block in re.findall(r"<plate>(.*?)</plate>", info, re.S):
            idx = re.search(r'key="index" value="(\d+)"', block)
            secs = re.search(r'key="prediction" value="(\d+)"', block)
            grams = re.search(r'key="weight" value="([\d.]+)"', block)
            names = re.findall(r'<object [^>]*name="([^"]+)"', block)
            plates.append((idx.group(1) if idx else "?", int(secs.group(1)) if secs else None,
                           grams.group(1) if grams else None, names))
        if args.log:
            fields = ["pn", "description", "qty", "file", "printer", "filament", "state", "started", "finished", "notes"]
            new = not os.path.exists(args.log)
            with open(args.log, "a", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
                if new:
                    w.writeheader()
                for pn, desc, count in logged:
                    w.writerow({"pn": pn, "description": desc, "qty": count, "file": os.path.basename(args.out),
                                "printer": "-", "filament": "-", "state": "sliced", "started": "-",
                                "finished": "-", "notes": f"sliced for {args.printer}"})
        print(f"wrote {args.out}: {args.printer}, {presets['process']}, {presets['filament']}, {PLATE}")
        if not plates:
            print("  (no plate information in slice info)")
        for idx, secs, grams, names in plates:
            what = ", ".join(f"{names.count(n)} x {n.rsplit('.', 1)[0]}" for n in dict.fromkeys(names))
            print(f"  plate {idx}: {len(names)} parts ({what}); "
                  + (f"about {secs / 3600:.1f} h, {grams} g" if secs is not None and grams else "no time/weight"))
        if len(plates) > 1:
            print(f"  NOTE: the parts did not fit on one plate. This file holds {len(plates)} plates: print every one of them,"
                  " and check every thumbnail (Metadata/plate_N.png).")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
