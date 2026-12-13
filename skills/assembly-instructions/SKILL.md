---
name: assembly-instructions
description: Write or update the assembly instruction for an in-house assembly as a picture-led guide in the style of flat-pack furniture instructions, with short callout IDs from the BOM, CAD renders for every step, and a buildability check against the CAD model. Use when an assembly needs an instruction before its first build, or when its design changes.
metadata:
  rev: A
  status: draft
---

# Assembly instructions

An assembly instruction a builder can follow from the pictures: written from the BOM, drawn
from the CAD model, and checked against that model before anyone builds from it. It carries
the assembly's part number and revision.

## Style: pictures first, little text

Write it like flat-pack furniture instructions: a builder should be able to follow the
pictures alone, and the text only adds what a picture cannot show (a temperature, an
orientation check).

1. **Callout IDs.** Give every BOM line a short callout: a class letter and a number, numbered
   within the class in the order the parts are first used.

   | Letter | Class | Examples |
   |---|---|---|
   | A | Custom parts: printed, machined, PCBs, and sub-assemblies built from another assembly instruction | base, lid, driver PCB |
   | B | Bought parts, other than hardware and wires | boards, modules, power supply, SD card |
   | H | Hardware | screws, nuts, washers, standoffs, heat-set inserts |
   | W | Wires, as built and ready to fit | Qwiic cable, harness W3 |

   The callout goes in the `ref` column of `bom.csv`, and the same callout is used in the
   parts gallery, every step, and every picture. The PN stays on the BOM; the steps use only
   the callout.
2. **Short names.** Every part has a short name of a few words, and it goes beside the callout
   wherever the part is used, so a step reads without the parts list: `M2x6 FH`, `M3x6 button
   head`, `M4x40 M-F standoff`, `M3 insert`, `0.5 mm2 ferrule`, `Loctite 243`, `limit switch`.
   Never just "screw". Keep the names in one file (e.g. `short_names.csv`, PN to name).
3. **Parts gallery** first: one card per callout with a picture, the callout, the label, and
   the quantity next to the picture.
   Show the pictures to scale within each class (hardware at 1:1, so an M3×25 is visibly
   longer than an M3×5), with no scale numbers on the page. A part with no CAD model gets a
   simple drawing at its approximate real size, not a photo from a supplier site.
4. **Wires first.** If any wire has to be built (each gets a simple diagram: its ends, the
   cable between them and the terminal on each end) (cut and stripped to length, connectors
   crimped or fitted), a wire section comes before the assembly steps: its own BOM of raw wire,
   connectors, crimps, ferrules and heat-shrink, then one card per W with its length, both
   ends and the build steps. In the assembly steps each built wire is then a W part like any
   other. A wire bought ready-made is still a W; the section then says there is nothing to build.
5. **Cover page first:** the title block, the list of appendices, and a large picture of the
   finished product. The parts start on the next page.
6. **As little text as possible,** and one font with one small set of sizes (title, step
   heading, body) on every page and appendix.
7. **Each step** has:
   - a large step number and a short title (a few words);
   - a parts line: quantity, callout and short name for each part, e.g. `1 × A3 rail
     adapter, 4 × H5 M6x25 FH`. The fasteners that hold a part go on the same line as that
     part, so the builder picks up the part and its hardware together;
   - a tools line, if the step needs a tool;
   - one or more CAD pictures. Prefer exploded views: wherever parts stack, nest or hide each
     other (a magnet on a shaft, a board on a mount, screws into a part), pull each part out
     along the way it goes in, and draw a dashed line from it back to where it fits. Use a
     top-down view for heat-set insert steps (less cluttered), with a small 3D view beside it
     to show which part it is. Use a close-up where the detail is small, with a small view
     beside it showing where on the unit it is. Show each cable's route from connector to
     connector;
   - callouts: one bubble per part with one leader to one instance, and a dot on every other
     place it goes. Leaders do not cross or touch each other;
   - at most two or three notes of a few words each, for what the picture cannot show
     ("Chip faces the magnet.", "Snug only (PLA)."). No paragraphs: if a note needs a
     sentence, the picture is missing something.
