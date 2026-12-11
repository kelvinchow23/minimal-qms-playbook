---
name: kicad-design
description: Design schematics and PCBs in KiCad when the designer is not an electrical engineer, so every component maps to a part number, the circuit comes from datasheets and reference designs, the schematic reads clearly, the layout is placed and routed the way a person would, the board passes the fabricator's rules and a pre-fab audit, and a release has its fabrication and assembly outputs and BOM. Use when planning, creating, reviewing or changing a KiCad design, or when a board is being released or ordered.
metadata:
  rev: A
  status: draft
---

# KiCad design

For boards designed in KiCad. Commands use `kicad-cli` (KiCad 8 or later).

The designer may not be an electrical engineer. The agent does the electrical reasoning, cites
the datasheet page or reference design for every circuit decision, and puts each decision to
the human with a recommendation. The human decides; they do not need to know the electronics
to review it.

## Part numbers for a board

| Item | PN |
|---|---|
| Bare PCB | custom part, `PPP-NNNN` |
| Assembled PCB (by the fabricator or in-house) | assembly, `PPP-A-NNNN` |
| Each component on it | off-the-shelf part, `CCC-NNNN` (OTS library) |

The assembled board's BOM lists the bare PCB and every component, with reference designators.

## 1. Choose the approach

Take the first rung that does the job. Each rung down needs more electrical knowledge.

1. **Modules on a carrier board.** Off-the-shelf boards (microcontroller boards, sensor
   breakouts, motor drivers, power modules) plug into headers or sockets on a simple board that
   only routes connections. No fine-pitch parts, nothing to get wrong inside the modules.
   The default for a designer who is not an electrical engineer.
2. **The manufacturer's reference design.** Copy the application circuit from the datasheet,
   or the evaluation board's schematic, part for part. Change a value only where the datasheet
   gives the formula, and show the calculation.
3. **An original circuit.** Only with an electrical engineer reviewing it. Record who.

Before drawing, draft the board's requirements in one pass, for one review: what it does,
supply voltage and current, every interface and connector, size and mounting holes (from the
mechanical CAD), layer count (2 unless there is a reason), fabricator, and who assembles it
(fabricator assembly by default).

## 2. Parts and libraries

1. Every part has an OTS PN before it goes on the board (OTS library, `new_pn.py`, pushed
   straight to its `main`: purchasing skill), with `manufacturer_pn`, and for fabricator
   assembly the fabricator's part number in `supplier_pn`. For fabricator assembly prefer
   parts the fabricator stocks (its basic or preferred list): fewer setup fees and no
   shortages.
2. Prefer commodity passives in 0603 or 0805; they can be reworked by hand. Capacitors: C0G up
   to about 1 nF, X7R above, rated at least twice the rail voltage.
3. Footprints and symbols, in this order: KiCad's own libraries; the manufacturer's or
   distributor's CAD download; drawn from the datasheet's recommended land pattern (IPC-7351
   nominal where the datasheet gives none). Never guess a pinout or a pad size.
4. Check every footprint that is not from KiCad's libraries: pin numbers match the datasheet
   pinout; the package family matches (QFN is not LQFP; a bottom-view drawing is mirrored); it
   has a courtyard at least 0.25 mm clear of pads and body, a fab outline, a pin-1 marker, and
   no silkscreen over pads.
