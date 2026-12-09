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
to review it. The agent places and routes the whole board. The human never draws copper: they
review fit, what plugs in where, and the pictures.

## Part numbers for a board

| Item | PN |
|---|---|
| Bare PCB | custom part, `PPP-NNNN` |
| Assembled PCB (by the fabricator or in-house) | assembly, `PPP-A-NNNN` |
| Each component on it | off-the-shelf part, `CCC-NNNN` (OTS library) |

The assembled board's BOM lists the bare PCB and every component, with reference designators.

## How an agent works on a design

1. **KiCad decides, not the agent.** "Done" means KiCad's own checks say so: DRC with 0 errors
   and 0 unconnected items, schematic parity clean, ERC read in full, the routing audit clean.
   Report those numbers; never call a design finished without them.
2. Change the design through KiCad: its IPC API (KiCad 9+), its Python (`pcbnew`) or
   `kicad-cli`, never by writing S-expression text. Commit before each large change, so any
   step can be undone.
3. Use proven tools for the heavy lifting: Freerouting for bulk routing, KiCad's zone fill,
   DRC and calculators. Never write a routing or placement algorithm of your own: place parts
   deliberately, block by block, and let Freerouting search the routing.
4. Check by structured output (reports, netlists, the audit script), not by looking at
   pictures: agents read a layout from an image poorly. Pictures are for the human reviewer.
5. Ask rather than guess. A pin, a value or a footprint that is not in the datasheet is a
   question for the human, not a choice.
6. When asked "is this right?", check it as if the answer may be no, and give the case against
   before agreeing. Agreeing because the question leaned that way is the failure to avoid.
7. Explain every decision that is not obvious from the datasheet in one line (why this
   capacitor is here, why this track is this wide), in the review package.
8. Before uploading a design to a cloud AI tool or router, read its data terms; some train on
   what is uploaded.

## What makes a board good

A good board works to its requirements on the first build, can be made and assembled as
drawn, and can be tested when it does not. Only bring-up proves the first; before fabrication
the checks below stand in for it, strongest first. Each has a pass mark from a datasheet, a
standard, the fabricator or measured professional boards. Anything without one is taste.

| Tier | Proves | Checks | Pass mark from |
|---|---|---|---|
| 1. Correct | the circuit is the one intended | every IC pin and voltage rating against the datasheet, ERC read in full, netlist and footprint pinouts, schematic parity (Schematic 5, 6, 12; Pre-fab audit 2) | datasheets |
| 2. Within physical limits | nothing overheats, sags or rings | track width from each rail's current as a DRC rule (Layout 3); decoupling capacitors and switching-regulator input capacitors at their pins, regulator loops as the datasheet's layout (Layout 6, audit); a temperature estimate for every hot part (Schematic 6) | IPC-2221, datasheets, measured professional boards |
| 3. Makeable | the fabricator builds it as drawn | DRC with the fabricator's rules (Layout 2), parts in stock, placement preview (Ordering 1), thermal reliefs on hand-soldered pads (audit) | the fabricator |
| 4. Testable | bring-up can find a fault | a test point on each rail and key signal, power LED, labelled connectors (Schematic 6, Layout 17) | this skill |
| 5. Drawn with care | nothing an agent left behind | no off-angle tracks, acute corners or tracks that double back (audit) | rare on professional boards |
| 6. Works | it meets its requirements | bring-up against the requirements, every fault recorded (Ordering 2, section 8) | the requirements |

Not measures of quality, by measurement: track length against the shortest possible, bends,
vias, the bottom layer's share of track, and rule-checker "EMC scores". Professional boards do
no better on them than hobby boards. Use them only to compare rounds of the same board.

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

An agent does not lay out, on any rung: RF, controlled-impedance pairs (USB high-speed and
faster), BGA or fine-pitch breakout, mains voltage. Those parts of a board go to a person who
knows them; say so at the requirements stage.

Before drawing, draft the board's requirements in one pass, for one review: what it does,
supply voltage and current, every interface and connector, size and mounting holes (from the
mechanical CAD), layer count (2 unless there is a reason), fabricator, and who assembles it
(fabricator assembly by default).

With the requirements, list the board's nets by intent, one line per group: voltage, maximum
current, and whether the group is noisy (switch nodes, motor and LED drive), sensitive
(regulator feedback, analogue inputs, crystals) or normal. Intent that is not written down
cannot be checked: this list sets the net classes (Layout step 10) and the critical nets the
audit measures (`--critical`).

