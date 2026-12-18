---
name: design-for-x
description: Design rules that make a part easy to make, assemble and service (DFM, DFA, DFS), whatever CAD tool is used. 3D printing is the default way to make a custom part, with rules for machining and a path for other processes. Use while modelling any custom part or an assembly, before its buildability check and design review, and when a build finds a part that was hard to make, fit or reach.
metadata:
  rev: A
  status: draft
---

# Design for manufacture, assembly and service

Rules to apply **while modelling**, in any CAD tool, during the design stage. The tool-specific
how-to stays in the CAD skills
(fusion-cad, onshape-cad). The check that these rules were met is the buildability check
in the assembly-instructions skill, run before the design review; a problem found there costs a
redesign, and one found on the bench costs a remake, so design for them from the first sketch.

Where a rule carries a number, the source is listed at the end. A number is a starting point:
the machine, material and tool in hand decide, and a test piece settles it (see Test pieces).

## Design for manufacture

Choose how each part is made before modelling it. The process decides which shapes are cheap
and which are impossible.

1. **3D printing is the default** for a custom part. Choose another process when the part needs
   what printing cannot give: strength or stiffness, heat, a precise fit or a flat face, a
   material that is not printed, or a quantity where printing is too slow. Write the process and
   the reason in the design notes.
2. **Design to the machine that will make it.** In the lab, that is the machine in the lab
   repository's `equipment.csv` and its tools. At an outside shop, it is their design guide,
   read before modelling.
3. **Use standard sizes:** stock thicknesses and bar sizes, standard drills and threads,
   fasteners already in the OTS library. A custom size is a decision, written down.
4. **Tolerance only what the function needs.** Leave everything else to the process's normal
   accuracy. A dimension that matters goes on a drawing (a PDF in the make files) with its
   tolerance.
5. **Fewest setups and operations.** Features are reachable from as few sides as possible, and
   features that must line up are made in the same setup or the same print.
6. **Give the part something to hold and measure from:** flat, parallel faces and a clear datum.
7. **Prove a risky feature on a test piece first** (see Test pieces).

## Simple, continuous shapes

A part that is cut up more than its job needs is harder to print, weaker, and reads as a
mistake to whoever reviews it.

1. **A part is the simplest continuous shape that does its job:** a plate, a block, a column,
   a shell. Its faces run unbroken from end to end, and adjoining faces are flush.
2. **Every step, pad, notch or pocket has a reason that can be named:** clearance for a named
   part, a cable path, a tool path, a fit. A feature with no reason is not there.
3. **Remove the need before cutting for it.** Where something needs clearance, first ask
   whether it can move (a component on a board, a cable, a connector). A change that keeps
   the part plain is usually the cheaper one, and it is the reviewer's choice to make: offer it.
4. **One cut for one need, along the whole face.** Do not give each hole its own pad or each
   component its own pocket. A fastener sits in the wall or in a solid column, not on a
   raised pad.
5. **Before showing a part, list each feature that breaks a plain face, with its reason,** one
   line each, and give the list with the part. Remove any feature whose line cannot be written.
6. **What this looks like when it goes wrong:** a housing body whose four faces each carried
   four raised pads, two rails, a channel and a cable band, where four solid corner columns
   with one recess per face did the same job. Each cut had a reason, but each had been solved
   by itself and none was explained, so the part looked arbitrary and was sent back.

## Design for 3D printing

The default process. For filament (FDM) printers only. Resin printing behaves differently, and guides written for
it do not apply.

1. **Choose the print orientation first, then model for it.** One flat face on the bed and no
   supports is the aim. Record the orientation in the make files' print note.
2. **Overhangs stay within 45° of vertical;** steeper needs support. Use a chamfer, not a
   fillet, under anything that overhangs.
3. **Bridges stay under 5 mm** to print clean. Longer ones sag: break them up, or accept the
   underside as a hidden face.
