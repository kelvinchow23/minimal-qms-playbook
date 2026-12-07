---
name: kicad-design
description: Design schematics and PCBs in KiCad so every component maps to a part number, and release a board (ERC/DRC, fabrication and assembly outputs, BOM). Use when creating or changing a KiCad design, or when a board is being released for fabrication.
metadata:
  rev: A
  status: draft
---

# KiCad design

For boards designed in KiCad. Commands use `kicad-cli` (KiCad 8 or later).

## Part numbers for a board

| Item | PN |
|---|---|
| Bare PCB | custom part, `PPP-NNNN` |
| Assembled PCB (by the fabricator or in-house) | assembly, `PPP-A-NNNN` |
| Each component on it | off-the-shelf part, `CCC-NNNN` (OTS library) |

The assembled board's BOM lists the bare PCB and every component, with reference designators.

## Design practice

1. The native `.kicad_sch` and `.kicad_pcb` files are the design. Do not regenerate them
   from scripts once they have been edited by hand.
2. Give every symbol a `PN` field holding its OTS part number. Mark parts that are not
   fitted with KiCad's DNP attribute.
3. Fill in the title block: board name, PN, revision letter and date.
4. Put the PN and revision on the silkscreen, e.g. `PRX-0002 rev B`.
5. Keep library tables in the project folder, so the project opens the same on any computer.
6. Run ERC and DRC before every review and before release. Explain every remaining
   exclusion to the reviewer.

## Releasing a board

1. Confirm the change is approved. Releasing is not approval.
2. Run the checks and save the reports:
   - `kicad-cli sch erc --output erc.rpt <project>.kicad_sch`
   - `kicad-cli pcb drc --output drc.rpt <project>.kicad_pcb`
3. Create an output folder named by the board's PN and revision, and export into it:
   - Gerbers and drill files (`kicad-cli pcb export gerbers`, `kicad-cli pcb export drill`);
   - pick-and-place file (`kicad-cli pcb export pos`) for assembled boards;
   - BOM with PN, quantity and reference designators (`kicad-cli sch export bom`);
   - schematic PDF (`kicad-cli sch export pdf`) and STEP (`kicad-cli pcb export step`);
   - the ERC and DRC reports.
4. Apply any fabricator-specific changes (e.g. component rotation offsets) only to the exported
   files, never to the native footprints.
5. Never overwrite a released output folder. A new revision gets a new folder.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-002 (part numbers, revisions) and SOP-004 (build package) for boards. Not yet
used on a project: check each step against `minimal-qms-rulebook` `docs/INTERFACES.md` on first
use.
- **Approval** before release is an SOP-003 review, or a change request (SOP-001) after release.
- **Names and places:** the outputs are make files of the build document (appendix A02), named
  as INTERFACES "Release file names" says; if the team has changed the names there, use those.
- **BOM:** write the board's lines into the assembly's `bom.csv`, with the reference designators.
  The bare PCB is a custom part made by a fabricator; the assembled board is an assembly.
- **Design source:** record the KiCad project and its tag as the design source, e.g.
  `KiCad: electronics/driver/driver.kicad_pro (tag PRX-0002-revB)`.
- Commit the outputs and the BOM together, in one pull request (SOP-001). After it is merged,
  tag the merge commit with the name in the design source.

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/kicad-design/kicad-design-private-addon.md`. It adds the
organization's own conventions (preferred fabricator settings, shared libraries). Where it
conflicts with this file, the add-on applies.
