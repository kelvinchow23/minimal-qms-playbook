---
name: 3d-printing
description: Prepare and record the 3D prints for a build (minimalQMS SOP-006): slice the released STL files into a ready-to-print Bambu Studio 3MF with slice_bambu.py, file it with the build, and record which printer, filament and file made the parts. Use when a build needs printed parts, or someone asks for a slicer file or plate.
metadata:
  rev: A
  status: draft
---

# 3D printing

Carries out the printed-part side of a build (SOP-006). The released make files (appendix A02)
are STLs with a print note ("PETG, any colour, standard print profile"); they say what to make,
not how one printer made it. The sliced 3MF is the record of how a build's parts were printed,
so a print can be repeated exactly. Once units from a plate have passed their tests, that plate
is released with the design (Released plates, below).

How a part is designed so that it prints well (orientation, overhangs, bridges, snaps, insert
bosses, test pieces) is in the [design-for-x](../design-for-x/SKILL.md) skill. A plate that
needs supports, or a feature that fails on the printer, is a finding against the design, not
something to fix in the slicer.

## Equipment and qualification
A printer makes parts; it does not measure them, so it needs no calibration (ISO 9001 §7.1.5
covers measuring equipment). Each printer is in the lab repository's `equipment.csv` (`EQ-nnn`,
model, serial); log nozzle swaps and repairs there. The printed parts are checked by the build's
own checks, and the print log records which printer and filament made each part.

The process is qualified once per **printer model + material family + profile** (minimalQMS
SOP-006 section 8), not per printer and not per product, in the lab repository's
`qualifications.csv`. A material family is PLA, PETG, TPU, ASA/ABS and so on: another brand,
colour or variant of the same family needs no new test.
The test is the same for every printer: two models bundled with Bambu Studio
(`resources/model/`), printed on one plate (about 1.1 h and 22 g in PETG on a P1S).
- Take the next `QUAL-nnn` from the register and make its folder in the lab repository,
  `qualifications/QUAL-nnn/`. Slice `Bambu_Cube.stl` and `3DBenchy.stl` together with
  `slice_bambu.py` like any part, into `QUAL-nnn.3mf` there. The register line names the
  family; the record (SOP-006-A09, `QUAL-nnn.md`) names the exact filament printed.
- **Cube, with calipers** (cite their `EQ-nnn`): pass if X, Y and Z are each within ±0.2 mm of
  30.0 mm, measured across the flat faces at mid-height.
- **Benchy, by eye:** pass if the bow overhang and the cabin roof and doorway bridges are clean,
  the chimney hole is open, there is little stringing and no layer shift.
- Keep a photo of both beside the 3MF, as `QUAL-nnn.jpg`.
- Record each check in `QUAL-nnn.md` as it is done: limit, result, instrument, who and the
  date. Then ask the human for the decision and quote their words in the record. The register
  line changes to `qualified` only with that decision.
- A product's own parts do not qualify a printer. Their build checks (fit of inserts, snaps,
  mating parts) show the parts are right.
- Qualify before a model or material family (e.g. TPU or ASA) is first used for a real part,
  and requalify when the model, material family, profile or nozzle size changes.

## Slicing for a build
1. Use the released STLs from `02_design/build_document/make_files/` (the files in A02), never a
   working CAD export.
2. Slice one plate per build and printer with [slice_bambu.py](slice_bambu.py):

   ```
   python slice_bambu.py --printer P1S --out <product>/builds/B00n/B00n_print_P1S.3mf \
       --part "<make_files>/<PN>_base_rev_A.stl:2" --part "<make_files>/<PN>_lid_rev_A.stl:2:flip"
   ```

   - `:COUNT` is parts per plate (units in the build x quantity per unit).
   - `:flip` prints a part upside down: use it for a lid or cover with a flat top, so the flat
     face is on the bed and nothing needs supports.
   - Profiles are Bambu's own system presets (0.20 mm Standard, Bambu PETG HF, Textured PEI
     plate), so the file is reproducible on any Bambu Studio install. `--printer` is P1S or H2S
     (0.4 mm nozzle); make one file per printer the human might use and let them pick.