## 2. Parts and libraries

1. Every part has an OTS PN before it goes on the board (OTS library, `new_pn.py`), with
   `manufacturer_pn`, and for fabricator assembly the fabricator's part number in
   `supplier_pn`. For fabricator assembly prefer parts the fabricator stocks (its basic or
   preferred list): fewer setup fees and no shortages.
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
   leave an input floating). Pull-ups on open-drain lines such as I2C, once per bus. Read the
   footnotes and the errata sheet: limits that change with supply voltage or temperature are
   often only there. Every regulator's enable pin is driven or tied; a floating enable is a
   dead rail.
6. At power entry: a fuse or polyfuse, reverse-polarity protection and a power LED. A test
   point on each rail and on key signals. Check every part's voltage rating against the
   highest voltage it can see, reference designs included (they have shipped with a 35 V
   capacitor on a 36 V input). Estimate the temperature of every part that dissipates more
   than about 0.25 W (regulators, drivers, shunt resistors): power from the datasheet's
   efficiency or (Vin - Vout) x I, times the package's thermal resistance with the copper
   the datasheet assumes. Keep at least 20 °C under the part's limit, or add copper and
   thermal vias as its datasheet shows.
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
12. Agents: read every ERC warning, not only errors; overlapping labels or pins join two nets
    with only a warning. Export the netlist and check each IC pin's net against the datasheet
    (step 5). Export the schematic PDF (`kicad-cli sch export pdf`) for the human, with no
    overlapping symbols, crossing wires or stray labels, before asking for review.

## 4. Layout

1. Take the board outline and mounting holes from the mechanical CAD, not by eye. Export the
   board STEP back into the mechanical assembly and check the fit and interference.
2. **Fabricator rules.** Before routing, set the board's design rules to the chosen
   fabricator's published capabilities for that layer count, read from its capabilities page
   (note the date read), as a `<project>.kicad_dru` file or in Board Setup. Enter the published
   limits as they are, then design to the comfortable values below, not to the limits.
3. Comfortable values for a non-dense 2-layer board, well inside common fabricators' limits:
   signal track 0.25 mm, clearance 0.2 mm, via 0.6 mm pad with 0.3 mm drill, copper 0.5 mm
   from the board edge. Size power tracks from the current in the intent list with KiCad's
   calculator (IPC-2221, 10 °C rise, external layer); 0.5 mm is a comfortable floor on a
   board with room, except where a track narrows into a smaller pad. Put each power class's
   width in the `.kicad_dru` as a minimum (a `track_width` rule on its net class) so DRC
   enforces it.

**Placement** decides most of how good the routing can be. Finish it, and have it looked at,
before routing.

4. Fixed things first: mounting holes, connectors and anything that mates with the mechanical
   design never move to make routing easier. Connectors at the board edge.
5. Group parts by function in the same blocks as the schematic: power entry, regulators,
   microcontroller, each driver or interface. Within a block, place the main IC, then its
   support parts around it in the order the datasheet's layout example shows.
6. Decoupling capacitors on the same side as their IC, as close to the supply pin as they
   fit, with nothing routed between pin and capacitor; the audit flags one more than 4 mm
   from its pin. Keep the high-current loop of a switching regulator (input capacitor,
   switch, inductor, output capacitor) as small as the datasheet's layout example, with the
   input capacitor at the supply pin; the audit flags one more than 3.5 mm away, whatever its
   value. Crystals beside their IC with short, equal tracks. Switching parts and hot parts
   away from sensors and analogue inputs.
7. Align parts in rows and columns, rotated the same way where they do the same job (all
   resistors of a bank parallel, polarized parts all facing the same way). Repeated channels
   are placed identically. Leave room to route between blocks before packing tight.
8. Check connectors with what plugs into them: the mating plug's body, the cable and its bend,
   and room for fingers to unlatch it, in the 3D fit check. Two connectors side by side must
   both accept their plugs at once.