8. One colour per class, the same throughout the guide.
9. **Repeated sub-assemblies are built once.** When the same group of parts is built more
   than once (e.g. two identical brackets on rails), give it one detail step with a large
   `×N` badge and the quantities for one. Later steps fit it as a single part, e.g.
   `Group 1 ×2 (step 1)`, and do not show how to build it again.

## Writing it

1. Start from the assembly's lines in `bom.csv`. Every part on the BOM appears in exactly
   one step, by callout and quantity.
2. Order the steps the way a person builds it: sub-assemblies first, then fasteners, then
   anything that blocks access to earlier work. Plug in a cable before the part that covers
   its connector.
3. One action per step, in the imperative ("Press the inserts flush.").
4. Add a setting wherever one matters: torque, temperature, orientation, glue cure time.
5. Add a check wherever a mistake is likely or hard to undo: orientation, polarity, cable
   routing, a part that cannot be reached later.
6. Render every step from the CAD, showing only the parts fitted so far (Fusion: turn later
   components off; for an exploded view move the step's parts along their insertion direction
   for the picture only, record each part's start and end point for the dashed line, then close
   the design without saving; Onshape: exploded views). A photo of the real unit replaces a
   render after the first build, where it is clearer.
7. **Where a dimension matters** (a pitch, a height that must match across columns), the
   check in the traveller measures the result with a stated limit. A jig may be offered to make
   it easy, but how the builder gets there is up to them.
8. List tools, consumables and safety notes in "Before you start". Set-up tools (a computer, an
   SD card reader) count as tools.
9. Set `rev` to the assembly's revision. Leave `time_estimate` blank until a build has been
   timed; then fill it in from the build record. Do not guess it.

Keep the guide's data in one file (`steps.json`: callouts, steps, cables) and generate the
page and its PDF from it, so a change is made once.

## Checking it in the CAD model

The design-for-x skill holds the rules to design by (assembly path, service, tool access);
these checks confirm they were met. An agent runs them against the CAD model before the
instruction goes to review,
replaying the build step by step (show only the parts fitted so far), and reports every
failure:

1. **Order.** Each part is joined only to parts fitted in earlier steps.
2. **Insertion path.** Sweep each part from outside the assembly along its insertion direction.
   It must not hit anything already fitted.
3. **Tool access.** At every screw and insert, place a temporary tool envelope along its axis,
   at the depth where the fastener is fully home. It must not hit anything already fitted, and
   a heated part of a tool must stay at least 2 mm from plastic. Use the real tool's measured
   size, kept with the tool in the equipment list (design-for-x skill, Tool access). Where a tool is not measured, use these defaults and report the result as
   unconfirmed: screwdriver shaft Ø4 × 100 mm, handle Ø25; insert iron: tip Ø6 reaching 19 mm
   beyond the heater, heater Ø12 above it.
4. **Connectors and openings.** Place a mating-plug envelope in front of every connector, and
   the card or plug path through every opening. It must not hit the housing or other parts.
5. **Cables.** Sketch each cable's route from connector to connector, through its notches and
   below the rims. The route plus plug allowance must fit the cable's length.
6. **Closing.** A final interference check with the cable and plug envelopes in place: lids
   and covers close.
7. **Instruction against BOM.** Every BOM line is in exactly one step, and quantities add up (a repeated sub-assembly counts ×N).
8. **Pictures.** Every step has a render from this replay.

These checks are only as good as the models: a connector on an unconfirmed OTS model is an
unconfirmed result. Hands, cable stiffness and awkward angles are not modelled; the first
build is still the final check, and what it finds goes in the build record.

## Review

1. Someone who did not write it builds a unit from it, or walks through it step by step
   against the CAD model.
2. Fix every step they had to ask about.
3. The instruction is approved together with the BOM it was written from.

## When the design changes

The instruction carries the assembly's revision. A change to the assembly's BOM or build
order updates the instruction, its callouts and its pictures in the same change.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-006 for every in-house assembly (`PPP-A-NNNN`). The form is SOP-006-A04. The
instruction is approved with the BOM at G2 (SOP-004), or through a change request after release
(SOP-001); a change to the BOM or the build order updates it in the same pull request.

