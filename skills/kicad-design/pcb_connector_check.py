"""Check which way each cable connector on a KiCad board faces, and what is in the plug's path.

Usage (KiCad's own python, which has pcbnew):
    python pcb_connector_check.py board.kicad_pcb [--refs J1,J2] [--reach 10] [--dir J5=90]

DRC cannot see this: a right-angle connector's footprint is a row of pads and two hold-down
tabs, and nothing in the copper says where the plug enters. A connector turned to face into
the board passes every rule.

For every footprint whose reference starts with J (or those in --refs):
  - the mating direction is taken from the footprint: for a right-angle wire-to-board header
    with hold-down tabs (pads named MP, or pads with no number), the plug enters on the tab
    side, so the direction runs from the signal pads to the tabs. Check this once against the
    manufacturer's drawing for each connector family you use (true for Molex Pico-Lock 504050
    and JST SH SM..B-SRSS-TB);
  - a connector with no tabs (terminal blocks, barrel jacks, pin sockets, vertical headers)
    has no such rule. Give its direction with --dir REF=degrees (0 = +x, 90 = +y, the board
    file's axes), or it is listed as "check by hand";
  - from the mouth, the path is followed outward: it must leave the board within --reach mm,
    and no other part on the same side may have its courtyard in the path.
It also prints where pin 1 is, so two boards can be compared.
Exit code 0 when nothing is flagged, 1 otherwise. A flag is a thing to look at.
"""
import argparse
import math
import sys

import pcbnew

mm = pcbnew.ToMM
MM = pcbnew.FromMM


def centroid(pads):
    return (sum(mm(p.GetPosition().x) for p in pads) / len(pads), sum(mm(p.GetPosition().y) for p in pads) / len(pads))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("board")
    ap.add_argument("--refs", default="")
    ap.add_argument("--reach", type=float, default=10.0, help="the board edge must be within this many mm of the mouth")
    ap.add_argument("--dir", action="append", default=[], help="REF=degrees for a connector with no hold-down tabs")
    a = ap.parse_args()
    b = pcbnew.LoadBoard(a.board)
    outline = pcbnew.SHAPE_POLY_SET()
    if not b.GetBoardPolygonOutlines(outline, True):
        sys.exit("no closed board outline")
    given = {k: float(v) for k, v in (d.split("=") for d in a.dir)}
    refs = [r for r in a.refs.split(",") if r]
    flags = 0
    print(a.board)
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        ref = f.GetReference()
        if (refs and ref not in refs) or (not refs and not ref.startswith("J")):
            continue
        sig = [p for p in f.Pads() if p.GetNumber().isdigit() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
        tabs = [p for p in f.Pads() if not p.GetNumber().isdigit() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
        if not sig:
            continue
        side = "back" if f.IsFlipped() else "front"
        sx, sy = centroid(sig)
        p1 = next((p for p in sig if p.GetNumber() == "1"), sig[0])
        head = "  %-6s %s, %s, pin 1 at (%.2f, %.2f)" % (ref, str(f.GetFPID().GetLibItemName())[:44], side,
                                                        mm(p1.GetPosition().x), mm(p1.GetPosition().y))
        if ref in given:
            ang = math.radians(given[ref])
            dx, dy = math.cos(ang), math.sin(ang)
            mx, my = sx, sy
        elif tabs:
            mx, my = centroid(tabs)
            n = math.hypot(mx - sx, my - sy)
            if n < 0.5:
                print(head + "\n         tabs are in line with the pins: check by hand, or give --dir %s=degrees" % ref)
                continue
            dx, dy = (mx - sx) / n, (my - sy) / n
        else:
            print(head + "\n         no hold-down tabs: check by hand, or give --dir %s=degrees" % ref)
            continue
        # half-width of the plug's path: the pin row, plus 1 mm each side
        px, py = -dy, dx
        half = max(abs((mm(p.GetPosition().x) - sx) * px + (mm(p.GetPosition().y) - sy) * py) for p in sig) + 1.0
        # follow the path outward from the mouth
        edge = None
        t = 0.0
        while t <= a.reach:
            if not outline.Contains(pcbnew.VECTOR2I(MM(mx + dx * t), MM(my + dy * t))):
                edge = t
                break
            t += 0.1
        length = edge if edge is not None else a.reach
        cy_layer = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
        blockers = {}
        for g in b.GetFootprints():
            if g is f or g.GetReference() == ref or g.IsFlipped() != f.IsFlipped():
                continue
            cy = g.GetCourtyard(cy_layer)
            if cy.OutlineCount() == 0:
                continue
            t = 0.3
            while t <= length:
                w = -half
                while w <= half:
                    if cy.Contains(pcbnew.VECTOR2I(MM(mx + dx * t + px * w), MM(my + dy * t + py * w))):
                        blockers.setdefault(g.GetReference(), t)
                    w += 0.25
                if g.GetReference() in blockers:
                    break
                t += 0.1
        deg = math.degrees(math.atan2(dy, dx)) % 360
        line = "         plug enters from %.0f deg; board edge %s from the mouth" % (
            deg, ("%.1f mm" % edge) if edge is not None else "not within %.0f mm" % a.reach)
        bad = []
        if edge is None:
            bad.append("FACES INTO THE BOARD: no board edge within %.0f mm of the mouth" % a.reach)
        if blockers:
            bad.append("IN THE PLUG'S PATH: " + ", ".join("%s at %.1f mm" % kv for kv in sorted(blockers.items(), key=lambda kv: kv[1])))
        print(head + "\n" + line)
        for m in bad:
            print("         " + m)
        flags += len(bad)
    print("  no flags" if not flags else "  %d flag(s)" % flags)
    sys.exit(1 if flags else 0)


if __name__ == "__main__":
    main()
