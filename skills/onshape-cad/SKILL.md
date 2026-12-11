---
name: onshape-cad
description: Model parts and assemblies in Onshape so they map to part numbers, and release them (named version, exports, BOM). Use when creating or changing mechanical CAD in Onshape, or when an Onshape part or assembly is being released.
metadata:
  rev: A
  status: draft   # not yet used on a project; check each step on first use
---

# Onshape CAD

For designs kept in Onshape. Same rules as `fusion-cad`; only the tool steps differ.

An Onshape version is not a revision: a released revision points to one named Onshape version.

## Modelling practice

1. Work in millimetres. Put key dimensions in variables or configuration inputs with
   descriptive names.
2. One part per custom PN. Name each part `<PN> <short name>` and set its Part number
   property to the PN.
3. Name sketches and important features.
4. Parts shared between products live in their own document and are inserted from a named
   version. Do not copy them.
5. OTS parts: insert the supplier's model, named `<CCC-NNNN> <short name>`, with the Part
   number property set. Allocate the PN first with the OTS library's `new_pn.py`,
   and have that library change merged at once (purchasing skill, "Adding a part to the OTS
   library").
6. Every part has a PN before the BOM is exported.

## Releasing a part or assembly

1. Confirm the change is approved. Releasing is not approval.
2. Create a version named `<PN> rev <X>`.
3. Export, with the PN and revision in each file name: STEP for custom parts and the top
   assembly, STL or 3MF for printed parts, PDF drawings where needed.
4. Export the assembly BOM table as CSV.
5. Compare the BOM with the assembly. Report any difference; do not resolve it silently.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-002 (part numbers, revisions) and SOP-004 (build package) for designs kept in
Onshape. Not yet used on a project: check each step against `minimal-qms-rulebook`
`docs/INTERFACES.md` on first use.

| Thing | Lives in | Not in |
|---|---|---|
| Geometry and its version history | Onshape document | git |
| Part numbers, revisions, lifecycle | product repo (the assembly's `bom.csv`; git for the lifecycle) | Onshape properties or release management |
| BOM | product repo, build-document appendix A01 | Onshape only |
| Released files (STEP, STL/3MF, PDF) | product repo, build-document appendix A02 | Onshape only |

- Leave Onshape's Revision and State properties empty, and do not use Onshape release
  management as the record: it would duplicate the product repo.
- **Approval** before release is an SOP-003 review, or a change request (SOP-001) after release.
- **Names:** INTERFACES "Release file names"; if the team has changed them there, use those.
- Record the Onshape document and version name as the design source of the revision, write the
  BOM lines into `bom.csv`, and commit the exports and the BOM together, in one pull request
  (SOP-001).

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/onshape-cad/onshape-cad-private-addon.md`. Where it
conflicts with this file, the add-on applies.