4. **Edges on the bed get a 45° chamfer.** The first layer flares out (elephant's foot) and stops
   parts fitting; the chamfer hides it and makes the part easier to lift off.
5. **Layers are the weak direction.** A feature that bends or is pulled (a snap, a clip, a thin
   post, a screw boss) is oriented so the load runs along the layers, not across them.
6. **Holes print small.** Where a hole's size matters, test it or drill it to size. Holes for
   inserts use the table in the CAD skill. A horizontal hole needs support or a teardrop top.
7. **Thin posts are weak.** A pin or post under 5 mm prints as outline only: fillet its base,
   or use a metal pin in a hole.
8. **Corners are not sharp.** An outside corner prints with a radius of about the nozzle size;
   do not rely on a sharp corner to locate a part.

### Colour inlays
A mark or window in a second colour (a reference band, a label, an indicator) is printed in place
on a printer with a filament changer, not painted or glued on.
1. **Model the inlay as its own body** that fills a pocket in the part exactly, flush with the
   surface. A pocket about 0.6 mm deep (three layers) is enough to be seen.
2. **Same material family as the part.** PLA does not bond to PETG.
3. **Keep the second colour to few layers.** Every layer that holds both colours costs a
   filament change, with time and purged grams. A band across a few layers, or a mark on a top
   face, is cheap; a stripe that runs up the whole part is not.
4. **Export each body as its own STL, in the same coordinates,** and name the inlay after its
   part (e.g. `<PN>_<name>_band_inlay_rev_A.stl`). The slicer puts them back together (the
   [3d-printing](../3d-printing/SKILL.md) skill).

### Snaps

1. Do not print a snap arm standing up (along Z); it breaks at a layer.
2. Fillet the root of the arm: radius at least half the arm's thickness at its base.
3. Taper the arm toward its tip, and make it at least 5 mm wide.
4. The arm flexes only while being fitted and is relaxed once engaged.
5. Start with 0.5 mm of clearance between snap parts, then use the value a test piece proves on
   the printer. Add lugs so the snap does not also have to locate the part or carry shear.

### Heat-set inserts

The hole sizes are in the CAD skill's insert table. On top of those:

1. **Boss:** solid plastic around the insert at least 1.5 times the insert's outer (knurl)
   diameter across, 2 times where there is room.
2. **Hole:** straight, not tapered; no chamfer at the mouth; a blind hole about 1 mm deeper than
   the insert or more.
3. **The insert tool reaches it** (see Tool access). A boss at the bottom of a deep pocket or
   beside a wall is the usual failure: the iron above the tip touches or scorches the wall.
   Either keep the boss top within the tip's reach of the open face, or keep walls away from the
   boss axis by the iron's radius plus the heat margin, or lower the wall beside the boss.
4. Installation settings (iron 10 to 20 °C above the print temperature, press most of the way,
   then finish flush with a flat tool) belong in the assembly instruction.

## Design for machining

For milling and drilling on a 3-axis machine (a router or a mill).

1. **The cutter comes from above.** Every feature is reached from the top of a setup. Line
   features up with the part's six main directions, and keep to three or four setups at most.
   Features that must be accurate to each other are cut in the same setup.
2. **Inside corners have a radius:** at least one third of the pocket's depth, and a little
   larger than the cutter's radius so the cutter can sweep through. Where a square part must
   seat in the corner, add a relief cut (a dog-bone) instead of a smaller radius.
3. **Pockets are no deeper than 4 times their width.** Deeper needs long cutters, which chatter.
   Floor edges are square, or 0.5 or 1 mm radius.
4. **Walls:** at least 0.8 mm in metal and 1.5 mm in plastic.
5. **Holes** are standard drill sizes, up to 4 times the diameter deep (10 times is the usual
   limit). A drilled blind hole ends in a cone; allow for it.
6. **Threads** are 1.5 to 3 times the diameter long. A blind tapped hole has 1.5 diameters
   unthreaded at the bottom.
7. **Nothing smaller than 2.5 mm** (holes, slots, cutters) unless it cannot be avoided.
8. **Use the largest cutter and the shortest reach** the shape allows.
9. **Normal accuracy is about ±0.1 mm.** Anything tighter needs a drawing.
10. **Text is engraved, not raised,** in a plain sans-serif font.

## Other processes

Laser cutting, sheet metal, turning, moulding or casting, and any custom part bought from a
supplier: get the process's or the supplier's design guide before modelling, and design to it.
When a process is used for the first time, add its section here with its source, as printing
and machining have.

## Design for assembly

1. **Every part goes in along an unobstructed straight path.** The path can be from any side,
   and the assembly may be flipped to get it. Each flip is a step in the instruction and needs
   a face the assembly rests on stably; fewer flips is better.
2. **Fewer parts.** A part stays separate only if it must move relative to its neighbours, must
   be a different material, or must come off for assembly or service. Otherwise merge it.
3. **Fewer fastener kinds.** One screw size, head and length per assembly wherever reasonable,
   so one driver builds the unit.
4. **Parts locate themselves before they are fastened.** A pocket, rib or lug holds the part in
   place while the screw goes in. Hands hold the tool, not the part.
5. **A part cannot go in wrong.** Make it symmetric so either way works, or clearly asymmetric
   (a key, an offset hole) so only one way fits.
6. **The fastening point is visible and reachable with the real tool** (see Tool access).
7. **A moving part is checked through its whole movement.** A fan rotor, anything fixed to a
   motor or fan hub, a slide, a hinged lid: nothing may enter the space it sweeps, with room
   for run-out and wobble, and cables near it are held clear. Fitting at the position it was
   modelled in proves nothing about the positions in between.

## Design for service

Decide at the start which parts will be touched after the unit is built: anything that wears,
fails, is swapped, updated or recalibrated (a memory card, a cable, a sensor board, a fuse, a
filter, a battery). List them in the design notes, then:

1. **A service part comes out without removing another part,** or with the fewest. If the lid
   must come off, nothing else should.
2. **It comes out with the tool that built the unit,** and room for that tool, fingers or
   tweezers is modelled, not hoped for.
3. **Connect, do not solder or glue,** anything that may be replaced.
4. **Fastenings survive being undone.** Machine screws into inserts, snaps that flex only while
   being fitted. Nothing is glued shut.
5. **It goes back only one way,** and the unit shows that it is right: a status light visible
   and ports reachable with the lid on.
6. **Labels stay readable in service:** the serial number and any warning are on a face that is
   visible once the unit is mounted.

## Tool access

1. **Use the real tool's size.** Measure the tools that build the unit (driver shaft and
   handle; insert iron: tip diameter, tip reach beyond the heater, heater diameter) and keep the
   sizes with the tool's entry in the equipment list. Do not assume a long,
   thin tool.
