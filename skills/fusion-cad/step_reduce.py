"""Reduce a supplier's STEP model of an electronics board before it is uploaded to CAD.

    python step_reduce.py IN.step                  # report only: how many solids at each size
    python step_reduce.py IN.step OUT.step         # keep solids 3 mm or larger
    python step_reduce.py IN.step OUT.step --min 5 # keep solids 5 mm or larger
    python step_reduce.py IN.step OUT.step --name "ECJ-0004 DC barrel jack"
                                                   # also name the top-level product
    python step_reduce.py IN.step OUT.step --min 0 --name "..."   # rename only

A board model often holds thousands of solids (every passive, chip and pad). This drops
each part whose solid is smaller than the limit in its largest direction, and every
sub-assembly left empty. The solids that are kept are not changed: geometry, colours and
positions are the supplier's.

The file is read as text (ISO 10303-21), with no CAD kernel, so a file of 100 MB needs
about 1 GB of memory and a few seconds. Python 3 standard library only.

Written for STEP files with one solid per part in an assembly tree (KiCad, FreeCAD and
most ECAD exports). A file that is a single part with many solids is reported and left
alone.

--name sets the name of the top-level product. The CAD tool names the uploaded design's root
component from it, not from the file name, so this is how the design gets its PN name.
"""
import collections
import re
import sys

REF = re.compile(r"#(\d+)")
POINT = re.compile(r"\(([^()]*)\)\s*\)\s*$")


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    limit = 3.0
    if "--min" in argv:
        limit = float(argv[argv.index("--min") + 1])
        args.remove(argv[argv.index("--min") + 1])
    name = None
    if "--name" in argv:
        name = argv[argv.index("--name") + 1]
        args.remove(name)
    if not args:
        sys.exit(__doc__)
    src = args[0]
    dst = args[1] if len(args) > 1 else None

    text = open(src, encoding="latin-1").read()
    start = text.index("DATA;") + 5
    end = text.rindex("ENDSEC;")
    head, tail = text[:start], text[end:]
    ent, order = {}, []
    for chunk in text[start:end].split(";\n"):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = re.match(r"#(\d+)\s*=\s*(.*)", chunk, re.S)
        ent[int(m.group(1))] = m.group(2)
        order.append(int(m.group(1)))
    del text

    def refs(k):
        return [int(x) for x in REF.findall(ent[k])]

    kind = {k: re.match(r"\(?\s*([A-Z_0-9]+)", ent[k]).group(1) for k in order}
    by = collections.defaultdict(list)
    for k, t in kind.items():
        by[t].append(k)

    if name:
        child_pds = {refs(u)[1] for u in by["NEXT_ASSEMBLY_USAGE_OCCURRENCE"]}
        quoted = "'" + name.replace("'", "''") + "'"
        for pd in by["PRODUCT_DEFINITION"]:
            if pd in child_pds:
                continue
            product = refs(refs(pd)[0])[0]
            ent[product] = re.sub(r"^PRODUCT\s*\(\s*'(?:[^']|'')*'\s*,\s*'(?:[^']|'')*'",
                                  f"PRODUCT({quoted},{quoted}", ent[product])
            print(f"Top-level product #{product} named {name}")

    def size(brep):
        """Extent of a solid in x, y, z, from its vertices."""
        seen, stack = {brep}, [brep]
        lo, hi = [1e9] * 3, [-1e9] * 3
        while stack:
            k = stack.pop()
            if kind[k] == "VERTEX_POINT":
                xyz = [float(v) for v in POINT.search(ent[refs(k)[0]]).group(1).split(",")]
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], xyz[i]), max(hi[i], xyz[i])
                continue
            for r in refs(k):
                if r not in seen:
                    seen.add(r)
                    stack.append(r)
        return max(hi[i] - lo[i] for i in range(3))

    # each part: its product definition, its solids and its largest dimension
    rep_solids = {a: [r for r in refs(a) if kind[r] == "MANIFOLD_SOLID_BREP"]
                  for a in by["ADVANCED_BREP_SHAPE_REPRESENTATION"]}
    parts = []
    for sdr in by["SHAPE_DEFINITION_REPRESENTATION"]:
        pds, rep = refs(sdr)[:2]
        if rep in rep_solids:
            solids = rep_solids[rep]
            parts.append((max((size(b) for b in solids), default=0.0), refs(pds)[0], solids))
    print(f"{len(parts)} parts with solids in {src}")
    for t in (1, 2, 3, 4, 5, 8, 12):
        print(f"  {sum(1 for p in parts if p[0] >= t):6d} are {t} mm or larger")
    if not dst:
        return
    if len(parts) < 2 or limit <= 0:
        if not name:
            sys.exit("One part only: nothing to drop by part. Simplify this model in the CAD tool.")
        with open(dst, "w", encoding="latin-1", newline="\n") as f:
            f.write(head + "\n")
            for k in order:
                f.write(f"#{k} = {ent[k]};\n")
            f.write(tail)
        print(f"Renamed only; wrote {dst}")
        return

    # mark what goes: small parts, then sub-assemblies left with nothing in them
    gone, dropped = set(), set()

    def drop(pd):
        dropped.add(pd)
        formation = refs(pd)[0]
        gone.update((pd, formation, refs(formation)[0]))

    for biggest, pd, solids in parts:
        if biggest < limit:
            drop(pd)
            gone.update(solids)
    children = collections.defaultdict(list)
    for usage in by["NEXT_ASSEMBLY_USAGE_OCCURRENCE"]:
        parent, child = refs(usage)[:2]
        children[parent].append(child)
    changed = True
    while changed:
        changed = False
        for parent, kids in children.items():
            if parent not in dropped and all(k in dropped for k in kids):
                drop(parent)
                changed = True

    # everything that refers to something marked goes too
    used_by = collections.defaultdict(list)
    for k in order:
        for r in refs(k):
            used_by[r].append(k)
    stack = list(gone)
    while stack:
        for parent in used_by.get(stack.pop(), ()):
            if parent not in gone:
                gone.add(parent)
                stack.append(parent)

    # keep what the remaining top-level entities still reach
    keep = {k for k in order if k not in gone and not used_by.get(k)}
    stack = list(keep)
    while stack:
        k = stack.pop()
        for r in refs(k):
            if r in gone:
                sys.exit(f"Stopped, nothing written: #{k} ({kind[k]}) still needs #{r} ({kind[r]}).")
            if r not in keep:
                keep.add(r)
                stack.append(r)

    with open(dst, "w", encoding="latin-1", newline="\n") as f:
        f.write(head + "\n")
        for k in order:
            if k in keep:
                f.write(f"#{k} = {ent[k]};\n")
        f.write(tail)
    solids_kept = sum(1 for k in keep if kind[k] == "MANIFOLD_SOLID_BREP")
    print(f"Kept {solids_kept} solids of {len(by['MANIFOLD_SOLID_BREP'])} "
          f"(limit {limit:g} mm); wrote {dst}")


if __name__ == "__main__":
    main(sys.argv)
