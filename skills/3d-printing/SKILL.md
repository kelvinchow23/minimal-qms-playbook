---
name: 3d-printing
description: Prepare and record the 3D prints for a build - slice the STL files into a ready-to-print Bambu Studio 3MF with slice_bambu.py, keep it with the build, and record which printer, filament and file made the parts. Use when a build needs printed parts, or someone asks for a slicer file or plate.
metadata:
  rev: A
  status: draft
---

# 3D printing

A design's STL files, with a print note ("PETG, any colour, standard print profile"), say what
to make, not how one printer made it. The sliced 3MF is the record of how a build's parts were
printed, so a print can be repeated exactly. Once units from a plate have passed their tests,
that plate is kept with the design (Released plates, below).

How a part is designed so that it prints well (orientation, overhangs, bridges, snaps, insert
bosses, test pieces) is in the [design-for-x](../design-for-x/SKILL.md) skill. A plate that
needs supports, or a feature that fails on the printer, is a finding against the design, not
something to fix in the slicer.

## Qualifying a printer
A printer makes parts; it does not measure them, so it needs no calibration. The printed parts
are checked by the build's own checks, and the print log records which printer and filament
made each part.

The process is qualified once per **printer model + material family + profile**, not per
printer and not per product. A material family is PLA, PETG, TPU, ASA/ABS and so on: another
brand, colour or variant of the same family needs no new test.
The test is the same for every printer: two models bundled with Bambu Studio
(`resources/model/`), printed on one plate (about 1.1 h and 22 g in PETG on a P1S).
- Slice `Bambu_Cube.stl` and `3DBenchy.stl` together with `slice_bambu.py` like any part. Keep
  the 3MF: it holds the settings and is the evidence.
- **Cube, with calipers:** pass if X, Y and Z are each within ±0.2 mm of 30.0 mm, measured
  across the flat faces at mid-height.
- **Benchy, by eye:** pass if the bow overhang and the cabin roof and doorway bridges are clean,
  the chimney hole is open, there is little stringing and no layer shift.
- Keep a photo of both beside the 3MF.
- Record each check as it is done: limit, result, instrument, who and the date, and the exact
  filament printed. Then ask the human for the decision and quote their words in the record.
  The printer is qualified only with that decision.
- A product's own parts do not qualify a printer. Their build checks (fit of inserts, snaps,
  mating parts) show the parts are right.
- Qualify before a model or material family (e.g. TPU or ASA) is first used for a real part,
  and requalify when the model, material family, profile or nozzle size changes.

## Slicing for a build
1. Use the STL files issued with the design, never a working CAD export.
2. Slice one plate per build and printer with [slice_bambu.py](slice_bambu.py):

   ```
   python slice_bambu.py --printer P1S --out <build folder>/<build>_print_P1S.3mf \
       --part "<make files>/<PN>_base_rev_A.stl:2" --part "<make files>/<PN>_lid_rev_A.stl:2:flip"
   ```

   - `:COUNT` is parts per plate (units in the build x quantity per unit).
   - `:flip` prints a part upside down: use it for a lid or cover with a flat top, so the flat
     face is on the bed and nothing needs supports.
   - Profiles are Bambu's own system presets (0.20 mm Standard, Bambu PETG HF, Textured PEI
     plate), so the file is reproducible on any Bambu Studio install. `--printer` is P1S or H2S
     (0.4 mm nozzle); make one file per printer the human might use and let them pick.
   - **Two colours in one part** (e.g. a reference band inlaid in a second colour): the design
     exports each body as its own STL, in the same coordinates. Join them with `+`, give each
     body its filament with `@N`, and give one `--filament` per filament, in order:

     ```
     python slice_bambu.py --printer P1S --out <build folder>/<build>_print_P1S_ring.3mf \
         --filament "Bambu PLA Matte=#000000" --filament "Bambu PLA Basic=#FFFFFF" \
         --part "<make files>/<PN>_ring_rev_A.stl+<make files>/<PN>_ring_band_inlay_rev_A.stl@2:2"
     ```

     The bodies print as one object, each copy its own object. `=#RRGGBB` is the colour in
     the preview; the printer suffix of a preset name may be left off. The bodies of one part
     must be one material family (PLA with PLA; PLA does not bond to PETG): the script stops
     otherwise. The script reports the grams of each filament. How to model the inlay is in
     design-for-x (Colour inlays).
   - The script stops when Bambu Studio warns about the plate (the warnings its window shows,
     e.g. "floating regions": a part the wrong way up, or one that needs supports). Re-orient
     the part (e.g. `:flip`), or take the warning to the human as a finding against the
     design. `--accept-warnings` writes the plate anyway, only after the human has seen it.
     Bambu Studio's notes on the plate (e.g. the bed is hotter than the filament's softening
     temperature) are printed but do not stop it: pass them on to the human.
3. Check the plate thumbnail in the 3MF (`Metadata/plate_1.png`): every part on the plate, each
   the right way up. Report the print time and filament use the script prints. When the parts do
   not fit on one plate the file holds several (`plate_2.png`, ...), and the script lists what is
   on each: check every thumbnail, and tell the human that every plate has to be printed.
