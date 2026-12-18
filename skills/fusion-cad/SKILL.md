---
name: fusion-cad
description: Model parts and assemblies in Autodesk Fusion to a consistent standard (symmetry, sketches, holes, 3D-print defaults, heat-set inserts, off-the-shelf models) so they map to part numbers, and release them (exports before the review, BOM check, milestones after approval). Use when creating, changing or reviewing mechanical CAD in Fusion, when an existing Fusion project is being adopted and cleaned up, or when a Fusion part or assembly is being released.
metadata:
  rev: A
  status: draft
---

# Fusion CAD

For designs kept in Autodesk Fusion. Parts are assumed to be 3D printed unless stated otherwise.

Fusion versions (`v12`) are not revisions (`B`): a revision is a letter given to a design when
it is approved, and it points to one Fusion version. Part numbers are `PPP-NNNN` for a custom
part, `PPP-A-NNNN` for an assembly and `CCC-NNNN` for an off-the-shelf part (OTS library).

## Files and folders

1. Every custom part is its own Fusion design, inserted into the assembly as a reference (xref).
   Never model a custom part as a local component inside the assembly.
2. Name every design by its part number: custom parts `<PPP-NNNN> <short name>` (e.g.
   `PRX-0004 Lid`), assemblies `<PPP-A-NNNN> <short name>` (e.g. `PRX-A-0001 Microscope mount`).
   Before a PN is allocated, a descriptive name is fine. The name that counts is the one the
   browser shows for the design's root component, which every assembly shows for it. It is
   set when the design is created or uploaded; renaming the file in the Data Panel later does
   not change it. So name a design by its PN when it is made, and check the browser name, not
   only the Data Panel name.
3. Never put the revision in a name. Record it in the design's properties, together with the
   Part Number property set to the PN.
4. Fill in every design's Description property, so a reader of the BOM or the browser knows
   what the part is without the parts library. A custom part: what it is and how it is made
   (e.g. `Plate Resort: base deck. Custom part, 3D printed.`). An off-the-shelf part: what it
   is, the manufacturer and its part number, and the supplier and its part number, then where
   the model came from. A ghost design: `GHOST: not modelled; present so the CAD BOM is
   complete.` followed by the same.
5. Product folder: the assembly and custom parts in its root, and retired designs in a
   subfolder named `Obsolete`. Off-the-shelf designs are not kept per product. They live
   once, in a shared Fusion folder named `OTS library` beside the product folders (in the
   same Fusion project, so every assembly can reference them): one design per PN, ghost
   designs included, in one subfolder per prefix (`OTS library/HWB`, `OTS library/ECM`, ...;
   create the subfolder when its first design arrives). A product folder that still has its own `OTS parts` subfolder (the
   older layout) is moved over when no build is in progress: move the designs, never copy or
   re-upload them, then open the assembly and check that every reference still resolves.
   Name the product folder, and every subfolder that holds one assembly (e.g. a
   sub-assembly with its parts), by that assembly's PN and name, like the design
   (`PRX-A-0001 Microscope mount`). No version folders (`v3`, `new`): an older design that
   is kept goes in `Obsolete`, or in an archive subfolder named for what it holds. Before a
   PN is allocated, a descriptive name is fine.
6. Keep one design per PN and revise it in place. Fusion's version history holds every
   version, a milestone marks each released revision, and assembly references
   point to specific versions. Do not keep `revA`, `WIP` or `vN` copies: copies break
   references and leave several files claiming one PN. The frozen copy of a released revision
   is its exported file, named with the revision.
   This holds even when a new revision shares no geometry with the last one (a housing redrawn
   from scratch): build it in the same design, after the released version. Clear the timeline
   there and model the new part; the earlier revision stays in its milestone and the history
   stays in one design. Never model a revision in a new design and renumber it afterwards: its
   history then starts apart from the part's, and renaming a design does not rename its root
   component, so the old name stays in assemblies and STEP files.
   Before modelling a replacement for an existing part, settle with the human whether it is a
   new revision or a new PN (rule 7), and open a new design only for a new PN.
7. Make a copy only when:
   - the change takes a new PN (SOP-002: the new part cannot replace the old one everywhere, and
     it is not a part redesigned together with its assembly): "Save as" a new design with its new
     PN; or
   - you are exploring an idea that may be thrown away: copy to a scratch design named
     `scratch - <idea>`, with no PN. Bring the chosen geometry back into the PN design, then
     move the scratch design to `Obsolete`.