9. **Placement rounds.** Place the board in rounds, each a different arrangement of the
   functional blocks (where each block sits, which way it faces, which edge a connector uses).
   Inside a block, parts follow the datasheet's layout example and do not change between
   rounds. In each round, route everything with Freerouting as a quick test, then run the
   audit with `--drc`, `--log` and a `--label` naming the round's idea.
   - **Gates first.** A round that fails one is out, whatever its scores: DRC errors or
     unconnected items, a decoupling or regulator input capacitor far from its pin, a
     connector that cannot take its plug, a part outside the mechanical outline.
   - **Then scores**, lower is better: airwire length and crossings (placement), then vias
     and track length of the test routing. Compare scores only between rounds of the same
     board: across boards they measure how dense a board is, not how good.
   - **Stop** after two rounds in a row that improve no score by more than 10 %, or after
     6 rounds. More rounds find smaller gains, not a different kind of board.
   - Scores are stand-ins for a good board, not the thing itself. Never trade a gate for a
     score. When the best-scoring round looks wrong to the human, the human wins, and the
     reason goes in the board history (section 8).
   Put the winner to the human with its numbers, the runner-up's numbers and pictures of both,
   and get a yes. Then route the winner properly (steps 10 and 11); the test routing is
   thrown away.

**Routing.** DRC-clean is the minimum, not the standard.

10. Set net classes before routing (signal width, one class per power current) so every
    router uses them.
11. Route in three passes, committing and locking each before the next:
    - **Critical nets first, drawn deliberately**: power and ground, switching-regulator
      loops, crystals, analogue inputs and any pair (the noisy and sensitive groups of the
      intent list). Draw each as short and direct as the placement allows: a regulator's loop
      as its datasheet layout shows, crystal tracks short and equal, power tracks at their
      net-class width. The audit reports each one's length against the shortest possible and
      its bends; use them to compare attempts, not as pass marks (professional boards run
      1.2 to 1.6 times the shortest with 3 to 8 bends per connection). Lock them when done.
      Never autoroute these.
    - **The rest with Freerouting** (its KiCad plugin), which keeps locked tracks and net
      classes. Route in groups and check each, not the whole board at once.
    - **Clean up** the autorouted tracks to the rules below: remove needless vias, straighten
      jogs, then run the audit.
12. Straight runs joined by 45-degree bends; no other angles, no acute corners, no tracks that
   double back, no stair-step jogs. Each track as short and direct as it can be with as few
   bends as possible.
13. On a 2-layer board, keep the bottom ground pour unbroken under a switching regulator's
    loop, crystals and fast signals (USB, clocks): route those on top, with short hops at
    most. A bottom track cuts the pour, and the return current of the signal above it has to
    go around the cut. Elsewhere bottom tracks are normal (professional 2-layer boards put
    about half their track there). Prefer 4 layers when a switching regulator shares the board with USB, Ethernet or a radio:
    a solid inner ground plane settles return paths, which neither the agent nor the audit
    can judge well on 2 layers. A via with tracks on one layer only, and no pour of its net,
    is a mistake.
14. A track leaves a pad straight out, in line with the pad's long axis, before it bends. A
    power track is at least as wide as the pad it leaves where the pad allows.
15. Widths by job, not by the fab minimum: one width for signals, one for each power current.
    Do not mix widths along a net without a reason.
16. Ground pour on both layers, stitched with vias around the edge and near ICs. Route no signal
    across a gap in the ground pour; no long thin slivers of pour.
17. Silkscreen: every reference designator beside its part, all reading the same way (at most
    two orientations), clear of pads and vias; pin 1, connector pin names and polarity; the PN
    and revision (e.g. `PRX-0002 rev B`). Text at least 1.0 mm high, lines at least 0.15 mm.

**Agents check their own layout before showing it.**