4. The 3MF holds the G-code: the human sends it to the printer as it is.

## Released plates
The plates that units which passed their tests were printed from are kept with the design's
make files, so anyone building more units prints the parts the same way without slicing.
- When the design is released, copy each plate that made the tested units from the build's
  folder into the make files, named
  `<assembly PN>_plate_<printer model>_x<units per plate>_rev_<X>.3mf` (e.g.
  `PRX-A-0001_plate_P1S_x2_rev_A.3mf`). Not the failed plates or the ones never printed.
- List each in the make files' README: the printer model, material, profile, nozzle and plate,
  how many units it makes, and the build it was proven in.
- **Building more units:** print a released plate as it is when the printer model matches;
  plates to print = units needed divided by units per plate, rounded up. For another printer
  model, another count or another material family, slice again from the STL files with the
  settings the README gives, and keep that plate with the build as usual. A plate sliced for a
  repeat build is not a released file until a revision of the design adds it.
- A released plate changes only with a new revision of the design.

## Sending a plate to the printer
1. Before sending, read the printer's AMS (organization add-on: `bambu_status.py`, read-only) and
   check a slot holds the filament the plate was sliced for. Tell the human which slot; flag a
   mismatch (e.g. only PLA loaded for a PETG part). For a two-filament plate, name a slot for
   each filament (filament 1, filament 2) and check its colour too.
2. Show the human the plate preview, print time and filament use; send only on their OK.
3. Open the plate in Bambu Connect (organization add-on: `bambu_connect_send.py <plate.3mf>`). The
   human picks the printer and the AMS slot for each filament and presses Print there; the agent
   never prints.
4. Do not wait on a print or watch it in the background: prints can run for many hours. The
   printer's own app notifies the human, who tells the agent when it has finished or failed. The
   agent then updates the print log (the real start and finish times come from the printer's task
   history, whenever it is read) and says what is next (e.g. the build checks on the parts). A
   failed plate stays in the build's folder with the cause in the log, so the failure can be
   explained later.

## Recording
- Keep the 3MFs in the build's folder, named `<build>_print_<printer>.3mf` (Git LFS when the
  folder is in git). Every plate that was sliced stays there, printed or not.
- **Print log** (`print_log.csv` in the build's folder): one row per part per plate, with `pn,
  description, qty, file, printer, filament, state, started, finished, notes`.
  `slice_bambu.py --log` adds the rows as "sliced". As the plate prints, the state moves to
  printing, then done (or failed), with the printer (its number in the equipment list, where
  there is one, then its name; never its serial), the filament from the active AMS slot, and the
  times. Another plate that only repeats parts already printed becomes "not used". The log shows
  what still needs printing.
- Organization add-on: `print_log.py update` reads the printers (read-only) and updates every
  build's log, with the real start and finish times whenever it runs; `print_log.py todo` lists
  what is not printed yet.
- A failed plate is kept, with the cause and the fix written in the log.
- After a fix to a printed part (a new export), slice again; the old 3MF stays with the build
  that used it.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out the printed-part side of a build (SOP-006).
- **The STL files** are the released make files, appendix A02 of the build document; their
  sources are in `02_design/build_document/make_files/`.
- **The build's folder** is `builds/B00n/`: plates as `builds/B00n/B00n_print_<printer>.3mf`,
  the print log as `builds/B00n/print_log.csv`.
- **Build record:** when the first plate is sliced, the build has started: open
  `builds/B00n/build.yaml` if it does not exist (SOP-006 section 5). Once a plate is done, list
  it under `made_in_house`: the parts, the 3MF, the printer's `EQ-nnn` and the process (printer
  model, filament, profile, nozzle) used; its material family is the one qualified.
- **Equipment:** each printer is in the lab repository's `equipment.csv` (`EQ-nnn`, model,
  serial); log nozzle swaps and repairs there. The print log names a printer as its `EQ-nnn`,
  then its name, e.g. `EQ-004 headache (P1S)`. A printer needs no calibration because ISO 9001
  §7.1.5 covers measuring equipment.
- **Qualification** is SOP-006 section 8, kept in the lab repository's `qualifications.csv`, not
  in a product's build folder. Take the next `QUAL-nnn` from the register and make its folder,
  `qualifications/QUAL-nnn/`, holding the test plate `QUAL-nnn.3mf`, the photo `QUAL-nnn.jpg`
  and the record `QUAL-nnn.md` (SOP-006-A09), which names the exact filament; the register
  line names the family, and changes to `qualified` only with the human's decision. Cite the
  calipers by their `EQ-nnn`.
- **Released plates** are released in appendix A02 (SOP-004 section 9): at G3, copy them from
  `builds/B00n/` to `02_design/build_document/make_files/` and list them in the A02 README. A
  plate sliced for a repeat build is not a released file until a change request adds it, and a
  released plate changes only with the build document's revision.
- **A failed plate** is a nonconformance of the process: raise an NC (SOP-008) with the cause
  and the fix, and keep the plate.

Neither this skill nor an organization add-on may contradict an SOP.