8. Never delete a design that has been released (it has a milestone). When it is
   retired, move it to `Obsolete` and prefix its name with `OBSOLETE`. PNs are never reused.
   A later revision does not retire a design: the design carries on with the new revision, and
   the earlier one lives in its milestone. `Obsolete` is only for a PN that is no longer used.
   A draft that was never released and has been replaced, e.g. a rough
   model swapped for an accurate one, may be deleted.
9. The latest version of a design is work in progress. Before a release, check that the
   latest version is the one to be milestoned. Anyone who needs a released revision takes it
   from the released exports, or opens the milestone version, not the latest.

## Modelling practice

1. Work in millimetres. Put only the key design drivers in user parameters, with descriptive
   names (e.g. overall size, wall thickness, clearances, positions that other parts depend on).
   Other dimensions stay in their sketches, where a human edits them directly.
2. Make parts as symmetric as possible. Start the first sketch at the origin, and keep the part
   symmetric about the origin and the base planes.
3. One sketch per feature. Do not reuse one large sketch for an extrude plus holes and cutouts.
4. Sketch on existing body faces. Create a construction plane only where no suitable face exists.
5. Fully constrain every sketch so a human can edit it. Capture design intent with
   constraints rather than dimensions, and do not over-dimension. Where a datasheet gives a
   dimensioning scheme, follow it.
6. Hole patterns: dimension the hole-to-hole spacing in both directions on a construction
   rectangle, then locate the pattern's centre from one clear datum. Do not locate each hole
   from the part origin.
7. Model holes with the Hole feature, not extruded cuts.
8. End extents at a face ("to object") rather than at a fixed distance wherever possible, so
   edits do not break the model.
9. Put fillets and chamfers at the end of the timeline, unless that is not possible.
   Parts should flow: blend inside corners with fillets, and keep adjoining top faces flush
   and continuous.
10. Name bodies, sketches and important features. Never leave `Body1` or `Sketch12` in a
    released design.
11. Save with a version description that says what changed.
12. Keep the shape simple and continuous: read "Simple, continuous shapes" in the
    [design-for-x](../design-for-x/SKILL.md) skill, and list each feature that breaks a plain
    face with its reason before showing the part.

## Printed parts

Read the [design-for-x](../design-for-x/SKILL.md) skill before modelling any custom part or an
assembly: choosing how a part is made (3D printing by default, machining and other processes),
assembly path, service access, print orientation, snaps, insert bosses and tool access are
there, for any CAD tool. The rules below are the Fusion side for printed parts.

1. Two printed parts that mate have a clearance offset, driven by a user parameter.
2. Fasten printed parts with machine screws into heat-set inserts. No self-tapping screw holes.
3. Heat-set insert holes use the diameter in [heat-set-inserts.csv](heat-set-inserts.csv)
   exactly. The depth there is a minimum; go a few millimetres deeper where the part allows.
   The table is for the inserts listed in it; for any other insert, use its datasheet.
4. Blend heat-set bosses into the wall with fillets, not a thin tangent attachment.
5. A boss near the top of a printed wall is short, with a chamfered or cone-shaped underside,
   so it prints without supports.
6. Prefer flat-head (countersunk) screws over pan-head unless the function needs a pan head.
   Screws driven in from the underside of a part that must sit flat are always flat-head.
7. Choose part thicknesses and insert depths to suit screws already in the OTS library, and use
   those screws in the BOM.

## Off-the-shelf parts

1. Look up the OTS library (`minimal-qms-parts-library`) first, and prefer a part that is already
   in it. Treat every part in the library as available. This skill does not list parts.
2. **One model per PN, shared by every product.** The library's `model` column says whether
   the part already has a model, and `models.csv` in the organization's private library says
   where that design is in the hub. If it has one, insert that design from the shared
   `OTS library` folder; never upload or model a second one. If it has none, add it to the
   shared folder by the rules below, then record it: set `model` and `model_source` in the
   library, and add its row to `models.csv`
   ([fusion_ots_models.py](fusion_ots_models.py) lists the folder as those rows, and names
   any PN that has two designs).
3. Use the supplier's real STEP model wherever one exists (e.g. McMaster-Carr). For
   McMaster-Carr, download the non-threaded version.