18. Run [pcb_route_audit.py](pcb_route_audit.py) on the board, with `--critical` from the
    intent list and `--drc` from `kicad-cli pcb drc --format json`. It measures placement
    (decoupling and regulator input capacitor distance, airwire length and crossings), routing
    style (off-angle tracks, acute corners, tracks that double back, vias that change no
    layer) and through-hole pads joined solid to a pour, and reports each critical net, the
    bottom layer's share on 2 layers, and tidy-up counts (jogs, redundant vertices). Fix every
    flag or give the reason it stays. Its limits were checked against professional
    open-source boards (see the script's notes).
19. Pictures for the reviewer: export each copper layer with the outline before the pours are
    filled (`kicad-cli pcb export pdf --mode-separate --layers F.Cu,B.Cu --common-layers
    Edge.Cuts`),
    and the 3D top and bottom (`kicad-cli pcb render --side top`). They go in the review
    package for the human, who judges it as a person would. If it looks wrong, it is wrong,
    even with a clean DRC.
20. If no placement round passes the gates, or the winner still fails the audit after
    cleanup, change the board, in this order: 4 layers (an inner layer as a solid ground plane
    makes routing far easier and settles return paths, for a modest extra cost); a bigger
    board; fewer parts on the board (more on modules). If it still fails, it goes to a layout
    person or an electrical engineer. A reviewer who is not one is never the fallback router.
    Say so instead of handing over messy routing.

## 5. Pre-fab audit

Before every review and before ordering. The audit is done by a fresh agent session, or a
person, that did not do the design: give it the files and datasheets, not the designer's
conclusions, and ask it to find faults. It writes the report; the human reads it.

1. Run ERC and DRC (`kicad-cli sch erc`, `kicad-cli pcb drc --schematic-parity`) and read every
   exclusion and silenced rule. Each one left has a written reason.
2. Walk the netlist pin by pin against the datasheets: floating mandatory pins, supply pins on
   the wrong rail, strap pins, regulator feedback dividers (recompute the output with the
   datasheet formula for the exact part variant), missing pull-ups, crystal load capacitors,
   connector pinouts against the mating part, polarity of diodes, LEDs and electrolytics.
3. Check the layout from the file: the routing audit and renders (Layout steps 18 and 19),
   unrouted nets, power nets left in the Default net class, stale zones (refill and
   compare), keep-outs. For manufacturing, also run a DFM checker such as kicad-happy's
   `analyze_pcb.py` (courtyard overlaps, parts at the board edge, annular rings, tombstoning)
   and triage each error: it flags edge connectors that overhang by design. Its decoupling
   check measures from the IC's centre and misses references such as `U_BUCK`, and its EMC
   score did not separate professional boards from poor ones, so use the audit for those.
4. Confirm every suspicion against the datasheet or the evaluation board's schematic before
   reporting it.
5. Report by severity (critical, high, medium, low) with reference, pin, evidence, page cited
   and fix, then a short "checked and correct" list so the reviewer sees what was covered.
6. Open the report with a scorecard: each tier of "What makes a board good", pass or fail
   with its numbers (DRC errors, unconnected items, parity, ERC warnings, audit flags,
   temperature estimates), then each requirement from section 1, pass or fail, and the
   evidence.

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
5. Never overwrite a released output folder. A new revision gets a new folder.

## 7. Ordering and bring-up

1. Upload the Gerbers, BOM and placement file to the fabricator and check its placement
   preview part by part: rotation and pin 1 of every IC and polarized part. Correct rotations
   in the exported files (Releasing, step 4). Stop at the quote; a person places the order.
2. First power-up on a bench supply with the current limit just above the expected draw and
   modules unplugged: check each rail at its test point, then plug modules in one at a time.
   Record what was found; a fix goes into the design before the next build.
3. Expect at least one fault on a first board, however clean the checks were: order a small
   batch, and treat a bodge wire as a normal result, not a failure.

## 8. Learn from each board

1. Keep the attempts log (`--log`) beside the KiCad project: it shows which arrangement won and
   by how much.
2. After bring-up, add one line to the board history (wherever the organization keeps it):
   board, layers, size, part counts by kind (ICs, passives, connectors, modules), rounds run,
   the winner's scores, and each fault found at bring-up with its cause.
3. Before placing a new board, read the history for boards of a similar kind and size and
   start from the arrangement that won there.
4. A fault or lesson that shows up on two boards becomes a rule in this skill. When the
   history shows an audit limit is wrong, change the limit, after running the audit on a few
   professional open-source KiCad boards (e.g. Olimex, PSLab, Great Scott Gadgets) to check
   that good boards pass it.

The history is a set of examples, not statistics: a few boards a year cannot show a trend.
Its most valuable lines are the bring-up faults, because no check before fabrication saw them.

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
- The **attempts log** is committed with the KiCad project; the board history line is added
  when the build's traveller is closed.

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/kicad-design/kicad-design-private-addon.md`. It adds the
organization's own conventions (preferred fabricator and its rule file, shared libraries).
Where it conflicts with this file, the add-on applies.