5. Keep project libraries and library tables in the project folder, so the project opens the
   same on any computer. Library tables fail silently:
   - do not edit `sym-lib-table` or `fp-lib-table` while KiCad is open (it rewrites them on exit);
   - write them as UTF-8 **without** a byte-order mark (Windows PowerShell's `Set-Content
     -Encoding UTF8` adds one, and KiCad then skips every library);
   - keep a footprint's internal name equal to its file name;
   - a 3D model's origin is at its seating plane (check the STEP's Z extent; a model drawn
     down from its top sinks into the board).
   Check with `kicad-cli sch export netlist`: every footprint must resolve.

## 3. Schematic

1. The native `.kicad_sch` and `.kicad_pcb` files are the design. Do not regenerate them
   from scripts once they have been edited by hand.
2. Give every symbol a `PN` field holding its OTS part number. Mark parts that are not
   fitted with KiCad's DNP attribute.
3. Reference designators by kind: U IC, Q transistor, D diode, R, C, L, Y crystal, J connector,
   SW switch, F fuse, FB ferrite, TP test point, MP mechanical (mounting hole, standoff).
4. Net names: rails `+5V`, `+3V3`, `+12V`; grounds `GND` (`AGND`, `PGND` only where the
   datasheet asks); buses by function (`I2C_SDA`, `SPI_SCK`, `UART_TX`); active-low ends in
   `_N`. Name every net that leaves a sheet or reaches a connector or test point.
5. From each IC's datasheet, cover every pin: power, ground, exposed pad, decoupling (values
   and count from the datasheet; otherwise 100 nF per supply pin plus a bulk capacitor),
   enable, reset and boot/strap pins, and unused pins (tie off as the datasheet says; never
   leave an input floating). Pull-ups on open-drain lines such as I2C, once per bus.
6. At power entry: a fuse or polyfuse, reverse-polarity protection and a power LED. A test
   point on each rail and on key signals.
7. Fill in the title block: board name, PN, revision letter and date.

**A schematic is read by people, so draw it to be read.** Correct but unreadable is not done.

8. One sheet per function (power, microcontroller, each interface or driver) once a board
   has more than about 20 parts. Inside a sheet, signals flow left to right (inputs and
   connectors left, outputs right), higher voltages at the top, ground at the bottom.
9. Draw each IC's support parts next to the pin they serve: decoupling capacitors beside the
   supply pin, pull-ups beside the line, the crystal beside its pins. Keep each circuit block
   as it appears in the datasheet's application figure.
10. Power and ground as power symbols pointing up and down, never as long wires. Net labels
    instead of wires that cross the sheet. No four-way junctions (offset them into two
    T-junctions). No wire running through a pin or across a symbol.
11. Every symbol on the same grid, text the same size and readable, nothing overlapping. Value
    and key rating beside each part (e.g. `10uF 25V`). A short text note where a value was
    calculated (e.g. the divider that sets a regulator's output).
12. Agents: export the schematic PDF (`kicad-cli sch export pdf`) and look at every page before
    asking for review. Fix overlaps, crossing wires and stray labels first.

## 4. Layout

1. Take the board outline and mounting holes from the mechanical CAD, not by eye. Export the
   board STEP back into the mechanical assembly and check the fit and interference.
2. **Fabricator rules.** Before routing, set the board's design rules to the chosen
   fabricator's published capabilities for that layer count, read from its capabilities page
   (note the date read), as a `<project>.kicad_dru` file or in Board Setup. Enter the published
   limits as they are, then design to the comfortable values below, not to the limits.
3. Comfortable values for a non-dense 2-layer board, well inside common fabricators' limits:
   signal track 0.25 mm, clearance 0.2 mm, via 0.6 mm pad with 0.3 mm drill, copper 0.5 mm
   from the board edge. Size power tracks from the current with KiCad's calculator
   (IPC-2221, 10 °C rise, external layer), never under 0.5 mm except where it narrows into a
   smaller pad.
**Placement** decides most of how good the routing can be. Finish it, and have it looked at,
before routing.

4. Fixed things first: mounting holes, connectors and anything that mates with the mechanical
   design never move to make routing easier. Connectors at the board edge.
5. Group parts by function in the same blocks as the schematic: power entry, regulators,
   microcontroller, each driver or interface. Within a block, place the main IC, then its
   support parts around it in the order the datasheet's layout example shows.
6. Decoupling capacitors on the same side as their IC, as close to the supply pin as they
   fit, with nothing routed between pin and capacitor. Crystals beside their IC with short,
   equal tracks. Keep the high-current loop of a switching regulator (input capacitor, switch,
   inductor, output capacitor) as small as the datasheet shows. Switching parts and hot parts
   away from sensors and analogue inputs.
7. Align parts in rows and columns, rotated the same way where they do the same job (all
   resistors of a bank parallel, polarized parts all facing the same way). Repeated channels
   are placed identically. Leave room to route between blocks before packing tight.

**Routing.** DRC-clean is the minimum, not the standard.

8. Route in this order: power and ground, then sensitive and fast signals, then the rest.
9. Straight runs joined by 45-degree bends; no other angles, no acute corners, no tracks that
   double back, no stair-step jogs. Each track as short and direct as it can be with as few
   bends as possible.
10. On a 2-layer board, prefer one direction per layer (e.g. top mostly horizontal, bottom
    mostly vertical) and change layer only where needed. Every via changes layer; a via with
    tracks on one layer only is a mistake.
11. A track leaves a pad straight out, in line with the pad's long axis, before it bends. A
    power track is at least as wide as the pad it leaves where the pad allows.
12. Widths by job, not by the fab minimum: one width for signals, one for each power current.
    Do not mix widths along a net without a reason.
13. Ground pour on both layers, stitched with vias around the edge and near ICs. Route no signal
    across a gap in the ground pour; no long thin slivers of pour.
14. Silkscreen: every reference designator beside its part, all reading the same way (at most
    two orientations), clear of pads and vias; pin 1, connector pin names and polarity; the PN
    and revision (e.g. `PRX-0002 rev B`). Text at least 1.0 mm high, lines at least 0.15 mm.
    Leave room beside the PN for a per-board serial number (Ordering, step 2): a solid
    silkscreen box of the size the fabricator asks for, clear of pads, holes and vias.

**Agents check their own layout before showing it.**

15. Run [pcb_route_audit.py](pcb_route_audit.py) on the board. It reports off-angle tracks,
    acute corners, tracks that double back, short jogs, redundant vertices, vias that change no
    layer and thin power tracks. Fix every flag or give the reason it stays.
16. Look at it: export each copper layer with the outline (`kicad-cli pcb export pdf
    --mode-separate --layers F.Cu,B.Cu --common-layers Edge.Cuts`) before the pours are filled,
    and the 3D top and bottom (`kicad-cli pcb render --side top`). Judge it as a person would:
    tidy, direct, grouped. If it looks wrong, it is wrong, even with a clean DRC.
17. A board an agent cannot route cleanly is routed by a person, with the agent placing parts,
    setting rules and net classes, and auditing the result. Say so instead of handing over
    messy routing.

## 5. Pre-fab audit

**Mandatory, and independent.** No board goes to an approval review, is released or is ordered
without it. The designer's own checks do not count: a designer does not see their own
mistakes, and ERC, DRC and the routing audit pass boards that cannot be built or plugged in
(a connector facing into the board, tracks under a standoff, a ground return thinner than its
supply).

- **Who.** A fresh agent session, or a person, that did not do the design. Use two reviewers,
  started separately: one for the schematic, one for the layout. Give each the design files,
  the requirements and the datasheets, and ask it to find faults. Never give it the
  designer's conclusions or list of known issues. A reviewer changes nothing; it works on
  copies.
- **When.** After the last change to the schematic or the layout. A change made after the
  audit, including a fix the audit asked for, is audited again by a fresh reviewer (the
  changed part is enough).
- **What happens to the findings.** The reviewer writes the report; the human reads it and
  accepts or rejects each finding. A rejected finding keeps its reason in the report. Every
  critical and high finding is fixed, or accepted in writing by the human, before ordering.
- If no audit was done, say so plainly wherever the board's status is reported. Never
  describe a board as ready on tool results alone.

1. Run ERC and DRC (`kicad-cli sch erc`, `kicad-cli pcb drc --schematic-parity`) and read every
   exclusion and silenced rule. Each one left has a written reason.
2. Walk the netlist pin by pin against the datasheets: floating mandatory pins, supply pins on
   the wrong rail, strap pins, regulator feedback dividers (recompute the output with the
   datasheet formula for the exact part variant), missing pull-ups, crystal load capacitors,
   connector pinouts against the mating part, polarity of diodes, LEDs and electrolytics.
3. Check the layout from the file: the routing audit and renders (Layout steps 15 and 16),
   unrouted nets, power nets left in the Default net class,
   stale zones (refill and compare), decoupling distance, keep-outs.
4. Check what the tools cannot see:
   - every connector: the mating side faces where the cable or plug comes from, with nothing
     in front of it, and the pin order matches the mating part and the cable end to end,
     from the cable's own drawing (a reversed cable must not put a supply on a signal pin).
     Run [pcb_connector_check.py](pcb_connector_check.py) on each board: it flags a cable
     connector that faces into the board or has a part in the plug's path. Run
     [cable_check.py](cable_check.py) on each pair of connectors a cable joins: it shows
     what meets what with a straight and with a reversed cable. The scripts do not replace
     the manufacturer's drawings: the mating side and the cable's wiring are read there;
   - every net that carries real current, traced end to end, supply and return: the
     narrowest width and the number and size of vias, against the current;
   - planes: solid under the paths that use them (no tracks on them, no slots cut by rows
     of pin or via clearances);
   - hardware: standoffs, screw heads and washers clear of copper on both sides;
   - boards and modules that stack: heights, mounting holes and access, from the parts'
     drawings.
5. Confirm every suspicion against the datasheet or the evaluation board's schematic before
   reporting it.
6. Report by severity (critical, high, medium, low) with reference, pin, evidence, page cited
   and fix, then a short "checked and correct" list so the reviewer sees what was covered,
   and a list of what could not be checked and why.

## 6. Releasing a board

1. Confirm the change is approved. Releasing is not approval.
2. Run the checks and save the reports:
   - `kicad-cli sch erc --output erc.rpt <project>.kicad_sch`
   - `kicad-cli pcb drc --output drc.rpt <project>.kicad_pcb`
3. Create an output folder named by the board's PN and revision, and export into it:
   - Gerbers and drill files (`kicad-cli pcb export gerbers`, `kicad-cli pcb export drill`);
   - pick-and-place file (`kicad-cli pcb export pos`) for assembled boards;
   - BOM with PN, quantity and reference designators (`kicad-cli sch export bom`);
   - schematic PDF (`kicad-cli sch export pdf`) and STEP (`kicad-cli pcb export step`);
   - the ERC and DRC reports and the pre-fab audit.
4. Apply any fabricator-specific changes (component rotation offsets, BOM column names) only to
   the exported files, never to the native footprints.
   - **Rotation offsets.** An assembler places parts from its own footprint library, not from
     KiCad's, and applies the placement file's rotation to it. Where its footprint is drawn at a
     different zero angle (JLCPCB's LCSC/EasyEDA footprints often are), the part lands 90 or
     180 degrees off although the board is right. Keep the offsets in the export script as a
     table keyed by the assembler's part number (e.g. LCSC), with where each value came from.
     An offset depends on the part, not only the package: two TSSOPs can differ.
   - Find each offset by comparing pin 1 of the assembler's footprint with KiCad's: fit its
     pads to KiCad's pads for each part (JLCPCB's footprint data is on EasyEDA), or read it off
     the placement preview. Bottom-side parts take the offset with the opposite sign.
   - A part whose footprint could not be compared is listed in the order notes, for the
     placement preview (Ordering, step 1).
5. Never overwrite a released output folder. A new revision gets a new folder.

## 7. Ordering and bring-up

1. Upload the Gerbers, BOM and placement file to the fabricator and check its placement
   preview part by part: rotation and pin 1 of every IC and polarized part. Correct rotations
   in the exported files (Releasing, step 4). Stop at the quote; a person places the order.
   Upload nothing that has not had its pre-fab audit (section 5) on these exact files.
2. Order a per-board serial number where the fabricator offers one, printed in the box left for
   it (Layout, rule 14): it ties each board to its order. Prefer a number a person can read
   over a code alone; add a 2D code where the box fits both. Record each board's number, with
   the fabricator's order number, where the build records who built what, and write both into
   the board's ID memory if it has one. A plain number needs no reader.
3. First power-up on a bench supply with the current limit just above the expected draw and
   modules unplugged: check each rail at its test point, then plug modules in one at a time.
   Record what was found; a fix goes into the design before the next build.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-002 (part numbers, revisions) and SOP-004 (build package) for boards. Not yet
used on a project: check each step against `minimal-qms-rulebook` `docs/INTERFACES.md` on first
use.
- **Requirements** (section 1) are drafted with the product's other design inputs, for the
  same review.
- **Approval** before release is an SOP-003 review, or a change request (SOP-001) after release.
  The pre-fab audit goes into the review package.
- **Names and places:** the outputs are make files of the build document (appendix A02), named
  as INTERFACES "Release file names" says; if the team has changed the names there, use those.
- **BOM:** write the board's lines into the assembly's `bom.csv`, with the reference designators.
  The bare PCB is a custom part made by a fabricator; the assembled board is an assembly.
- **Design source:** record the KiCad project and its tag as the design source, e.g.
  `KiCad: electronics/driver/driver.kicad_pro (tag PRX-0002-revB)`.
- Commit the outputs and the BOM together, in one pull request (SOP-001). After it is merged,
  tag the merge commit with the name in the design source.
- **Ordering** follows the purchasing skill. **Bring-up results** go on the build's traveller.
- **Traceability:** the traveller has a field for each board's serial number and its
  fabricator order number (Ordering, step 2), and the order number also goes into
  `purchases.csv`. A board then leads back to its order, and the order to its files.

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/kicad-design/kicad-design-private-addon.md`. It adds the
organization's own conventions (preferred fabricator and its rule file, shared libraries).
Where it conflicts with this file, the add-on applies.
