"""Measure placement and routing on a KiCad board: the faults DRC passes but a person would not draw.

Usage:
    python pcb_route_audit.py board.kicad_pcb [--critical "VSW,FB*,XTAL*"] [options]

Reads the .kicad_pcb file only (standard library, no KiCad needed). Works on a placed but
unrouted board too: the placement section needs only pads.

Placement (measured from pads):
  - decoupling: each capacitor of 1 uF or less between a power net and ground, distance from its pad
    to the nearest IC (U) pin on the same net (flagged over --decap-max), and on a 2-layer board
    whether it is on the IC's side;
  - switching regulators (an IC sharing a non-power net with an inductor, or named with
    --switcher): distance from the supply pin to the nearest input capacitor of any value
    (flagged over --input-cap-max);
  - airwires: total length of each net's shortest connection tree (ground nets left out, the
    pour joins them) and how many of those connections cross. Lower is better; compare
    placements with these two numbers.
Routing style:
  - off-angle segments (not 0, 45 or 90 degrees), acute corners, tracks that double back,
    vias that change no layer (vias of a net with a pour are left out: they may join it),
    through-hole pads joined solid to a pour (they are soldered by hand and need thermal
    reliefs);
  - counted but not flagged, as tidy-up: short jogs (a short sideways step between parallel
    runs) and redundant vertices;
  - thin power tracks, only when --power-min is given (set it from the current the rail
    carries; a short neck into a smaller pad is allowed);
  - on a 2-layer board, how much track is on the bottom layer; runs over --bottom-max mm are
    flagged only when it is given (for a board designed with a ground-plane bottom layer).
Critical nets (power nets, plus every net matched by --critical):
  - routed length against the shortest connection tree, bends per connection and vias.
    Reported for comparing attempts on the same board; flagged only when --meander or
    --bends is given.

Calibration (2026-12-08): 11 professional KiCad boards (Olimex, PSLab, Great Scott Gadgets,
Espressif, Framework, Antmicro) against 1,069 PCBench hobby boards. Decoupling distance
separated them (median 2.3 mm against 3.7 mm; a typical professional board has 90 % of its
caps within 3.4 mm). Seven professional switching regulators had their input capacitor
1.9-3.3 mm from the supply pin. Professional boards routed longer than hobby boards (1.2-1.6 x
shortest), bent more (3-8 per connection), used more vias, ran 0.25 mm power tracks on
light rails and put about half their track on the bottom layer of 2-layer boards, so those
numbers are not judged by default. Off-angle tracks, acute corners and tracks that double
back are rare on both (under 1 per 100 corners).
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
POWER = re.compile(r"(^|/)[+-]|VCC|VDD|VIN|VBAT|VBUS|VSYS|VMOT|PWR|(^|/)V\d", re.I)
IC_REF = re.compile(r"^(U\d+|U_[A-Z0-9_]+|IC\d+)$")  # U1, U_BUCK, IC3; not UEXT1 or USB1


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
                while text[i - 1] == "\\":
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
            zc = re.search(r"\(zone_connect\s+(\d)\)", pb)
            fp["pads"].append(dict(p=(x, y), w=float(sz[1]), h=float(sz[2]),
                                   net=net_of(pb, names), ref=fp["ref"], layer=layer,
                                   tht=bool(re.match(r'\(pad\s+"[^"]*"\s+thru_hole', pb)),
                                   smd=bool(re.match(r'\(pad\s+"[^"]*"\s+smd', pb)),
                                   zone_connect=zc[1] if zc else ""))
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
    ap.add_argument("--power-min", type=float, default=0, help="min power/ground track width, mm (0 = off)")
    ap.add_argument("--jog", type=float, default=0.25, help="shortest piece between bends, mm")
    ap.add_argument("--decap-max", type=float, default=4.0, help="max decoupling cap to IC pin, mm")
    ap.add_argument("--input-cap-max", type=float, default=3.5,
                    help="max switching regulator input cap to its supply pin, mm")
    ap.add_argument("--switcher", default="", help="comma list of switching regulator refs, added to "
                    "those found (an IC sharing a non-power net with an inductor)")
    ap.add_argument("--bottom-max", type=float, default=0, help="max bottom-layer run, mm (0 = off)")
    ap.add_argument("--meander", type=float, default=0, help="max routed/shortest length, critical nets (0 = off)")
    ap.add_argument("--bends", type=float, default=0, help="max bends per connection, critical nets (0 = off)")
    ap.add_argument("--drc", help="kicad-cli DRC report in JSON (pcb drc --format json) to add its counts")
    ap.add_argument("--log", help="CSV file to append one row of results to (attempts log)")
    ap.add_argument("--label", default="", help="name of this attempt in the log, e.g. 'B: regulator left'")
    a = ap.parse_args()
    text = open(a.board, encoding="utf-8").read()
    segs, vias, fps, n_arcs = parse(text)
    n_cu = len(re.findall(r'\(\d+\s+"[^"]+\.Cu"\s+(?:signal|power|mixed|jumper)', text)) or 2
    pads = [p for fp in fps for p in fp["pads"] if p["net"]]
    flags = defaultdict(list)
    metrics = []

    # ---------------- placement ----------------
    ic_pads = defaultdict(list)
    for p in pads:
        if IC_REF.match(p["ref"]):
            ic_pads[p["net"]].append(p)
    decap_d = []
    for fp in fps:
        if not re.match(r"^C[A-Z_]*\d", fp["ref"]) or len(fp["pads"]) != 2:
            continue
        f = farads(fp["value"])
        nets = [p["net"] for p in fp["pads"]]
        gnd = [p for p in fp["pads"] if GROUND.search(p["net"] or "")]
        sig = [p for p in fp["pads"] if p["net"] and not GROUND.search(p["net"])]
        if f is None or f > 1.0e-6 or len(gnd) != 1 or len(sig) != 1 or not POWER.search(sig[0]["net"]):
            continue
        targets = ic_pads.get(sig[0]["net"], [])
        if not targets:
            continue
        t = min(targets, key=lambda q: dist(q["p"], sig[0]["p"]))
        d = dist(t["p"], sig[0]["p"])
        decap_d.append(d)
        if d > a.decap_max:
            flags["decoupling cap far from its pin"].append(
                f'{fp["ref"]} {fp["value"]} on {sig[0]["net"]}: {d:.1f} mm from {t["ref"]}')
        if t["layer"] != fp["layer"] and n_cu == 2:
            flags["decoupling cap on the other side"].append(f'{fp["ref"]} vs {t["ref"]}')

    # switching regulators: the input capacitor (any value) must sit at the supply pin
    # power inductors only (a value in uH or mH): ferrite beads and RF inductors are not switchers
    ind_nets = {p["net"] for fp in fps if re.match(r"^L[A-Z_]*\d", fp["ref"])
                and (re.search(r"\d\s*[uµm]H", fp["value"], re.I)
                     or re.match(r"\s*\d+([.,]\d+)?\s*[uµm](\d|\b)", fp["value"], re.I))
                for p in fp["pads"] if p["net"]}
    named = [x.strip() for x in a.switcher.split(",") if x.strip()]
    two_pad_caps = [fp for fp in fps if re.match(r"^C[A-Z_]*\d", fp["ref"]) and len(fp["pads"]) == 2]
    bulk_nets = set()  # nets with a capacitor of 1 uF or more to ground: candidate supply inputs
    for c in two_pad_caps:
        f = farads(c["value"])
        g = [p for p in c["pads"] if GROUND.search(p["net"] or "")]
        if f and f >= 1e-6 and len(g) == 1:
            bulk_nets |= {p["net"] for p in c["pads"] if p is not g[0] and p["net"]}
    for ic in fps:
        if not IC_REF.match(ic["ref"]):
            continue
        nets = {p["net"] for p in ic["pads"] if p["net"]}
        sw = {n for n in nets & ind_nets if not POWER.search(n) and not GROUND.search(n)}
        if not sw and not any(fnmatch.fnmatchcase(ic["ref"], x) for x in named):
            continue
        supply = {n for n in nets - ind_nets if n in bulk_nets and not GROUND.search(n)}
        supply = {n for n in supply if POWER.search(n)} or supply  # a named rail first
        best = None
        for c in two_pad_caps:
            g = [p for p in c["pads"] if GROUND.search(p["net"] or "")]
            v = [p for p in c["pads"] if p["net"] in supply]
            if len(g) != 1 or len(v) != 1:
                continue
            pin = min((p for p in ic["pads"] if p["net"] == v[0]["net"]), key=lambda q: dist(q["p"], v[0]["p"]))
            d = dist(pin["p"], v[0]["p"])
            if best is None or d < best[0]:
                best = (d, c, v[0]["net"])
        if best is None:
            metrics.append(f'switching regulator {ic["ref"]}: no input capacitor found (name it in the intent list)')
            continue
        metrics.append(f'switching regulator {ic["ref"]}: input cap {best[1]["ref"]} {best[1]["value"]} '
                       f'{best[0]:.1f} mm from its {best[2]} pin')
        if best[0] > a.input_cap_max:
            flags["switching regulator input cap far from its pin"].append(
                f'{ic["ref"]}: {best[1]["ref"]} {best[1]["value"]} {best[0]:.1f} mm from its {best[2]} pin')

    # through-hole pads are soldered by hand: a solid joint to a pour sinks the iron's heat
    solid, poured = set(), set()
    for zb in blocks(text, "zone"):
        nm = re.search(r'\(net_name\s+"([^"]*)"', zb)
        znet = nm[1] if nm else net_of(zb, {})
        cp = re.search(r"\(connect_pads\s*(yes|no|thru_hole_only)?", zb)
        poured.add(znet)
        if cp and cp[1] == "yes":
            solid.add(znet)
    for fp in fps:
        if any(p.get("smd") for p in fp["pads"]) or re.match(r"^(H|MH)\d", fp["ref"]):
            continue  # a surface-mount part (its through-hole pads are thermal vias or shell pins)
        hits = [p for p in fp["pads"] if p.get("tht") and p["net"] and p["net"] in poured
                and (p["zone_connect"] == "2" or (p["net"] in solid and p["zone_connect"] not in ("0", "1")))]
        if hits:
            flags["through-hole pad joined solid to a pour"].append(
                f'{fp["ref"]}: {len(hits)} pad(s) on {", ".join(sorted({p["net"] for p in hits}))}')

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
    decap_med = sorted(decap_d)[len(decap_d) // 2] if decap_d else 0
    metrics.append(f"placement: {len(fps)} footprints, airwires {total:.0f} mm, {n_cross} crossings, "
                   f"{len(decap_d)} decoupling caps (median {decap_med:.1f} mm, worst "
                   f"{max(decap_d, default=0):.1f} mm)")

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
            if a.power_min > 0 and s["w"] < a.power_min - 1e-6:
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

    # a jog is a short sideways step between two parallel runs (a Z); a short 45-degree
    # chamfer between runs at right angles is a corner, not a jog
    for idx, s in enumerate(segs):
        if s["len"] >= a.jog or s["len"] < 1e-9:
            continue
        nb = []
        for e in ("a", "b"):
            lst = ends[(s["layer"], key(s[e]))]
            if len(lst) != 2 or key(s[e]) in via_pts or key(s[e]) in pad_pts:
                break
            (j, ej), = [x for x in lst if x[0] != idx] or [(None, None)]
            if j is None or not vec(segs[j], ej):
                break
            nb.append(vec(segs[j], ej))
        if len(nb) == 2 and abs(nb[0][0] * nb[1][0] + nb[0][1] * nb[1][1]) > 0.999:
            flags["short jog"].append(f'{s["net"]} {s["layer"]} {s["len"]:.2f} mm at {fmt(s["a"])}')

    zone_nets = set(re.findall(r'\(zone\s*\(net\s+"([^"]*)"', text)) | set(re.findall(r'\(net_name\s+"([^"]*)"', text))
    via_count = defaultdict(int)
    for v in vias:
        via_count[v["net"]] += 1
        if v["net"] in zone_nets:
            continue  # may join a pour on the other layer
        here = [(lay, lst) for (lay, pt), lst in ends.items() if pt == key(v["p"]) and lst]
        layers = {lay for lay, _ in here}
        if len(layers) == 1 and sum(len(lst) for _, lst in here) >= 2:
            flags["via changes no layer"].append(f'{v["net"]} at {fmt(v["p"])} (tracks on {layers.pop()} only)')

    if n_cu == 2:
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
        all_len = sum(s["len"] for s in segs) or 1
        bottom_len = sum(segs[i]["len"] for i in bottom)
        metrics.append(f"bottom layer: {100 * bottom_len / all_len:.0f} % of track length, "
                       f"{sum(1 for m in runs.values() if sum(segs[i]['len'] for i in m) > 10)} runs over 10 mm")
        for members in runs.values():
            length = sum(segs[i]["len"] for i in members)
            if a.bottom_max > 0 and length > a.bottom_max:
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
        if a.meander and ratio > a.meander:
            flags["critical net longer than it needs to be"].append(f"{net}: {ratio:.2f} x shortest")
        if a.bends and bpc > a.bends:
            flags["critical net with too many bends"].append(f"{net}: {bpc:.1f} per connection")

    # cosmetic: professional boards have dozens of these, so they are counted, not flagged
    tidy = {k: flags.pop(k) for k in ("short jog", "redundant vertex") if k in flags}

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
                 "switching regulator input cap far from its pin", "through-hole pad joined solid to a pour",
                 "critical net longer than it needs to be", "critical net with too many bends"]
        row = dict(date=datetime.date.today().isoformat(), board=os.path.basename(a.board), label=a.label,
                   copper_layers=n_cu, footprints=len(fps), pads=len(pads), nets=len(by_net),
                   airwire_mm=round(total), crossings=n_cross, decap_median_mm=round(decap_med, 2),
                   segments=len(segs), track_mm=round(sum(s["len"] for s in segs)), vias=len(vias),
                   worst_critical_ratio=round(worst_ratio, 2),
                   drc_errors=drc.get("drc_errors", ""), unconnected=drc.get("unconnected", ""),
                   flags_total=sum(len(v) for v in flags.values()))
        row.update({n.replace(" ", "_"): len(flags.get(n, tidy.get(n, []))) for n in names})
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
    if tidy:
        print("  tidy-up, not flagged: " + ", ".join(f"{k} {len(v)}" for k, v in tidy.items()))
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