4. If the supplier has no STEP model, first ask the human whether a good community model
   exists (e.g. on GrabCAD, which needs the human's own sign-in to download). Only if there is
   none, ask the human before modelling it, and build it only from a technical drawing or
   measurements the human provides.
5. A model built from the manufacturer's drawing, datasheet or board file is the part's real
   model, not a stand-in. Save it as its own design in the shared `OTS library` folder, named
   by its PN, like any other part (Files and folders, rule 1), and record its source in the
   design's description.
   - **Mounting holes** (positions, diameters, board outline) must come from the manufacturer's
     data. They are what the design depends on.
   - **Other features** (sensors, connectors, component heights) may be approximate. Flag them
     as unconfirmed; a human checks them by hand against a real part.
   - **Simple turned parts** (heat-set inserts, spacers, pins) whose supplier listing gives only
     the key sizes are modelled from those sizes as a parametric design: the key dimensions are
     user parameters, every sketch is on the XY plane at the origin, and the look is suggested
     with simple features (e.g. two knurl bands and a groove), not real knurls or threads.
     For a heat-set insert the parameters are `thread_d`, `insert_od`, `insert_len`, plus
     `hole_d` and `hole_depth` for the hole in the plastic part (from
     [heat-set-inserts.csv](heat-set-inserts.csv)), so the design that uses it can read them.
6. Never guess the dimensions of an off-the-shelf part. Flag any geometry that is not from a
   supplier model, the manufacturer's data or a measurement as **unconfirmed**, in the design's
   description and to whoever reviews the design, until a human confirms it.
7. Name each OTS component `<CCC-NNNN> <short name>` and set its Part Number property.
   Allocate the PN first with the OTS library's `new_pn.py`,
   pushed straight to the library's `main` (purchasing skill, "Adding a part to the
   OTS library").
8. Give a downloaded model its PN name before it goes into Fusion. The design's root component,
   which every assembly shows, takes the name of the STEP file's top-level product, not the
   file name, and nothing renames it afterwards. Either set that product name with
   `python step_reduce.py IN.step OUT.step --name "ECM-0004 Raspberry Pi Zero 2 W"` (add
   `--min 0` to rename without reducing) and upload OUT.step, or create an empty design named
   by the PN and insert the STEP into it. Name the file the same way. A model that already
   shows a supplier name is fixed by a new design named by the PN, which replaces it in the
   assemblies; the old one goes to `Obsolete`.
9. Make every OTS model look like the real part in the supplier's product photo, whether it
   was imported or built: board colour (e.g. SparkFun red, Adafruit black, Raspberry Pi
   green), connector housings, metal finishes (tin, gold pads, brass inserts, black or zinc
   screws). Imported STEP files often arrive grey or one colour; recolour them by body.
   Check against the product photo before saving, and keep the photo's URL in the design's
   description.
10. A shared design is used by several products. Change it only to correct it (a wrong hole
    position, a colour, a missing Part Number), and say what changed in the version
    description. Each assembly keeps the version it references until that reference is
    updated, and a released product is frozen in its exports, so a correction never changes
    a release by itself. A different part is a new PN and a new design, never an edit.
11. **Reduce an electronics model before uploading it.** A supplier's board model often
    holds thousands of solids (every passive, chip and pad), and it slows every assembly
    that uses it. A design needs the board outline, the mounting holes, the large
    connectors and whatever sets the height; nothing else. Before the upload, run
    [step_reduce.py](step_reduce.py) on the STEP file: it drops every part smaller than a
    limit (3 mm in its largest direction unless told otherwise) and leaves the kept solids
    exactly as the supplier made them, colours included.
    - Run it with no output file first; it reports how many parts remain at each limit.
      Aim for a few hundred solids at most.
    - Check the reduced file still has the board, every connector, the pin headers and the
      tallest parts. If something that matters is gone, lower the limit.
    - Say in the design's description that the model is reduced, with the limit used, and
      keep `model` in the library as `supplier`: the geometry is still the supplier's.
    - If one or two very detailed parts still make the file heavy, leave them. Replacing a
      part with a simpler shape is modelling (rule 5), and the human decides.
    - Reduce the file outside the CAD tool. Opening the full model to delete parts by hand
      is what runs a computer out of memory.

## Assemblies

Hard rules. Nothing in a saved assembly may be draggable.
1. Ground exactly one component: the main part that everything mounts to (e.g. the base).
   Exceptions: grouping components (rule 6) and ghost designs (rule 7) are grounded too.
2. Locate every other component with joints to real geometry: a mounting-hole centre to its
   mating hole or insert centre, a seating face to the face it sits on. Never use Move,
   Position or Capture Position, and never set a component's position directly (agents: no
   occurrence transform edits). The timeline holds no Position steps.
