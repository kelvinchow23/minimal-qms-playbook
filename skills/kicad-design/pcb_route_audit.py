"""Audit the routing style of a KiCad board: the faults DRC passes but a person would not draw.

Usage:
    python pcb_route_audit.py board.kicad_pcb [--power-min 0.5] [--jog 0.25]

Reads the .kicad_pcb file only (standard library, no KiCad needed) and reports:
  - off-angle segments: not 0, 45 or 90 degrees;
  - acute corners: two tracks meeting at less than 90 degrees (traps etchant, looks wrong),
    and tracks that double back over themselves;
  - short jogs: a track piece under --jog mm between two bends;
  - redundant vertices: two collinear pieces of the same width that could be one;
  - vias that change no layer: tracks reach the via on one layer only (an in-line via);
  - thin power tracks: tracks on power or ground nets narrower than --power-min mm;
  - per board: segment, via and arc counts, and vias per routed net.
Exit code 0 when nothing is flagged, 1 otherwise. Arcs are counted, not angle-checked.
A flag is a thing to look at, not proof of a fault: check each one in the layout.
"""
import argparse
import math
import re
import sys
from collections import defaultdict

NUM = r"(-?[\d.]+)"
POWER = re.compile(r"^(\+|-)|GND|VCC|VDD|VIN|VBAT|VBUS|VSYS|VMOT|PWR|^V\d", re.I)


def blocks(text, head):
    """Yield the text of every top-level '(head ...)' s-expression."""
    for m in re.finditer(r"\(" + head + r"[\s)]", text):
        depth, i = 0, m.start()
        while i < len(text):
            c = text[i]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    yield text[m.start(): i + 1]
                    break
            elif c == '"':
                i = text.index('"', i + 1)
            i += 1


def net_of(block, names):
    m = re.search(r'\(net\s+(\d+)(?:\s+"[^"]*")?\)', block)
    if m:
        return names.get(m.group(1), m.group(1))
    m = re.search(r'\(net\s+"([^"]*)"\)', block)
    return m.group(1) if m else ""


def key(x, y):
    return (round(x, 3), round(y, 3))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board")
    ap.add_argument("--power-min", type=float, default=0.5, help="min power/ground track width, mm")
    ap.add_argument("--jog", type=float, default=0.25, help="shortest acceptable piece between bends, mm")
    a = ap.parse_args()
    text = open(a.board, encoding="utf-8").read()

    names = dict(re.findall(r'^\s*\(net\s+(\d+)\s+"([^"]*)"\)', text, re.M))
    segs, vias = [], []
    for b in blocks(text, "segment"):
        s = re.search(r"\(start\s+" + NUM + r"\s+" + NUM, b)
        e = re.search(r"\(end\s+" + NUM + r"\s+" + NUM, b)
        w = re.search(r"\(width\s+" + NUM, b)
        lay = re.search(r'\(layer\s+"?([^")\s]+)', b)
        segs.append(dict(a=(float(s[1]), float(s[2])), b=(float(e[1]), float(e[2])),
                         w=float(w[1]), layer=lay[1], net=net_of(b, names)))
    for b in blocks(text, "via"):
        at = re.search(r"\(at\s+" + NUM + r"\s+" + NUM, b)
        vias.append(dict(p=(float(at[1]), float(at[2])), net=net_of(b, names)))
    n_arcs = sum(1 for _ in blocks(text, "arc"))

    flags = defaultdict(list)
    ends = defaultdict(list)  # (layer, point) -> [(seg index, which end)]
    for i, s in enumerate(segs):
        dx, dy = s["b"][0] - s["a"][0], s["b"][1] - s["a"][1]
        s["len"] = math.hypot(dx, dy)
        s["ang"] = math.degrees(math.atan2(dy, dx)) % 180
        if s["len"] > 0.01:
            off = min(abs(s["ang"] - k) for k in (0, 45, 90, 135, 180))
            if off > 0.5:
                flags["off-angle segment"].append(f'{s["net"]} {s["layer"]} at {fmt(s["a"])} ({s["ang"]:.1f} deg)')
        if POWER.search(s["net"] or "") and s["w"] < a.power_min - 1e-6:
            flags["thin power track"].append(f'{s["net"]} {s["layer"]} {s["w"]:.2f} mm at {fmt(s["a"])}')
        ends[(s["layer"], key(*s["a"]))].append((i, "a"))
        ends[(s["layer"], key(*s["b"]))].append((i, "b"))

    via_pts = {key(*v["p"]) for v in vias}
    for (layer, pt), lst in ends.items():
        if len(lst) != 2 or pt in via_pts:
            continue
        (i, ei), (j, ej) = lst
        si, sj = segs[i], segs[j]
        # direction vectors pointing away from the shared point
        vi = vec(si, ei)
        vj = vec(sj, ej)
        if not vi or not vj:
            continue
        cos = vi[0] * vj[0] + vi[1] * vj[1]
        ang = math.degrees(math.acos(max(-1, min(1, cos))))
        if ang < 1:
            flags["track doubles back on itself"].append(f'{si["net"]} {layer} at {fmt(pt)}')
        elif ang < 89.5:
            flags["acute corner"].append(f'{si["net"]} {layer} at {fmt(pt)} ({ang:.0f} deg)')
        elif ang > 179.5 and abs(si["w"] - sj["w"]) < 1e-6:
            flags["redundant vertex"].append(f'{si["net"]} {layer} at {fmt(pt)}')

    for i, s in enumerate(segs):
        if s["len"] >= a.jog:
            continue
        bent = all(len(ends[(s["layer"], key(*s[e]))]) == 2 and key(*s[e]) not in via_pts for e in ("a", "b"))
        if bent:
            flags["short jog"].append(f'{s["net"]} {s["layer"]} {s["len"]:.2f} mm at {fmt(s["a"])}')

    per_net_vias = defaultdict(int)
    for v in vias:
        per_net_vias[v["net"]] += 1
        layers = {lay for (lay, pt), lst in ends.items() if pt == key(*v["p"]) and lst}
        n = sum(len(lst) for (lay, pt), lst in ends.items() if pt == key(*v["p"]))
        if len(layers) == 1 and n >= 2:
            flags["via changes no layer"].append(f'{v["net"]} at {fmt(v["p"])} (tracks on {layers.pop()} only)')

    routed = {s["net"] for s in segs}
    print(f"{a.board}")
    print(f"  {len(segs)} segments, {n_arcs} arcs, {len(vias)} vias, {len(routed)} routed nets")
    busiest = sorted(per_net_vias.items(), key=lambda kv: -kv[1])[:5]
    if busiest:
        print("  most vias: " + ", ".join(f"{n or '?'} {c}" for n, c in busiest))
    if not flags:
        print("  no style flags")
        return 0
    for name, items in flags.items():
        print(f"  {name}: {len(items)}")
        for it in items[:15]:
            print(f"    {it}")
        if len(items) > 15:
            print(f"    ... {len(items) - 15} more")
    return 1


def vec(s, end):
    if s["len"] < 1e-9:
        return None
    p, q = (s["a"], s["b"]) if end == "a" else (s["b"], s["a"])
    return ((q[0] - p[0]) / s["len"], (q[1] - p[1]) / s["len"])


def fmt(p):
    return f"({p[0]:.2f}, {p[1]:.2f})"


if __name__ == "__main__":
    sys.exit(main())
