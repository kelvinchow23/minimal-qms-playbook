"""List the off-the-shelf designs in the Fusion hub (run inside Fusion, e.g. Scripts and Add-Ins
or an agent through the Fusion MCP server). It only reads; it changes nothing.

Prints `pn,fusion_design,fusion_link,notes` lines: the rows of `models.csv` in the
organization's private parts library, which records where each part's 3D model lives in the hub.
Paste the output over that file, then run the parts library's `tools/check.py`.

Off-the-shelf designs are kept once, in a shared folder named `OTS library` beside the product
folders, in one subfolder per prefix (`OTS library/HWB`, `OTS library/ECM`, ...; fusion-cad skill,
Files and folders, rule 4). A design in the wrong prefix subfolder is reported in its notes. The script finds that folder from
LIBRARY_PATH, or, when that is not set, by looking upward from the active design's folder. It also
lists designs still in a product's own `OTS parts` subfolder (the older layout) and says so in
the notes, and it reports, after the rows:
- NO PN: a design whose name does not start with a part number;
- DUPLICATE: a part number that has more than one design (keep one, move the other to `Obsolete`).
"""
import re

import adsk.core

# The shared folder's place in the hub, from the project down, e.g.
# "My project/Hardware/OTS library". None: look upward from the active design's folder.
LIBRARY_PATH = None
SHARED, LOCAL = "OTS library", "OTS parts"
PN = re.compile(r"^([A-Z]{3}-\d{4}) ")


def _children(folder):
    return [folder.dataFolders.item(i) for i in range(folder.dataFolders.count)]


def _files(folder):
    return [folder.dataFiles.item(i) for i in range(folder.dataFiles.count)]


def _child(folder, name):
    return next((f for f in _children(folder) if f.name == name), None)


def _shared_folder(app):
    if LIBRARY_PATH:
        names = [n for n in LIBRARY_PATH.split("/") if n]
        projects = app.data.activeHub.dataProjects
        project = next((projects.item(i) for i in range(projects.count) if projects.item(i).name == names[0]), None)
        folder = project.rootFolder if project else None
        for name in names[1:]:
            folder = _child(folder, name) if folder else None
        return folder
    doc = app.activeDocument
    folder = doc.dataFile.parentFolder if doc and doc.isSaved else None
    while folder:
        found = _child(folder, SHARED)
        if found:
            return found
        folder = folder.parentFolder
    return None


def run(_context: str):
    app = adsk.core.Application.get()
    shared = _shared_folder(app)
    if not shared:
        raise RuntimeError(f"No '{SHARED}' folder found: set LIBRARY_PATH, or open a design in a product folder beside it")
    # designs sit in one subfolder per prefix (HWB, HWN, ECM, ...); loose files are listed too
    found = [(f, "") for f in _files(shared)]
    for sub in _children(shared):
        for f in _files(sub):
            m = PN.match(f.name)
            note = "" if not m or m.group(1)[:3] == sub.name else f"In subfolder '{sub.name}'; move it to '{m.group(1)[:3]}'"
            found.append((f, note))
    for product in _children(shared.parentFolder):
        local = _child(product, LOCAL)
        if local:
            note = f"Still in the product folder '{product.name}' ({LOCAL}); move it to the shared {SHARED} folder"
            found += [(f, note) for f in _files(local)]
    rows, no_pn, seen = [], [], {}
    for f, note in found:
        m = PN.match(f.name)
        if not m:
            no_pn.append(f.name)
            continue
        seen.setdefault(m.group(1), []).append(f.name)
        rows.append((m.group(1), f.name, f.fusionWebURL, note))
    print("pn,fusion_design,fusion_link,notes")
    for pn, name, link, note in sorted(rows):
        print(",".join('"' + v.replace('"', '""') + '"' if "," in v or '"' in v else v for v in (pn, name, link, note)))
    for name in no_pn:
        print(f"NO PN: {name}")
    for pn, names in sorted(seen.items()):
        if len(names) > 1:
            print(f"DUPLICATE: {pn} has {len(names)} designs: " + "; ".join(names))
