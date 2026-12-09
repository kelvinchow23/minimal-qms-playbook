"""Measure placement and routing on a KiCad board: the faults DRC passes but a person would not draw.

Usage:
    python pcb_route_audit.py board.kicad_pcb [--critical "VSW,FB*,XTAL*"] [options]

Reads the .kicad_pcb file only (standard library, no KiCad needed). Works on a placed but
unrouted board too: the placement section needs only pads.

Placement (measured from pads):
  - decoupling: each capacitor of 1 uF or less between a net and ground, distance from its pad
    to the nearest IC (U) pin on the same net, and whether it is on the IC's side;
  - airwires: total length of each net's shortest connection tree (ground nets left out, the
    pour joins them) and how many of those connections cross. Lower is better; compare
    placements with these two numbers.
Routing style:
  - off-angle segments (not 0, 45 or 90 degrees), acute corners, tracks that double back,
    short jogs, redundant vertices, vias that change no layer;
  - thin power tracks (power or ground nets under --power-min mm; a short neck into a pad
    smaller than that is allowed);
  - long bottom-layer runs (over --bottom-max mm), for boards whose bottom layer is a ground
    plane: every bottom track should be a short hop. --bottom-max 0 turns the check off.
Critical nets (power nets, plus every net matched by --critical):
  - routed length against the shortest connection tree (--meander), bends per connection
    (--bends) and vias.
With --drc the DRC counts are added; with --log one row per run is appended to a CSV
attempts log, so placement and routing attempts can be compared side by side.
Exit code 0 when nothing is flagged, 1 otherwise. A flag is a thing to look at, not proof
of a fault: fix it or write down why it stays.
"""
import argparse
import csv
import datetime
import json
import os
import fnmatch
import math
import re
import sys
from collections import defaultdict

NUM = r"(-?[\d.]+)"
GROUND = re.compile(r"GND|^0V$|VSS", re.I)
POWER = re.compile(r"^(\+|-)|VCC|VDD|VIN|VBAT|VBUS|VSYS|VMOT|PWR|^V\d", re.I)


def blocks(text, head):
    """Yield the text of every '(head ...)' s-expression."""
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


def key(p):
    return (round(p[0], 3), round(p[1], 3))


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def farads(value):
    """'100nF', '0.1uF', '4u7', '10u', '1µF' -> farads, or None."""
    v = value.strip().replace("µ", "u").replace(" ", "")
    m = re.match(r"^(\d*\.?\d+)([pnum])?(\d*)F?", v, re.I)
    if not m or not m.group(2):
        return None
    mult = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}[m.group(2).lower()]
    num = float(m.group(1) + ("." + m.group(3) if m.group(3) else ""))
    return num * mult


def parse(text):
    names = dict(re.findall(r'^\s*\(net\s+(\d+)\s+"([^"]*)"\)', text, re.M))
    segs, vias, fps = [], [], []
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
    for b in blocks(text, "footprint"):
        at = re.search(r"\(at\s+" + NUM + r"\s+" + NUM + r"(?:\s+" + NUM + r")?\)", b)
        fx, fy = float(at[1]), float(at[2])
        rot = math.radians(float(at[3] or 0))
        layer = re.search(r'\(layer\s+"([^"]+)"', b)[1]
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]*)"', b)
        val = re.search(r'\(property\s+"Value"\s+"([^"]*)"', b)
        fp = dict(ref=ref[1] if ref else "?", value=val[1] if val else "", layer=layer,
                  p=(fx, fy), pads=[])
        for pb in blocks(b, "pad"):
            pa = re.search(r"\(at\s+" + NUM + r"\s+" + NUM, pb)
            sz = re.search(r"\(size\s+" + NUM + r"\s+" + NUM, pb)
            if not pa or not sz:
                continue
            px, py = float(pa[1]), float(pa[2])
            # KiCad: y points down, angles turn counter-clockwise on screen
            x = fx + px * math.cos(rot) + py * math.sin(rot)
            y = fy - px * math.sin(rot) + py * math.cos(rot)
            fp["pads"].append(dict(p=(x, y), w=float(sz[1]), h=float(sz[2]),
                                   net=net_of(pb, names), ref=fp["ref"], layer=layer))
        fps.append(fp)
    n_arcs = sum(1 for _ in blocks(text, "arc"))
    return segs, vias, fps, n_arcs


