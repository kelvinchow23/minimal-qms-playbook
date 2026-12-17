"""Slice released STL files into a ready-to-print Bambu Studio 3MF (project + G-code), for one build.

Usage:
    python slice_bambu.py --printer P1S --out builds/B001/B001_print_P1S.3mf \\
        --part "make_files/LSN-0001_base_rev_A.stl:2" --part "make_files/LSN-0002_lid_rev_A.stl:2:flip"

--part STL:COUNT[:flip]   the released STL (from appendix A02), how many to print, and "flip" to
                          print it upside down (rotated 180 degrees about X, e.g. a lid with its
                          flat top on the bed). Repeat for each part.
--printer P1S | H2S       the printer (Bambu Lab, 0.4 mm nozzle). Profiles are Bambu's own system
                          presets: 0.20 mm Standard, Bambu PETG HF, Textured PEI plate.
--filament NAME[=#RRGGBB] a Bambu system filament preset instead of PETG HF for that printer, with
                          the colour it shows in the preview. Repeat it for a second filament: the
                          first --filament is filament 1, the second is filament 2. The printer
                          suffix may be left off ("Bambu PLA Basic" finds "Bambu PLA Basic @BBL P1S
                          0.4 nozzle"). The AMS slot for each filament is picked when the plate is
                          sent (Bambu Connect maps filament 1, 2 to slots).

Two colours in one part (e.g. an inlaid window band): join the part's bodies with "+" and give
each body its filament with "@N" (default 1). The bodies must be exported in the same
coordinates (from one design), so they keep their places; they print as one object:
    --filament "Bambu PLA Matte=#000000" --filament "Bambu PLA Basic=#FFFFFF" \\
    --part "make_files/LSN-0003_ring_rev_A.stl+make_files/LSN-0003_ring_band_inlay_rev_A.stl@2:2"
The bodies of one part must be the same material family (PLA with PLA): the script stops otherwise.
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
NOTES = {   # Bambu Studio's plate notes (slice_info.config), in plain words
    "bed_temperature_too_high_than_filament": "the bed is hotter than the filament's softening temperature; "
    "in a closed printer Bambu Studio advises printing with the door open or the top lid off, mainly for PLA",
}


def find(kind, name, required=True):
    for dp, _, fs in os.walk(os.path.join(PROFILES, kind)):
        if name + ".json" in fs:
            return os.path.join(dp, name + ".json")
    if required:
        sys.exit(f"Bambu preset not found: {kind}/{name}")
    return None


def filament_preset(name, printer):
    """A filament preset by its full name, or by its name without the printer suffix
    ("Bambu PLA Basic" -> "Bambu PLA Basic @BBL P1S 0.4 nozzle" on a P1S)."""
    if find("filament", name, required=False):
        return name
    suffix = PRINTERS[printer]["filament"].split(" @", 1)[1]
    if find("filament", f"{name} @{suffix}", required=False):
        return f"{name} @{suffix}"
    sys.exit(f"Bambu filament preset not found: '{name}' (nor '{name} @{suffix}')")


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


def parse_part(spec):
    """'A.stl+B.stl@2:COUNT:flip' -> ([(A.stl, 1), (B.stl, 2)], COUNT, flip)."""
    m = re.match(r"^(.+?\.stl(?:@\d+)?)(?::(\d+))?(?::(flip))?$", spec, re.I)
    if not m:
        sys.exit(f"--part {spec!r}: expected STL[@N][+STL@N...]:COUNT[:flip]")
    bodies = []
    for b in m.group(1).split("+"):
        bm = re.fullmatch(r"(.+?\.stl)(?:@(\d+))?", b.strip(), re.I)
        if not bm:
            sys.exit(f"--part {spec!r}: body {b!r} is not STL or STL@N")
        bodies.append((bm.group(1), int(bm.group(2) or 1)))
    return bodies, int(m.group(2) or 1), bool(m.group(3))


def flip_bodies(meshes):
    """Rotate every body of one part 180 degrees about X, and set the part (not each body) on the bed."""
    for tris in meshes:
        for v, _ in tris:
            for k in (0, 3, 6, 9):
                v[k + 1], v[k + 2] = -v[k + 1], -v[k + 2]
    zmin = min(v[k] for tris in meshes for v, _ in tris for k in (5, 8, 11))
    for tris in meshes:
        for v, _ in tris:
            for k in (5, 8, 11):
                v[k] -= zmin


def rename_objects(path, names):
    """Bambu Studio names an assembled object 'assemble_N'; give it its part's name instead, in the
    project's metadata (the G-code and its checksum are left as they are)."""
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        settings = zin.read("Metadata/model_settings.config").decode()
        mapping = {}
        for obj in re.findall(r"<object .*?</object>", settings, re.S):
            on = re.search(r'<metadata key="name" value="(assemble_\d+)"/>', obj)
            src = re.search(r'key="source_file" value="([^"]+)\.stl"', obj)
            if on and src and src.group(1) in names:
                mapping[on.group(1)] = names[src.group(1)]
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith((".config", ".model")):
                text = data.decode()
                for old, new in mapping.items():
                    text = re.sub(rf'(name=|value=)"{old}"', rf'\1"{new}"', text)
                data = text.encode()
            zout.writestr(item, data)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--printer", required=True, choices=sorted(PRINTERS))
    ap.add_argument("--part", action="append", required=True, metavar="STL[@N][+STL@N]:COUNT[:flip]")
    ap.add_argument("--out", required=True)
    ap.add_argument("--filament", action="append", metavar="NAME[=#RRGGBB]")
    ap.add_argument("--log")
    ap.add_argument("--accept-warnings", action="store_true")
    args = ap.parse_args()

    presets = dict(PRINTERS[args.printer])
    presets.pop("filament")
    filaments = []   # (preset name, colour or None), filament 1 first
    for f in args.filament or [PRINTERS[args.printer]["filament"]]:
        name, _, colour = f.partition("=")
        if colour and not re.fullmatch(r"#[0-9A-Fa-f]{6}", colour):
            sys.exit(f"--filament {f!r}: colour must be #RRGGBB")
        filaments.append((filament_preset(name.strip(), args.printer), colour.upper() or None))
    parts = [parse_part(s) for s in args.part]
    for bodies, _, _ in parts:
        for stl, n in bodies:
            if not 1 <= n <= len(filaments):
                sys.exit(f"{stl}: filament {n}, but only {len(filaments)} --filament given")
    assembled = len(filaments) > 1 or any(len(b) > 1 for b, _, _ in parts)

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
        fil_files, fil_data = [], []
        for i, (name, colour) in enumerate(filaments, 1):
            d = flat("filament", name)
            d["from"], d["name"] = "system", name
            if colour:
                d["filament_colour"] = [colour]
            fil_files.append(os.path.join(work, f"filament_{i}.json"))
            fil_data.append(d)
            json.dump(d, open(fil_files[-1], "w", encoding="utf-8"), indent=1)

        # PLA does not bond to PETG: the bodies of one part must be one material family.
        mixed = []
        for bodies, _, _ in parts:
            types = {(fil_data[n - 1].get("filament_type") or ["?"])[0] for _, n in bodies}
            if len(types) > 1:
                mixed.append(f"{part_name(bodies[0][0])}: {' + '.join(sorted(types))}")
        for m in mixed:
            print(f"  WARNING, mixed materials in one part (they will not bond): {m}")
        if mixed and not args.accept_warnings:
            sys.exit("Not slicing: give the bodies of one part filaments of the same material family.")

        models, assemble, names, logged, by_index = [], [], {}, [], {}
        index = 0
        for bodies, count, flip in parts:
            meshes = [read_stl(stl) for stl, _ in bodies]
            if flip:
                flip_bodies(meshes)
            part = part_name(bodies[0][0]) + (" (flipped)" if flip else "")
            for (stl, n), tris in zip(bodies, meshes):
                name = part_name(stl) + (" (flipped)" if flip else "")
                local = os.path.join(work, name + ".stl")
                write_stl(local, tris, name)
                names[name] = part
                models += [os.path.basename(local)] * count
                logged.append((os.path.basename(stl).split("_")[0], name, count, n))
            # One assembled object per copy ("count" in the list puts every copy into one object).
            # Every body is in the same place (pos), so the bodies keep their offsets from the STL
            # files; Bambu Studio then arranges the objects on the plate.
            for _ in range(count):
                index += 1
                by_index[f"assemble_{index}"] = part
                for (stl, n) in bodies:
                    local = os.path.join(work, part_name(stl) + (" (flipped)" if flip else "") + ".stl")
                    assemble.append({"path": local, "count": 1, "filaments": [n], "assemble_index": [index],
                                     "pos_x": [128.0], "pos_y": [128.0], "pos_z": [0.0]})

        out_name = os.path.basename(args.out)
        cmd = [os.path.join(STUDIO, "bambu-studio.exe"), "--slice", "0",
               "--load-settings", files["machine"] + ";" + files["process"],
               "--load-filaments", ";".join(fil_files), "--export-3mf", out_name, "--outputdir", work]
        if assembled:
            alist = os.path.join(work, "assemble.json")
            json.dump({"plates": [{"plate_name": os.path.splitext(out_name)[0], "need_arrange": True,
                                   "objects": assemble}]}, open(alist, "w", encoding="utf-8"), indent=1)
            cmd += ["--allow-multicolor-oneplate", "--load-assemble-list", alist]
        else:
            cmd += ["--arrange", "1"] + models
        subprocess.run(cmd, cwd=work, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
        res = json.load(open(os.path.join(work, "result.json"), encoding="utf-8"))
        if res.get("return_code") != 0:
            sys.exit(f"Bambu Studio: {res.get('error_string')} (code {res.get('return_code')})")
        # Bambu Studio's slicing warnings (the ones its window shows), e.g. "floating regions": a part
        # lying the wrong way up, or one that needs supports. Stop unless a human accepted them.
        warns = [(p.get("id"), re.sub(r"assemble_\d+", lambda m: by_index.get(m.group(0), m.group(0)), p["warning_message"]))
                 for p in res.get("sliced_plates", []) if p.get("warning_message")]
        for pid, msg in warns:
            print(f"  WARNING, plate {pid}: {msg}")
        if warns and not args.accept_warnings:
            sys.exit("Bambu Studio warned about the plate: not writing it. Re-orient the part (e.g. :flip) or fix the "
                     "design; use --accept-warnings only after a human has looked at it.")
        sliced = os.path.join(work, out_name)
        first_temp = max(int(float((d.get("nozzle_temperature_initial_layer") or ["0"])[0])) for d in fil_data)
        with zipfile.ZipFile(sliced) as zz:
            for g in sorted(n for n in zz.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)):
                gcode = zz.read(g).decode(errors="replace")
                # every plate, not only the first; with two filaments, the first one printed decides
                used = [int(t) for t in re.findall(r"^M620 S(\d+)A", gcode, re.M)]
                temp = (fil_data[used[0]].get("nozzle_temperature_initial_layer") or ["0"])[0] \
                    if used and used[0] < len(fil_data) else first_temp
                check_start(gcode, temp)
        if assembled:
            rename_objects(sliced, names)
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
            names_ = re.findall(r'<object [^>]*name="([^"]+)"', block)
            fil = [(f.group(1), f.group(2), f.group(3), f.group(4)) for f in re.finditer(
                r'<filament id="(\d+)"[^>]*type="([^"]*)" color="([^"]*)"[^>]*used_g="([\d.]+)"', block)]
            notes = re.findall(r'<warning msg="([^"]+)"', block)
            plates.append((idx.group(1) if idx else "?", int(secs.group(1)) if secs else None,
                           grams.group(1) if grams else None, names_, fil, notes))
        if args.log:
            fields = ["pn", "description", "qty", "file", "printer", "filament", "state", "started", "finished", "notes"]
            new = not os.path.exists(args.log)
            with open(args.log, "a", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
                if new:
                    w.writeheader()
                for pn, desc, count, n in logged:
                    w.writerow({"pn": pn, "description": desc, "qty": count, "file": os.path.basename(args.out),
                                "printer": "-", "filament": "-", "state": "sliced", "started": "-", "finished": "-",
                                "notes": f"sliced for {args.printer}" + (f"; filament {n}" if len(filaments) > 1 else "")})
        print(f"wrote {args.out}: {args.printer}, {presets['process']}, {PLATE}")
        for i, (name, colour) in enumerate(filaments, 1):
            print(f"  filament {i}: {name}" + (f", {colour}" if colour else ""))
        if not plates:
            print("  (no plate information in slice info)")
        for idx, secs, grams, names_, fil, notes in plates:
            what = ", ".join(f"{names_.count(n)} x {n.rsplit('.', 1)[0]}" for n in dict.fromkeys(names_))
            print(f"  plate {idx}: {len(names_)} parts ({what}); "
                  + (f"about {secs / 3600:.1f} h, {grams} g" if secs is not None and grams else "no time/weight"))
            if len(fil) > 1:
                print("    " + "; ".join(f"filament {i} {t} {c}: {g} g" for i, t, c, g in fil))
            for n in notes:
                # Bambu Studio's notes on the plate: report them, do not stop.
                print(f"    NOTE from Bambu Studio: {n}" + (f" ({NOTES[n]})" if n in NOTES else ""))
        if len(plates) > 1:
            print(f"  NOTE: the parts did not fit on one plate. This file holds {len(plates)} plates: print every one of them,"
                  " and check every thumbnail (Metadata/plate_N.png).")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