The assembly instruction is the build document: one controlled document carrying the
assembly's PN and revision, with numbered appendices as separate files, all flat in
`03_build_package/`:

| File | Contents |
|---|---|
| `<PN>_assembly_instructions_rev_<X>.pdf` | The assembly instruction |
| `<PN>-A01_bom_rev_<X>.csv` | Bill of materials for the purchaser (see BOM columns below) |
| `<PN>-A02_make_files_rev_<X>.zip` | Files to make the custom parts: STL for printed parts, drawings, Gerbers for PCBs |
| `<PN>-A03_test_rev_<X>.pdf` | What to check: incoming, in-process and final checks; each test with a one-line brief, then in full; analyses |
| `<PN>-A04_traveller_rev_<X>.pdf` and `.csv` | Build traveller, one per unit |
| `<PN>-A05_incoming_rev_<X>.pdf` and `.csv` | Incoming inspection record, one per delivery |
| `<PN>-A06_software_rev_<X>.zip` | Released software or firmware, once it has passed its tests (not frozen at G2) |

Add further appendices (A07 …) only when a product needs them.

**File names** carry the revision, and once released the release date: drafts are
`<PN>-A01_bom_rev_A.csv`; released files (and the files inside A02) are
`<PN>-A01_bom_rev_A_261126.csv` (YYMMDD, no time: a revision does not change twice in a day).

**One revision for the whole document.** The appendices share the build document's revision
and date. Any change to any appendix (a BOM line, a make file, a check, the traveller)
changes the whole document: the date (and, after release, the revision letter) changes on the
instruction and on every appendix together, in the same PR (SOP-001), even when the
instruction's own text did not change. Before release, while the first units are built from
the approved design, fixes keep the letter (SOP-002 section 5).

**Status** in the title block is `Draft`, `Approved for build` (after G2) or `Released` (at
G3, with the date in the file names).

**Title block, the same on every document and form:** title, document number (`<PN>` or
`<PN>-A<nn>`), rev, assembly name and number, status, date, approval, design source (the top
assembly's CAD milestone). Short values only. Every appendix's title says what
it is ("A04 Build traveller (one per unit)"), not only its number. The design source in each
title block is the top-level assembly only (e.g. its Fusion milestone `<PN> rev <X>`), not
every part. Sources (instruction steps,
pictures, BOM data, CAD exports) live in `02_design/`, and the document is generated from them;
people read the generated files.

**BOM (A01):** one BOM per assembly. Its source is `bom.csv`, with the columns of SOP-002 section 9
(`ref` is the callout in the instruction); A01 is the same lines written for the person who
orders.

**Forms (A04, A05)** are made for the person filling them in and for an agent helping them:
- Each form comes as a PDF to print and as a CSV with the same rows, for an agent or a
  spreadsheet; the filled copy goes in the build record `builds/B00n/` (B001 = first build).
- Every row has pass or fail, initials, date, comments and an NC number. Each form says what to
  do on a fail: mark it, write what was seen, stop work on that unit or part, tell the quality
  lead, who raises an NC.
- **Build traveller (A04), one per unit:** the serial number as `<PN>-` and a blank the builder
  fills in, the build number (with a note on what it is), what it was built from (git commit
  and CAD version, blanks the builder copies from the title block and `git log`), assembler
  and date; a row per step
  check, final check and test (with the test's one-line brief); a build-complete signature.
  Before the sign-off, a free **Notes and photos** section: any length of text, and the file
  names of photos kept with the traveller.
  Release is recorded separately after the tests (SOP-007).
- **Incoming inspection record (A05), one per delivery:** received date, order or supplier,
  inspector; one row per Class A part with its check, how many to check and quantity received,
  so a whole delivery is signed in one go. Incoming inspection does not go on the traveller.
- Print forms with many columns landscape.

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/assembly-instructions/assembly-instructions-private-addon.md`.
Where it conflicts with this file, the add-on applies.