3. A component with several sub-components (e.g. an imported PCB STEP with its chips and
   connectors) is rigidly grouped twice: in its own design, and in every assembly that uses it,
   as an assembly rigid group that includes its children. A joint may attach to one
   sub-component, and without the assembly rigid group only that piece moves.
4. In the timeline, each component insert is immediately followed by its joint(s).
5. Before saving, check that every component is grounded or fully held by joints, and run an
   interference check. Report any interference that is not intended (e.g. a press fit).
   Where a part moves (a fan rotor, a carrier on a motor or fan hub, a slide), check its
   whole movement too: run the check at several positions through the travel, or against a
   body of the swept space (the moving part's outline revolved about its axis) made for the
   check and deleted before saving. Report the smallest clearance found.
6. Group the browser tree by kind, so one visibility toggle (the eye icon) hides a whole class,
   e.g. all screws while you look at the boards. Grouping components are empty local
   components, grounded, holding the inserted designs:
   ```
   <PPP-A-NNNN> <name>
   ├─ Custom parts     the PPP-NNNN designs
   └─ OTS parts
      ├─ Electronics   boards, modules, connectors, switches, power supplies
      ├─ Mechanical    motors, bearings, couplings, rails, magnets
      ├─ Fasteners     screws, inserts, nuts, washers, standoffs
      └─ BOM only      ghost designs (rule 7)
   ```
   Leave out a group that would be empty. For a saved combination of what is shown, use a
   Named View for the camera and toggle groups for visibility; do not delete or suppress
   components to hide them.
7. **Ghost designs.** A part that is on the BOM but not worth modelling (cables, wiring, an SD
   card, a wall power supply, labels, consumables) still goes into the CAD, so the BOM read from
   the CAD is complete. Make it an empty design in the shared `OTS library` folder, named
   `<CCC-NNNN> <short name> (ghost)`, with its Part Number property set and the description
   `GHOST: not modelled; present so the CAD BOM is complete.` Insert it into the `BOM only`
   group once per unit used, grounded, with no joints. Model the part instead when its shape
   matters to the design (e.g. a cable that needs routing space); the human decides.

## Appearance and saving

1. Opaque appearances only. Exception: windows (e.g. a polycarbonate panel) are clear with a
   very light blue tint.
2. When saving any design, no sketches, construction geometry (planes, axes, points) or
   relationships (joints, joint origins, rigid groups) are visible, in the design itself and in
   every component of an assembly. Turn them off by folder (Sketches, Construction, Joints,
   Joint Origins), not one by one.
3. When saving any design, every component and body is visible. Fusion leaves hidden
   components and bodies out of STEP and STL exports and renders without saying so (a lid
   hidden to look inside went missing from an assembly STEP). Hide things only while working,
   or with a group's eye icon (Assemblies, rule 6), and turn them back on before saving.
4. When saving an assembly, joints and joint origins are hidden: turn off the eye icon of the
   Joints and Joint Origins folders, in the top component and in each grouping component.
   The human turns them on when they want to see them.

## BOM

1. Every component has a PN before the BOM is exported.
2. Keep the BOM short: consolidate fasteners to one head type and length per size wherever
   reasonable, instead of mixing heads and lengths.
3. Group BOM views and drawing parts lists into off-the-shelf and custom parts. The PN format
   already separates them (`CCC-NNNN` vs `PPP-NNNN`).

## Agent notes

- Deliver models as editable Fusion timelines. Do not hand over code-first CAD (e.g. CadQuery,
  build123d) as the final model.
- The Fusion MCP server works only while Fusion is open. Inspect the design before changing it.
- The Fusion API uses **centimetres** and **radians**. Convert from millimetres and degrees.
- Build geometry in small steps (sketch → profile → feature) and check visually after each
  significant change.
- Never overwrite or delete a milestone version.
- Before every save, turn off the Sketches, Construction, Joints and Joint Origins folders of the
  root component and of every local component (in the API, the `is...FolderLightBulbOn`
  properties of each component; for a referenced design, set them in that design). Check this
  as part of the save, like the version number.
- Keep only one open copy of each design. Opening a referenced design again, or an older
  version, gives a second copy whose saves can silently fail.
- Edit a part by opening it directly from the Data Panel (agents: open its latest version),
  with the assemblies that use it closed. A part opened through an assembly's references cannot
  be saved. Changing only a property (e.g. Part Number) does not mark a design as modified, so
  that save does nothing; make it together with a real change (naming an unnamed body is a
  useful one; renaming a body and back also works). A ghost design has no bodies and no
  parameters (it is a direct-modelling design): adding a sketch and deleting it works there.
- A design made by uploading a STEP file keeps its upload name as the root component name,
  and so does a design created under an older name. The API cannot change a root component
  name, nor the name of a saved document; only a new design fixes it. A STEP upload may also
  refuse a Part Number value through the API without an error: read the property back after
  setting it. If it will not take, ask the human to set it in the Properties dialog, and
  until then record the value it holds.
- In a large assembly (hundreds of components, a full board model), a script that walks every
  occurrence or bounding box at once can crash Fusion. Reduce heavy models first (Off-the-shelf
  parts, rule 11), and walk one group at a time.
- If a script's printed output does not come back through the MCP server, end the script by
  raising an exception whose message is the report; the message is returned. Do this only in
  a script that changes nothing: an exception undoes every design edit the script made. A
  script that edits ends normally, and a second, read-only script reports the result.
- A sketch entity with no dimension or constraint stays where it was drawn when the part
  changes size (a snap groove left in mid-air after a wall moved). Before changing a driving
  parameter, check that every sketch reports fully constrained, and after it, that every
  timeline item is healthy.
- Open, save or close one document per script call. A call that does more can fail with an
  error from the MCP wrapper even though the save landed; check the version number.
- After every save, confirm that the design's latest version number went up. "Save returned
  true" is not proof; the save may not have landed.

## Open questions

Not yet decided; raise them with the human when they come up:
- Fillets: several separate fillet features, or one feature with several radii? The aim is a
  model that does not break across iterations.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-002 (part numbers, revisions) and SOP-004 (build package) for designs kept in
Autodesk Fusion. In the rules above: a design is released at a gate or by a change request
(SOP-002 section 5); an interchangeable change gets a new revision and any other a new part
number (SOP-002 section 4); part numbers are never reused (SOP-002 section 3); the frozen copy
of a released revision is its export in git; and unconfirmed geometry is flagged in the review
package.

### Where things live

| Thing | Lives in | Not in |
|---|---|---|
| Geometry and its version history | Fusion | git |
| Part numbers and revisions | product repo: the assembly's BOM source (`02_design/build_document/bom.csv`) | Fusion properties or Fusion Manage |
| Lifecycle (draft, released) | git: branch or PR = draft; merged and tagged = released (SOP-002 section 5) | Fusion's own lifecycle or release features |
| BOM | product repo, build-document appendix A01 (read from the CAD) | Fusion only |
| Make files (STL/3MF, STEP, PDF) | product repo, build-document appendix A02 | Fusion only |
| Off-the-shelf models | one shared Fusion folder, `OTS library`; listed in the OTS library's `model` column | a copy in each product's folder |

A revision points to one Fusion version through the build document's title block (design
source) and the A02 README. Do not use
Fusion's own lifecycle or release features as the record; they would duplicate git.

