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
   nominal where the datasheet gives none). Never guess a pinout or a pad size. A symbol or
   footprint drawn for the project follows the KiCad Library Convention (KLC).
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
   point on each rail and on key signals. Steps 13 to 24 add to this.
7. Fill in the title blocks (schematic and board): board name, PN, revision letter, date and
   status. Write the status in a comment field as the text variable `${STATUS}`, defined as
   `Draft` in the project's text variables, so an export sets it (`-D STATUS=...`) without
   changing the design.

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

**Protection and fail-safe.** The board survives a wrong plug, a static shock, a shorted cable
and a crashed program. What is inside a bought module is the module's business; these rules
are for what the board adds around it.

13. Every signal that leaves the board on a connector has a series resistor between the
    connector and the chip, sized from the chip's datasheet or the calculation in the clamp
    maker's application note. Where a person plugs or touches the connector, add an ESD
    protection diode rated to IEC 61000-4-2 (level 4: 8 kV contact, 15 kV air), between the
    connector and the resistor, as close to the connector as it fits, with a short path to
    ground. Its working voltage is at or above the signal's.
14. Every switched load is off by default in hardware. The control line of each transistor,
    driver or relay has a pull resistor to its off state (for a MOSFET, tens of kΩ from gate
    to source), so the load stays off with the microcontroller unpowered, in reset or not
    yet programmed. Do not drive a load from a pin the microcontroller's datasheet says is
    driven or pulsed at start-up (boot and strap pins). Firmware never makes a board safe; it
    only turns things on.
15. Power that leaves the board to a load goes through a current-limited switch (an eFuse, or
    a load switch with a current limit) set just above the load's largest current, so a
    shorted cable or load switches off that output and not the board. A module with its own
    current limit (e.g. a motor driver) counts.
16. A TVS diode across the power input, after the fuse. Its working (stand-off) voltage is at
    or above the highest normal supply voltage, and its clamping voltage is below the lowest
    absolute maximum rating of the parts it feeds.
17. No part runs at its rating. Keep to these shares of the datasheet rating (NASA
    PD-ED-1201), at the worst case the board can see: capacitors 60 % of rated voltage
    (Parts step 2 is stricter; it applies), resistors 60 % of rated power, diodes and
    transistors 75 % of rated voltage and 50 % of rated power, connectors and relays 50 % of
    rated current. The pre-fab audit lists every part in a power path with its stress and
    its rating.

**Design for bring-up and rework.** A first board is powered up in stages, and a fault on it
can be found with a multimeter and fixed with a soldering iron.

18. Between each regulator's output and what it feeds: an open solder jumper, closed by hand
    once the rail measures right, or a 0 Ω link left unfitted on the first build. Either
    carries the rail's full current. No chip sees a rail that has not been measured.
19. An LED on every rail, not only the input, so a missing rail is seen without a meter.
20. Test pads, labelled with the net name on the silkscreen: every rail; ground at least
    twice, far apart, one of them a loop or post that a probe's ground clip holds on to;
    every signal that leaves the board; programming, debug and serial lines.
21. A manual override for each switched output: a pad or two-pin header on the control line,
    on the load's side of a series resistor from the microcontroller pin, so the output can
    be held on or off by hand with no firmware running.