2. **Model the tool as an envelope along the fastener's axis,** at the depth where the fastener
   is fully home, and check it against everything fitted by that step.
3. **A hot tool needs air around it:** at least 2 mm between any heated part of the tool and
   plastic, over the whole stroke.
4. **Until the tool is measured, the result is unconfirmed.** Use the defaults in the
   assembly-instructions skill and say so at the design review.

## Test pieces

Before the full plate or the real stock, make a small piece of any feature that has not been
proven on this machine and material: an insert boss with its nearest wall, a snap and its catch, a mating
clearance, a hole that must fit a pin. Cut it from the real model so the geometry is the real
one. It takes minutes and grams, and it is tried with the real tool and the real mating part.
Record what it showed in the design notes; a change it prompts is a normal design change.

## At the design review

Show the reviewers, in one short table: each custom part's process and, where it is not
3D printing, why; each feature that breaks a plain face and its reason; each moving part's
swept space and its clearance; each part's insertion path and any flip; each
fastener's tool and whether the tool's size was measured or assumed; the service parts and how
each comes out; each printed part's orientation and any support; the test pieces printed and
what they showed.

## Sources

Read on 2026-11-28 unless noted. Numbers above come from these; rules without a number are house
practice.

- Protolabs Network (Hubs), "How to design parts for FDM 3D printing": 45° overhangs, bridges
  under 5 mm, undersized vertical holes, pins under 5 mm, 45° chamfer against elephant's foot,
  corner radius, weakness across layers.
  https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/
- Protolabs Network (Hubs), "How to design snap-fit joints for 3D printing" (FDM figures only):
  no snap arms built along Z, root fillet of half the base thickness, taper, 5 mm width, 0.5 mm
  clearance, lugs, flex only during assembly.
  https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/
- Protolabs Network (Hubs), "How to design parts for CNC machining" (read 2026-11-29): corner
  radius of a third of the depth, pocket depth of 4 widths, wall thicknesses, hole and thread
  depths, 2.5 mm smallest feature, setups, ±0.1 mm typical accuracy, engraved text.
  https://www.hubs.com/knowledge-base/how-design-parts-cnc-machining/
- CNC Kitchen, "Tips & Tricks for Heat-Set Inserts used in 3D printing": straight holes, no
  chamfer, blind hole about 1 mm deeper, iron 10 to 20 °C above print temperature, finish flush,
  test prints for hole size.
  https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey
- SPIROL, "How to Select a Threaded Insert for Your 3D Printed Assembly": boss of 1.5 to 2 times
  the knurl diameter.
  https://www.spirol.com/resources/white-papers/how-to-select-a-threaded-insert-for-your-3d-printed-assembly/
- Boothroyd, Dewhurst and Knight, *Product Design for Manufacture and Assembly*: the three tests
  for a separate part, fewer parts and fasteners, parts that locate themselves and cannot be
  fitted wrong. Standard text, cited from memory; not re-read for this revision.
- The general manufacture rules, the 2 mm heat margin and the service rules are house practice, from the LSN pilot (finding
  B001-C2: insert bosses 3.8 mm from full-height walls at the bottom of an 18 mm pocket).

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

These rules belong to the design stage (SOP-004 section 3). The table under "At the design
review" above goes in the review package of the G2 review (SOP-003). Measured tool sizes are
kept with the tool in the lab repository's `equipment.csv`.

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/design-for-x/design-for-x-private-addon.md`.
Where it conflicts with this file, the add-on applies.