### Adopting an existing Fusion project

For a design that already exists and is being brought under minimalQMS so it can be rebuilt
(SOP-004 section 7a). The aim is a model the unit can be rebuilt from, not a better design.

1. **Freeze what was found.** Before any edit, list every design with its latest Fusion
   version in the product repo's `02_design/as_found/` (a version list, e.g.
   `fusion_versions.csv`), and export the top assembly as STEP there. Fusion does not save a
   design that has not changed, so the version list, not a saved `as found` version, marks
   the state. Never edit or delete those versions.
2. **Inventory the model against the unit.** List every component and body in the CAD
   ([fusion_bom.py](fusion_bom.py)) and every part on the built unit in the as-found inventory
   (`02_design/as_found/inventory.csv`). Each line is modelled, missing from the CAD, or wrong
   in the CAD. Where the unit is at hand, the human checks it, taking it apart where needed.
3. **Fill the gaps, off-the-shelf parts first.** Identify each missing or stand-in part from its
   label, markings or order history, then bring in the supplier's model (Off-the-shelf parts).
   A part that cannot be identified stays "not identified" in the inventory; never guess it.
4. **Custom parts missing from the CAD** are modelled from measurements of the real part that
   the human takes. Record where the measurements came from in the design's description.
5. **A part with no usable timeline** (an imported STEP or mesh) may be released as it is for
   revision A, flagged in the inventory. Remodel it as an editable timeline when it first has
   to change.