3. Check the plate thumbnail in the 3MF (`Metadata/plate_1.png`): every part on the plate, each
   the right way up. Report the print time and filament use the script prints. When the parts do
   not fit on one plate the file holds several (`plate_2.png`, ...), and the script lists what is
   on each: check every thumbnail, and tell the human that every plate has to be printed.
4. The 3MF holds the G-code: the human sends it to the printer as it is.

## Released plates
The plates the verified units were printed from are released in appendix A02 (minimalQMS SOP-004
section 9), so anyone building more units prints the parts the same way without slicing.
- At G3, copy each plate that made the released units from `builds/B00n/` to
  `02_design/build_document/make_files/`, named
  `<assembly PN>_plate_<printer model>_x<units per plate>_rev_<X>.3mf` (e.g.
  `PRX-A-0001_plate_P1S_x2_rev_A.3mf`). Not the failed plates or the ones never printed.
- List each in the A02 README: the printer model, material, profile, nozzle and plate, how many
  units it makes, and the build it was proven in.
- **Building more units:** print a released plate as it is when the printer model matches;
  plates to print = units needed divided by units per plate, rounded up. For another printer
  model, another count or another material family, slice again from the released STLs with the
  settings the A02 README gives, and file that plate with the build as usual. A plate sliced
  for a repeat build is not a released file until a change request adds it.
- A released plate changes only with the build document's revision.

## Sending a plate to the printer
1. Before sending, read the printer's AMS (organization add-on: `bambu_status.py`, read-only) and
   check a slot holds the filament the plate was sliced for. Tell the human which slot; flag a
   mismatch (e.g. only PLA loaded for a PETG part).
2. Show the human the plate preview, print time and filament use; send only on their OK.
3. Open the plate in Bambu Connect (organization add-on: `bambu_connect_send.py <plate.3mf>`). The
   human picks the printer and the AMS slot and presses Print there; the agent never prints.
4. Do not wait on a print or watch it in the background: prints can run for many hours. The
   printer's own app notifies the human, who tells the agent when it has finished or failed. The
   agent then updates the print log (the real start and finish times come from the printer's task
   history, whenever it is read) and the build record, and says what is next (e.g. the build
   checks on the parts). A failed plate stays in the build folder with the cause in the log, so
   the failure can be explained later.

## Recording
- File the 3MFs in the build's folder: `builds/B00n/B00n_print_<printer>.3mf` (Git LFS). Every plate
  that was sliced stays there, printed or not.
- **Print log** (`builds/B00n/print_log.csv`): one row per part per plate, with `pn, description,
  qty, file, printer, filament, state, started, finished, notes`. `slice_bambu.py --log` adds the
  rows as "sliced". As the plate prints, the state moves to printing, then done (or failed), with
  the printer (its `EQ-nnn` from the lab repository, then its name, e.g. `EQ-004 headache (P1S)`;
  never its serial), the filament from the active AMS slot, and the times. Another plate that only
  repeats parts already printed becomes "not used". The log shows what still needs printing.
- Organization add-on: `print_log.py update` reads the printers (read-only) and updates every
  build's log, with the real start and finish times whenever it runs; `print_log.py todo` lists
  what is not printed yet.
- **Build record:** when the first plate is sliced, the build has started: open
  `builds/B00n/build.yaml` if it does not exist (minimalQMS SOP-006 section 5). Once a plate is
  done, list it under `made_in_house`: the parts, the 3MF, the printer's `EQ-nnn` and the process
  (printer model, filament, profile, nozzle) used; its material family is the one qualified.
- **Qualification evidence** is the test plate's 3MF (it holds the settings), the cube's measured
  sizes and a photo, kept in the lab repository, not in a product's build folder.
- A failed plate is a nonconformance of the process: raise an NC (minimalQMS SOP-008) with the
  cause and the fix, and keep the plate.
- After a fix to a printed part (a new export in A02), slice again; the old 3MF stays with the
  build that used it.