22. Read the assembler's requirements page before layout and add what it asks for: fiducials
    (KiCad's `Mechanical:Fiducial`), tooling holes, edge rails, clearance from the board edge.
23. Where a part comes in several packages, choose one whose leads are visible (SOIC, TSSOP,
    SOT-23, pitch 0.65 mm or more) over a leadless one (QFN, DFN, BGA): it can be probed,
    inspected by eye and resoldered with an iron. Prefer through-hole connectors.
24. Write the bring-up plan (section 7, step 3) with the schematic. A step in it that cannot
    be done on this board (nothing to measure at, no way to isolate) is a missing feature.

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
   smaller pad. IPC-2152 is the newer standard for track current; the calculator uses the
   older IPC-2221 formula, generally the more cautious of the two. IPC-2221 also sets the
   spacing between conductors by voltage: for a net above the logic rails (e.g. 24 V or
   48 V), take its clearance from the calculator's Electrical Spacing table, not from the
   comfortable value.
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
- **When.** Once, after the last change to the schematic or the layout.
- **Fixes.** The designer fixes what the report asks for. ERC, DRC, the routing audit and a
  check of each fixed item confirm the fixes; they are not audited again. A fresh reviewer
  looks again only when a fix changed the netlist or a footprint, and then only at what
  changed. After that one re-audit, anything still open goes to the human, not to another
  round.
- **What happens to the report.** It is kept in full beside the board's files. The human
  does not read it line by line: a critical or high item that cannot be fixed within the
  approved design becomes a finding for the human to decide; everything else, fixed or not
  needed, is one agent note per report (minimalQMS: SOP-003 section 6a).
- If no audit was done, say so plainly wherever the board's status is reported. Never
  describe a board as ready on tool results alone.

1. Run ERC and DRC (`kicad-cli sch erc`, `kicad-cli pcb drc --schematic-parity`) and read every
   exclusion and silenced rule. Each one left has a written reason.
2. Walk the netlist pin by pin against the datasheets: floating mandatory pins, supply pins on
   the wrong rail, strap pins, regulator feedback dividers (recompute the output with the
   datasheet formula for the exact part variant), missing pull-ups, crystal load capacitors,
   connector pinouts against the mating part, polarity of diodes, LEDs and electrolytics.
   Then Schematic steps 13 to 23, one by one: each line that leaves the board, each switched
   load's state with the microcontroller in reset, each power-path part's stress against
   its rating.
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

1. Export the outputs before the design review, so the reviewer sees the actual files. Order
   nothing until the design is approved: exporting is not approval.
2. Run the checks and save the reports:
   - `kicad-cli sch erc --output erc.rpt <project>.kicad_sch`
   - `kicad-cli pcb drc --output drc.rpt <project>.kicad_pcb`
3. Save the project in version control (e.g. a git commit) and note the version; export from
   that version only. Create an output folder named by the board's PN, revision and a short
   name, and export into it:
   - Gerbers and drill files (`kicad-cli pcb export gerbers`, `kicad-cli pcb export drill`);
   - pick-and-place file (`kicad-cli pcb export pos`) for assembled boards;
   - BOM with PN, quantity and reference designators (`kicad-cli sch export bom`);
   - schematic PDF (`kicad-cli sch export pdf`) and STEP (`kicad-cli pcb export step`);
   - an assembly drawing where any part is fitted by hand (e.g. through-hole parts the
     assembler leaves off): a PDF of the fabrication and silkscreen layers with the outline,
     reference designators and title block (`kicad-cli pcb export pdf --mode-single
     --include-border-title --layers F.Fab,F.SilkS,Edge.Cuts`, and the bottom with
     `B.Fab,B.SilkS,Edge.Cuts --mirror` if parts are fitted there). Check that every
     hand-fitted part shows its reference and its pin 1 or polarity;
   - the ERC and DRC reports, the pre-fab audit and the bring-up plan (section 7, step 3).

   Set the title-block status on each PDF export (`-D STATUS=...`).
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
3. **The bring-up plan** is written with the design and reviewed with it. One line per step:
   what to do, where to measure (the test pad), the expected value with its tolerance, and
   what a wrong reading points to. In this order:
   - before power: look at every joint and every polarized part (hand-soldered joints are
     judged against IPC-A-610 class 2; NASA's workmanship pictorial reference shows good and
     bad joints for free); measure the resistance from each rail to ground;
   - input only: rail jumpers open, modules and loads unplugged, a bench supply with its
     current limit just above the expected draw. Check the input rail after the protection;
   - each regulator in turn: measure its output at the test pad, then close its jumper and
     note the current drawn;
   - switched outputs: each is off with the microcontroller unprogrammed and held in reset;
     then operate each by its manual override; then program the board and operate each from
     firmware;
   - modules and off-board loads plugged in one at a time, with the power off while plugging.
4. Carry out the plan and record every reading. Stop at the first wrong one and find the cause
   before going on. A fix goes into the design before the next build.

## Sources

Read on 2026-12-08 unless noted. Numbers above come from these; rules without a number are
house practice. Standards that are sold (IPC, IEC) are cited by number only; their text and
tables are not reproduced here.

- Adom wiki skills (Adom Industries Inc., read 2026-12): ideas for the approach, library
  rules, footprint checks, conventions and the pre-fab audit, rewritten in our own words.
  "KiCad Board Audit" https://wiki.adom.inc/adom/kicad-board-audit ;
  "kicad-library-install" https://wiki.adom.inc/adom/kicad-library-install ;
  "PCB Footprint Creator" https://wiki.adom.inc/adom/footprint-creator ;
  "electrical engineering" https://wiki.adom.inc/adom/electrical-engineering
- The chosen fabricator's capabilities and assembly-requirements pages (named in the
  organization add-on): design-rule limits, fiducials, tooling holes, edge rails.