6. **Then bring the structure to this skill's standard,** one step at a time, saving after
   each: every custom part in its own design, named by its PN with the Part Number property
   set; off-the-shelf parts in the shared `OTS library` folder (the design that is already
   there, when the part has one); one grounded component and joints everywhere else;
   the browser tree grouped by kind; ghost designs for what is on the BOM but not modelled.
7. **Do not improve the design** while doing this. Make a change only where the unit cannot be
   rebuilt without it, and note everything else for a later iteration.
8. **Check:** the BOM read from the CAD has every inventory line that ends as a BOM line, and
   nothing in the CAD is missing from the inventory.

### Releasing a part or assembly

A design is approved for build at G2 and released at G3, once units built from it pass
their tests (SOP-002 section 5); after that, a change goes through an ECR and a new revision.
The make files are exported **before** the G2 review, so the approver sees the actual
outputs; approval then freezes those versions for the first builds. Names below are the minimalQMS defaults (`minimal-qms-rulebook`
`docs/INTERFACES.md`, "Release file names"); if the team has changed them there, use those.

Before the review:
1. Save every design. Note the version each export comes from (e.g. `LSN-0001 Base v7`).
2. Export each file named `<PN>_<short-name>_rev_<X>.<ext>`, kept with the build-document
   sources (e.g. `02_design/build_document/make_files/`):
   - STL (or 3MF) for printed parts: enough for someone to print them;
   - STEP only where someone downstream needs the solid model (machining, a supplier, reuse);
   - PDF drawing where a dimension, tolerance or finish matters to the maker or inspector;
   - Gerbers and assembly files for PCBs (kicad-design skill).
   They go into the build document's make-files appendix,
   `03_build_package/<assembly PN>-A02_make_files_rev_<X>.zip`, with a README that lists each
   file and the CAD version it came from.
   Also add a backup of the CAD itself, so the design survives losing the Fusion hub or
   licence: each custom part as `.f3d` (the full editable design with its timeline; a part
   with no references exports complete) and the top assembly as STEP. A packed assembly
   archive (`.f3z`, with every referenced design) can only be made from Fusion's
   File > Export; the API writes an `.f3d` without the referenced designs, so ask the human
   for the `.f3z` when one is wanted. STEP and `.f3d` name parts by their Part Number
   property: set it on every part first.
   Off-the-shelf parts need no files of their own. The assembly STEP holds each one as a
   solid named by its PN, and a `.f3z` packs their designs, so a released package is complete
   by itself and does not depend on the shared `OTS library` folder.
   Before exporting, check that nothing is hidden (Appearance and saving, rule 3);
   [fusion_bom.py](fusion_bom.py) lists hidden components and bodies. After exporting, check
   the files hold everything: the assembly STEP names every PN on the BOM, and each STL has
   every body of its part.
3. Read the BOM out of the assembly and check it against the BOM appendix: run
   [fusion_bom.py](fusion_bom.py) in Fusion. Every component has a PN, quantities match and
   nothing is hidden.
   Every BOM line comes from the CAD; a part that is not modelled is in the CAD as a ghost
   design (Assemblies, rule 7), so no line is entered by hand. Report any difference; do not
   resolve it silently. Run the check whenever the BOM or the assembly changes.
4. Put the make files and the BOM in the review package. The approver opens them.

After the G2 approval (approval is not release):
5. Check that no design has a newer version than the one exported. If one does, re-export and
   bring it back to the approver.
6. Mark each exported version as a milestone named `<PN> rev <X>`, with `G2 approved for
   build` in the version description. Update the revision property. Set the build document's
   status to Approved for build.

While building and testing (before release):
7. A fix found in a build is made in the design and re-exported, keeping the revision letter;
   note the new versions in the A02 README and the title block, and what the build found on
   its traveller. Each build records the CAD version it was built from.

At release (G3; or an ECO after release):
8. Check again that the exports come from the latest versions, mark them as milestones
   `<PN> rev <X>` with `G3 released` (or the ECO) in the description, set the build document's
   status to Released with the date (released file names gain `_YYMMDD`), commit with the
   exports, and after the merge tag `<PN>-rev<X>` with a GitHub Release (SOP-002 section 5).

### Milestones at gates

When a gate is passed (G2, G3, G4), mark a milestone on the current version of every design
in the product: the top assembly, its sub-assemblies and every custom part. Name each
`<PN> rev <X>` with the gate in the version description, even if the design did not change.
The milestone list then shows which version of each design was approved at each gate.

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/fusion-cad/fusion-cad-private-addon.md`. It adds local
conventions. Where it conflicts with this file, the add-on applies.
