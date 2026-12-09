"""Check a cable's pin order between two KiCad boards, for a straight and for a reversed cable.

Usage (KiCad's own python, which has pcbnew):
    python cable_check.py boardA.kicad_pcb:J101 boardB.kicad_pcb:J1 --wiring reversed
        --supply PORT_12V,VIN12 [--ground GND] [--same PORT_12V=VIN12,P1_SCL=SCL]

Each board is checked alone by ERC and DRC; nothing checks the two ends of a cable against each
other. A bought cable assembly is wired either pin 1 to pin 1 (straight) or pin 1 to pin N
(reversed): read which from the cable's own drawing, or measure a cable.

The script reads the net on every pin of the two connectors and prints, for both wirings, what
meets what. Net names are compared without their sheet path; --same lists names that are the
same signal under two names. For each pin pair:
  ok        supply to supply, ground to ground, or the same signal;
  SWAPPED   two different signals meet: the link does not work, nothing is damaged;
  DANGER    a supply meets a signal, or a supply meets ground.
--wiring is the wiring you believe the cable has. Exit code 1 if that wiring is not all ok.
The other wiring is reported too: a design is safest when it is only SWAPPED there, never
DANGER, so that the wrong cable cannot damage anything (put the supply and ground pins where
they mirror each other).
"""
import argparse
import sys

import pcbnew


def pins(spec):
    path, ref = spec.rsplit(":", 1)
    b = pcbnew.LoadBoard(path)
    f = b.FindFootprintByReference(ref)
    if f is None:
        sys.exit("no %s on %s" % (ref, path))
    d = {}
    for p in f.Pads():
        if p.GetNumber().isdigit():
            d[int(p.GetNumber())] = p.GetNetname()
    return d


def base(net):
    return net.rsplit("/", 1)[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("a", help="board.kicad_pcb:REF")
    ap.add_argument("b", help="board.kicad_pcb:REF")
    ap.add_argument("--wiring", choices=("straight", "reversed"), required=True)
    ap.add_argument("--supply", default="", help="net names (without sheet path) that are supplies")
    ap.add_argument("--ground", default="GND")
    ap.add_argument("--same", default="", help="A=B pairs: one signal under two names")
    o = ap.parse_args()
    A, B = pins(o.a), pins(o.b)
    if sorted(A) != sorted(B):
        sys.exit("the connectors do not have the same pins: %s, %s" % (sorted(A), sorted(B)))
    n = max(A)
    supply = {s for s in o.supply.split(",") if s}
    ground = {s for s in o.ground.split(",") if s}
    same = {}
    for pair in [q for q in o.same.split(",") if q]:
        x, y = pair.split("=")
        same[x] = y
        same[y] = x

    def kind(net):
        return "supply" if base(net) in supply else "ground" if base(net) in ground else "signal"

    def verdict(x, y):
        kx, ky = kind(x), kind(y)
        if kx != ky:
            return "DANGER" if "supply" in (kx, ky) else "SWAPPED"
        if kx == "ground":
            return "ok"
        return "ok" if base(x) == base(y) or same.get(base(x)) == base(y) else ("DANGER" if kx == "supply" else "SWAPPED")

    result = {}
    for wiring in ("straight", "reversed"):
        print("%s cable (pin 1 to pin %d):" % (wiring, 1 if wiring == "straight" else n))
        worst = "ok"
        for k in sorted(A):
            j = k if wiring == "straight" else n + 1 - k
            v = verdict(A[k], B[j])
            if v == "DANGER" or (v == "SWAPPED" and worst == "ok"):
                worst = v
            print("  %2d %-26s -> %2d %-26s %s" % (k, A[k] or "(none)", j, B[j] or "(none)", v))
        result[wiring] = worst
        print("  => %s" % {"ok": "every pin meets its counterpart",
                           "SWAPPED": "does not work, nothing is damaged",
                           "DANGER": "a supply lands on a signal or on ground"}[worst])
    other = "reversed" if o.wiring == "straight" else "straight"
    print("the cable is taken to be %s: %s. With a %s cable instead: %s." % (o.wiring, result[o.wiring], other, result[other]))
    sys.exit(0 if result[o.wiring] == "ok" else 1)


if __name__ == "__main__":
    main()