- Each part's datasheet and the manufacturer's reference design: every circuit value.
- KiCad Library Convention: symbols and footprints, courtyard clearance.
  https://klc.kicad.org/
- KiCad PCB Calculator manual: Track Width (IPC-2221 formula) and Electrical Spacing.
  https://docs.kicad.org/9.0/en/pcb_calculator/pcb_calculator.html
- IPC-2221 (generic printed board design: conductor spacing by voltage, track width formula),
  IPC-2152 (current-carrying capacity; replaced IPC-2221's conductor sizing charts in 2009),
  IPC-7351 (land patterns), IPC-A-610 (acceptability of electronic assemblies; class 2 is
  dedicated-service products, between general and high-performance).
- IEC 61000-4-2 (ESD immunity test; levels as summarized in TI SLVA711 and ST AN5241).
- NASA Preferred Reliability Practice PD-ED-1201, "EEE Parts Derating" (Goddard Space Flight
  Center), table 1: the derating shares in Schematic step 17.
  https://extapps.ksc.nasa.gov/Reliability/Documents/Preferred_Practices/1201.pdf
- NASA Workmanship Standards pictorial reference (2002): photos of acceptable and
  unacceptable solder joints. https://workmanship.nasa.gov/
- Texas Instruments, "ESD Protection Layout Guide" (SLVA680): clamp at the connector, short
  ground path. https://www.ti.com/lit/pdf/slva680
- Texas Instruments SLAA530 (system-level ESD): series resistor between the clamp and the
  chip, and how to size it. https://www.ti.com/lit/pdf/slaa530
- Texas Instruments SLVAF66 (motor driver design): gate-to-source pull-down, tens to hundreds
  of kΩ. https://www.ti.com/lit/pdf/slvaf66
- Texas Instruments, "Basics of eFuses" (SLVA862). https://www.ti.com/lit/pdf/slva862
- Littelfuse TVS diode selection (stand-off voltage at or above the circuit's peak operating
  voltage). https://www.littelfuse.com/products/tvs-diodes
- Texas Instruments SPRAD21 (hardware design guide): 0 Ω links or jumpers in line with supply
  rails on prototype builds. https://www.ti.com/lit/pdf/sprad21

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-002 (part numbers, revisions, lifecycle) and SOP-004 (build package) for
boards. Not yet used on a project: check each step against `minimal-qms-rulebook`
`docs/INTERFACES.md` on first use.

A git commit of the KiCad project plays the part a CAD version plays elsewhere (e.g. a Fusion
version): a revision letter points to one commit. Merge pull requests with a merge commit, not
squash or rebase, so a recorded commit stays in `main`'s history.
- **Requirements** (section 1) are drafted with the product's other design inputs, for the
  same review.
- **Names and places:** the outputs are make files of the build document (appendix A02), in
  `02_design/build_document/make_files/<PN>_rev<X>_<short-name>/` with the bare PCB's PN, e.g.
  `PRX-0002_revB_driver-pcb/`. Files a person opens are named `<PN>_<short-name>_rev_<X>.<ext>`
  (e.g. `PRX-0002_driver-pcb-schematic_rev_B.pdf`); fabrication files (Gerbers, drill,
  placement, BOM) keep the names KiCad or the fabricator's tool gives them. These
  are the defaults in INTERFACES "Release file names"; if the team has changed them there,
  use those.
- **Title-block status** (section 3, step 7): `Draft`, `Approved for build, <approval
  reference>` or `Released <YYYY-MM-DD>` (SOP-002 section 5).
- **BOM:** write the board's lines into the assembly's `bom.csv`, with the reference designators.
  The bare PCB is a custom part made by a fabricator; the assembled board is an assembly.
- **Design source** in the build document's title block and the A02 README: the KiCad project
  and its commit, e.g. `KiCad: electronics/driver/driver.kicad_pro (commit 3f4d781)`; from G3,
  its tag (`tag PRX-0002-revB`).
- **Ordering** follows the purchasing skill. **Bring-up results** go on the build's traveller.
- **Traceability:** the traveller has a field for each board's serial number and its
  fabricator order number (Ordering, step 2), and the order number also goes into
  `purchases.csv`. A board then leads back to its order, and the order to its files.

### Adopting an existing KiCad project

For a board that already exists and is being brought under minimalQMS so it can be rebuilt
(SOP-004 section 7a). The aim is a package the board can be rebuilt from, not a better board.

1. **Freeze what was found.** Before any edit, record in `02_design/as_found/` (e.g. a line
   in its version list) the commit that holds the KiCad project exactly as found: project,
   schematic, board, libraries and library tables, committed first if they are not yet in
   git. Copy the fabrication outputs the boards were made from (Gerbers, BOM, placement file,
   the fabricator's order files) into `02_design/as_found/` unchanged, and never edit them.
2. **Inventory the board against the built boards** in the as-found inventory
   (`02_design/as_found/inventory.csv`): every component in the schematic and on the boards.
   Each hand rework on a built board (bodge wire, cut track, changed value, part added or left
   off) is a line of its own (`in_cad: wrong`, the rework in `notes`), with the decision on
   which is right (SOP-004 section 7a). A rework the board cannot work without is carried
   into the design.
3. **Then bring the project to this skill's standard where a rebuild needs it,** one commit at
   a time: libraries in the project folder (section 2, step 5), a `PN` field on every symbol
   (section 3, step 2), the title blocks (section 3, step 7).
4. **Do not improve the board** while doing this: no re-routing, redrawing or part swaps.
   Change only what the board cannot be rebuilt without (a part no longer sold, a rework from
   step 2), and note the rest, including what ERC, DRC and the pre-fab audit find, as future
   improvements (SOP-004 section 11).
5. **Check:** where as-found Gerbers exist, those exported from the adopted project match them
   layer by layer (e.g. in KiCad's GerbView), apart from the recorded changes; and the BOM read
   from the schematic has every inventory line that ends as a BOM line.

### Approval and release

A board is approved for build at G2 and released at G3, once units built from it pass their
tests (SOP-002 section 5); after that, a change goes through an ECR and a new revision. The
only tag is the one at G3.

Before the review:
1. Run the pre-fab audit (section 5). The title blocks carry the letter the approval will give.
2. Commit the KiCad project and export the outputs from that commit (section 6) with
   `-D STATUS=Draft`. Add the KiCad project as a zip (project, schematic, board, project
   libraries and library tables) as the backup of the CAD. All of it goes into the build
   document's make-files appendix, `03_build_package/<assembly PN>-A02_make_files_rev_<X>.zip`,
   with a README that lists each file and the commit it came from.
3. Put the outputs, the BOM and the pre-fab audit in the review package (SOP-003). The
   approver opens them.

After the G2 approval (approval is not release):
4. Check that no KiCad file has changed since the exported commit (`git diff <commit> --
   <project folder>` is empty). If one has, re-export and bring it back to the approver.
5. Re-export the PDFs with `-D STATUS="Approved for build, <approval reference>"`, record the
   commit in the A02 README and the design source, and merge to `main`. Do not tag. Boards
   may now be ordered.

While building and testing (before release):
6. A fix found in a build is a pull request approved by the approver, with the reason in the
   PR and on the traveller of the build that found it. It keeps the revision letter: re-export
   into the same output folder (git keeps the earlier files) and record the new commit in the
   A02 README and the design source. Each build records the commit its boards were made from.

At release (G3; or an ECO after release):
7. Check again that the outputs come from the latest commit of the KiCad project, re-export the
   PDFs with `-D STATUS="Released <YYYY-MM-DD>"`, set the build document's status to Released
   with the date (released file names gain `_YYMMDD`) and commit. After the merge, tag the
   merge commit `<PN>-rev<X>` with a GitHub Release (SOP-002 section 5). From then on the
   output folder is never changed; a change is a new revision in a new folder.

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/kicad-design/kicad-design-private-addon.md`. It adds the
organization's own conventions (preferred fabricator and its rule file, shared libraries).
Where it conflicts with this file, the add-on applies.