def mst(points):
    """Prim's tree over points -> list of (i, j, length)."""
    n = len(points)
    if n < 2:
        return []
    best = {i: (dist(points[0], points[i]), 0) for i in range(1, n)}
    edges = []
    while best:
        i = min(best, key=lambda k: best[k][0])
        d, j = best.pop(i)
        edges.append((j, i, d))
        for k in best:
            dk = dist(points[i], points[k])
            if dk < best[k][0]:
                best[k] = (dk, i)
    return edges


def crosses(p1, p2, q1, q2):
    def orient(a, b, c):
        v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
    if min(dist(p1, q1), dist(p1, q2), dist(p2, q1), dist(p2, q2)) < 1e-6:
        return False
    return (orient(p1, p2, q1) * orient(p1, p2, q2) < 0
            and orient(q1, q2, p1) * orient(q1, q2, p2) < 0)


def fmt(p):
    return f"({p[0]:.2f}, {p[1]:.2f})"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board")
    ap.add_argument("--critical", default="", help="comma list of extra critical nets; * and ? allowed")
    ap.add_argument("--power-min", type=float, default=0.5, help="min power/ground track width, mm")
    ap.add_argument("--jog", type=float, default=0.25, help="shortest piece between bends, mm")
    ap.add_argument("--decap-max", type=float, default=3.0, help="max decoupling cap to IC pin, mm")
    ap.add_argument("--bottom-max", type=float, default=10.0, help="max bottom-layer run, mm (0 = off)")
    ap.add_argument("--meander", type=float, default=1.25, help="max routed/shortest length, critical nets")
    ap.add_argument("--bends", type=float, default=4, help="max bends per connection, critical nets")
    ap.add_argument("--drc", help="kicad-cli DRC report in JSON (pcb drc --format json) to add its counts")
    ap.add_argument("--log", help="CSV file to append one row of results to (attempts log)")
    ap.add_argument("--label", default="", help="name of this attempt in the log, e.g. 'B: regulator left'")
    a = ap.parse_args()
    segs, vias, fps, n_arcs = parse(open(a.board, encoding="utf-8").read())
    pads = [p for fp in fps for p in fp["pads"] if p["net"]]
    flags = defaultdict(list)
    metrics = []

    # ---------------- placement ----------------
    ic_pads = defaultdict(list)
    for p in pads:
        if re.match(r"^U[A-Z_]*\d", p["ref"]):
            ic_pads[p["net"]].append(p)
    n_decap = 0
    for fp in fps:
        if not re.match(r"^C[A-Z_]*\d", fp["ref"]) or len(fp["pads"]) != 2:
            continue
        f = farads(fp["value"])
        nets = [p["net"] for p in fp["pads"]]
        gnd = [p for p in fp["pads"] if GROUND.search(p["net"] or "")]
        sig = [p for p in fp["pads"] if p["net"] and not GROUND.search(p["net"])]
        if f is None or f > 1.0e-6 or len(gnd) != 1 or len(sig) != 1:
            continue
        targets = ic_pads.get(sig[0]["net"], [])
        if not targets:
            continue
        n_decap += 1
        t = min(targets, key=lambda q: dist(q["p"], sig[0]["p"]))
        d = dist(t["p"], sig[0]["p"])
        if d > a.decap_max:
            flags["decoupling cap far from its pin"].append(
                f'{fp["ref"]} {fp["value"]} on {sig[0]["net"]}: {d:.1f} mm from {t["ref"]}')
        if t["layer"] != fp["layer"]:
            flags["decoupling cap on the other side"].append(f'{fp["ref"]} vs {t["ref"]}')

    by_net = defaultdict(list)
    for p in pads:
        by_net[p["net"]].append(p["p"])
    tree = {net: mst(pts) for net, pts in by_net.items()}
    airwires = []
    for net, edges in tree.items():
        if GROUND.search(net):
            continue
        for i, j, d in edges:
            airwires.append((net, by_net[net][i], by_net[net][j], d))
    total = sum(w[3] for w in airwires)
    n_cross = sum(1 for x in range(len(airwires)) for y in range(x + 1, len(airwires))
                  if airwires[x][0] != airwires[y][0]
                  and crosses(airwires[x][1], airwires[x][2], airwires[y][1], airwires[y][2]))
    metrics.append(f"placement: {len(fps)} footprints, airwires {total:.0f} mm, "
                   f"{n_cross} crossings, {n_decap} decoupling caps checked")

    # ---------------- routing style ----------------
    ends = defaultdict(list)
    for i, s in enumerate(segs):
        dx, dy = s["b"][0] - s["a"][0], s["b"][1] - s["a"][1]
        s["len"] = math.hypot(dx, dy)
        s["ang"] = math.degrees(math.atan2(dy, dx)) % 180
        if s["len"] > 0.01:
            off = min(abs(s["ang"] - k) for k in (0, 45, 90, 135, 180))
            if off > 0.5:
                flags["off-angle segment"].append(f'{s["net"]} {s["layer"]} at {fmt(s["a"])} ({s["ang"]:.1f} deg)')
        ends[(s["layer"], key(s["a"]))].append((i, "a"))
        ends[(s["layer"], key(s["b"]))].append((i, "b"))

    pad_at = defaultdict(list)
    for p in pads:
        pad_at[p["net"]].append(p)

    def on_pad(pt, net):
        return [p for p in pad_at.get(net, []) if dist(p["p"], pt) <= max(p["w"], p["h"]) / 2]

    for s in segs:
        if POWER.search(s["net"] or "") or GROUND.search(s["net"] or ""):
            if s["w"] < a.power_min - 1e-6:
                touching = on_pad(s["a"], s["net"]) + on_pad(s["b"], s["net"])
                neck = s["len"] <= 1.5 and any(min(p["w"], p["h"]) < a.power_min for p in touching)
                if not neck:
                    flags["thin power track"].append(f'{s["net"]} {s["layer"]} {s["w"]:.2f} mm at {fmt(s["a"])}')

    via_pts = {key(v["p"]) for v in vias}
    pad_pts = {key(p["p"]) for p in pads}

    def vec(s, end):
        if s["len"] < 1e-9:
            return None
        p, q = (s["a"], s["b"]) if end == "a" else (s["b"], s["a"])
        return ((q[0] - p[0]) / s["len"], (q[1] - p[1]) / s["len"])

    bends = defaultdict(int)
    for (layer, pt), lst in ends.items():
        if len(lst) != 2 or pt in via_pts:
            continue
        (i, ei), (j, ej) = lst
        si, sj = segs[i], segs[j]
        vi, vj = vec(si, ei), vec(sj, ej)
        if not vi or not vj:
            continue
        ang = math.degrees(math.acos(max(-1, min(1, vi[0] * vj[0] + vi[1] * vj[1]))))
        if ang < 179.5:
            bends[si["net"]] += 1
        if ang < 1:
            flags["track doubles back on itself"].append(f'{si["net"]} {layer} at {fmt(pt)}')
        elif ang < 89.5:
            flags["acute corner"].append(f'{si["net"]} {layer} at {fmt(pt)} ({ang:.0f} deg)')
        elif ang > 179.5 and abs(si["w"] - sj["w"]) < 1e-6 and pt not in pad_pts:
            flags["redundant vertex"].append(f'{si["net"]} {layer} at {fmt(pt)}')

    for s in segs:
        if s["len"] >= a.jog:
            continue
        if all(len(ends[(s["layer"], key(s[e]))]) == 2 and key(s[e]) not in via_pts
               and key(s[e]) not in pad_pts for e in ("a", "b")):
            flags["short jog"].append(f'{s["net"]} {s["layer"]} {s["len"]:.2f} mm at {fmt(s["a"])}')

    via_count = defaultdict(int)
    for v in vias:
        via_count[v["net"]] += 1
        here = [(lay, lst) for (lay, pt), lst in ends.items() if pt == key(v["p"]) and lst]
        layers = {lay for lay, _ in here}
        if len(layers) == 1 and sum(len(lst) for _, lst in here) >= 2:
            flags["via changes no layer"].append(f'{v["net"]} at {fmt(v["p"])} (tracks on {layers.pop()} only)')

    if a.bottom_max > 0:
        bottom = [i for i, s in enumerate(segs) if s["layer"] == "B.Cu"]
        parent = {i: i for i in bottom}

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for (layer, pt), lst in ends.items():
            if layer == "B.Cu":
                for (i, _), (j, _) in zip(lst, lst[1:]):
                    parent[find(i)] = find(j)
        runs = defaultdict(list)
        for i in bottom:
            runs[find(i)].append(i)
        for members in runs.values():
            length = sum(segs[i]["len"] for i in members)
            if length > a.bottom_max:
                s = segs[members[0]]
                flags["long bottom-layer run"].append(f'{s["net"]} {length:.1f} mm from {fmt(s["a"])}')

    # ---------------- critical nets ----------------
    extra = [c.strip() for c in a.critical.split(",") if c.strip()]
    routed = defaultdict(float)
    for s in segs:
        routed[s["net"]] += s["len"]
    worst_ratio = 0.0
    crit = sorted(n for n in by_net if n and not GROUND.search(n)
                  and (POWER.search(n) or any(fnmatch.fnmatchcase(n, c) for c in extra)))
    for net in crit:
        shortest = sum(d for _, _, d in tree.get(net, []))
        conns = max(1, len(by_net[net]) - 1)
        if routed[net] == 0 or shortest == 0:
            continue
        ratio = routed[net] / shortest
        bpc = bends[net] / conns
        if ratio < 0.9:
            metrics.append(f"critical {net}: partly routed or in a pour, not judged")
            continue
        worst_ratio = max(worst_ratio, ratio)
        metrics.append(f"critical {net}: routed {routed[net]:.1f} mm / shortest {shortest:.1f} mm "
                       f"= {ratio:.2f}, {bpc:.1f} bends per connection, {via_count[net]} vias")
        if ratio > a.meander:
            flags["critical net longer than it needs to be"].append(f"{net}: {ratio:.2f} x shortest")
        if bpc > a.bends:
            flags["critical net with too many bends"].append(f"{net}: {bpc:.1f} per connection")

    drc = {}
    if a.drc:
        d = json.load(open(a.drc, encoding="utf-8"))
        drc = dict(drc_errors=sum(1 for v in d.get("violations", []) if v.get("severity") == "error"),
                   unconnected=len(d.get("unconnected_items", [])),
                   parity=len(d.get("schematic_parity", [])))
        metrics.append("DRC: {drc_errors} errors, {unconnected} unconnected, {parity} parity".format(**drc))
    if a.log:
        names = ["off-angle segment", "acute corner", "track doubles back on itself", "short jog",
                 "redundant vertex", "via changes no layer", "thin power track", "long bottom-layer run",
                 "decoupling cap far from its pin", "decoupling cap on the other side",
                 "critical net longer than it needs to be", "critical net with too many bends"]
        row = dict(date=datetime.date.today().isoformat(), board=os.path.basename(a.board), label=a.label,
                   footprints=len(fps), pads=len(pads), nets=len(by_net),
                   airwire_mm=round(total), crossings=n_cross, segments=len(segs), vias=len(vias),
                   worst_critical_ratio=round(worst_ratio, 2),
                   drc_errors=drc.get("drc_errors", ""), unconnected=drc.get("unconnected", ""),
                   flags_total=sum(len(v) for v in flags.values()))
        row.update({n.replace(" ", "_"): len(flags.get(n, [])) for n in names})
        new = not os.path.exists(a.log)
        with open(a.log, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)

    print(a.board)
    print(f"  {len(segs)} segments, {n_arcs} arcs, {len(vias)} vias, "
          f"{len({s['net'] for s in segs})} routed nets")
    for m in metrics:
        print("  " + m)
    if not flags:
        print("  no flags")
        return 0
    for name, items in flags.items():
        print(f"  {name}: {len(items)}")
        for it in items[:15]:
            print(f"    {it}")
        if len(items) > 15:
            print(f"    ... {len(items) - 15} more")
    return 1


if __name__ == "__main__":
    sys.exit(main())
