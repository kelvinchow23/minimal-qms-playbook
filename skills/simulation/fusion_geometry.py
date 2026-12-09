"""Read the geometry a simulation needs from the active Fusion assembly (run inside Fusion, e.g. Scripts and Add-Ins
or an agent through the Fusion MCP server). Reads only; changes nothing.

Prints JSON, in mm, in assembly coordinates:
- `occurrences`: every occurrence down to DEPTH levels, with its bounding box [xmin, ymin, zmin, xmax, ymax, zmax]
  and its transform (3 x 4, translation in mm). Use the translation to place each part's exported STL
  (the STL is in the part's own coordinates).
- `leaves`: leaf occurrences under the names in BOARDS (the chips and connectors of a board model) with a bounding
  box above MIN_MM3: where the heat sources and the sensors are.
A bounding box is a box: a chip read this way is placed well, but a part that is not a box (a curved shell, a
connector) is approximate, and the study must say so.
Set OUT to a file path to write the JSON there instead of printing it.
"""
import json

import adsk.core
import adsk.fusion

DEPTH = 2
BOARDS = ()          # e.g. ('Sensor board', 'Pi Zero'): names (or parts of names) of board occurrences
MIN_MM3 = 2.0
OUT = None


def _bb(o):
    b = o.boundingBox
    return [round(v * 10, 2) for v in (b.minPoint.x, b.minPoint.y, b.minPoint.z,
                                         b.maxPoint.x, b.maxPoint.y, b.maxPoint.z)]


def run(_context: str):
    app = adsk.core.Application.get()
    root = adsk.fusion.Design.cast(app.activeProduct).rootComponent
    res = {'design': app.activeDocument.name, 'occurrences': {}, 'leaves': {}}
    for o in root.allOccurrences:
        name = o.fullPathName
        if name.count('+') < DEPTH:
            t = o.transform2       # Fusion works in cm: the translation column is scaled to mm
            res['occurrences'][name] = {
                'bb': _bb(o),
                'm': [round(t.getCell(i, j) * (10 if j == 3 else 1), 3) for i in range(3) for j in range(4)]}
        if any(b in name for b in BOARDS) and o.childOccurrences.count == 0:
            b = _bb(o)
            if (b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2]) > MIN_MM3:
                res['leaves'][name] = b
    text = json.dumps(res, indent=1)
    if OUT:
        open(OUT, 'w').write(text)
    print(text)
