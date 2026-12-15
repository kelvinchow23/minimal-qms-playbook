---
name: simulation
description: Answer an engineering question about a design (heat, airflow) before it is built - a calibrated thermal resistance network in Python first, then a CFD check in Ansys Fluent run in batch from scripts - without running the person's computer out of memory, and write up each study so it can change the design and be shown later. Use when someone asks whether a part will run too hot, whether one part warms another, or for any simulation or CFD run.
metadata:
  rev: A
  status: draft
---

# Simulation

A simulation is input to a design decision, not proof: a measurement on a built unit settles the question. The aim
is to rank the design options cheaply and to know how far to trust the numbers.

## Before starting

1. State the question in one line, and the number that answers it (e.g. the sensor reading above room, °C), with
   the value that would change the design.
2. Read back what is already measured: an earlier revision, a similar unit, a datasheet curve. A measurement in
   hand is what makes a model worth trusting (Lumped model, step 3).

## Lumped model first

1. Build a steady-state thermal resistance network in Python ([thermal_network.py](thermal_network.py)): nodes are
   lumps at one temperature (a board, the air of a chamber, a wall), links are conduction, convection and
   linearised radiation. It runs in seconds, so every design variant can be tried.
2. Sample each unknown coefficient (power, inside and outside convection, bench contact, vent air exchange,
   emissivity) uniformly over a plausible range, a few hundred thousand draws, the same draws for every variant.
3. **Calibrate:** model the design that was measured, and keep only the draws that reproduce the measurement. The
   kept draws then predict the new design and its variants. With no measurement, say the result is uncalibrated.
4. Report the median and the 10–90 % band of the kept draws, and which coefficients drive the result
   (`drivers()`). Say that the ranking of the variants is more reliable than the absolute values.

## Geometry from the CAD

1. Read sizes and positions from the CAD, never by eye: in Fusion, run [fusion_geometry.py](fusion_geometry.py)
   (occurrence bounding boxes and transforms, chips and connectors of the boards); take the printed parts'
   shapes from their exported STLs, placed by the occurrence transforms.
2. A bounding box is a box. Flag every position or shape that is approximate (a curved wall, a component height
   not confirmed) in the study's write-up.
3. Check the model against the CAD before solving: plot a section of the mesh and compare it with the same
   section in the CAD.

## CFD with Ansys Fluent

Use CFD to confirm the design as it stands and the chosen fix, not to search the options: the lumped model does
that. The Ansys Student licence allows about 1M cells and 4 cores. Default install:
`C:\Program Files\ANSYS Inc\v261` (2026 R1).

### Mesh

1. For a printed housing with boards, a Cartesian (voxel) grid is enough and needs no meshing tool. Voxelise the
   STLs ([voxel.py](voxel.py)), add boards and chips as boxes from the CAD, and write a Fluent ASCII `.msh`
   ([fluent_msh.py](fluent_msh.py)) with one cell zone per part or material and one face zone per pair of zones,
   so each interface gets its own boundary condition. [cfd_build_example.py](cfd_build_example.py) shows the
   whole step; `--demo` checks the tool chain without STLs.
2. Grade the grid: finer across thin walls, gaps and boards (at least two cells across a gap), coarse elsewhere.
3. Run a coarse grid first (about 30,000 cells: under a minute of solving), then the full grid. Report both: the
   difference is the estimate of the grid error.

### Running Fluent

1. Batch mode, no GUI, serial: `fluent.exe 3d -g -t0 -i run.jou`, from its own run folder (Fluent leaves
   transcripts and clean-up files there). [fluent_run.sh](fluent_run.sh) does this.
2. The journal reads the mesh, then `/file/read-journal run1.py`, where `run1.py` is one line that sets the run
   folder and `exec()`s the real setup script. Fluent feeds a `.py` journal to its console line by line, so a
   multi-line one breaks on the first indented block.
3. Do not rely on `/exit` after a Python journal. The setup script writes `DONE` at its end; the runner then stops
   Fluent's processes.

### Setup script

1. Use Fluent's built-in settings API (the `solver` object), as in [fluent_setup.py](fluent_setup.py): models
   (`solver.setup.models.energy`, `viscous`, `radiation`), materials, `cell_zone_conditions.solid[z]` (material,
   `sources.terms`), wall `thermal` and `radiation`, `solver.solution`, and
   `solver.fields.solution_variable_data.get_data` for results.
2. Wrap every setting and log it as ok or FAIL. Log `child_names` and `allowed_values()` of any object whose names
   are not certain, so a wrong name is found from the log in one run.
3. Avoid the TUI `set/` menus: their prompts are hard to script blind.
4. For natural convection in a small enclosure: laminar, Boussinesq air, gravity on, discrete-ordinates radiation
   solved every few iterations, coupled pressure-velocity. The outside skin: convection plus radiation to the room;
   the bench: one contact coefficient.

### Solving and results

1. Iterate in chunks (e.g. 50 iterations). After each, read the mean temperature of the monitored zones and log
   it; stop when every one changes less than the tolerance (e.g. 0.01 K) over a chunk.
2. Write every cell's temperature and centroid per zone to a file, then plot sections outside Fluent.
3. Compare with the lumped model. A large difference is a finding about one of the two models; find which before
   reporting either.

## Not crashing the person's machine

The solver runs on the person's own computer, often while they work. A run that exhausts the RAM freezes or
crashes their work.

1. **Never start a solve without the person's go-ahead.** Say what will run, about how long and how much RAM, and
   tell them when it starts, what is running and how to stop it.
2. **Check free RAM before launching**, and size the mesh to the RAM that is free, not to the licence limit.
   Measured with Fluent 2026 R1: about 1.1–1.4 GB before any mesh is read, about 2 GB with 134,000 cells and DO
   radiation, and peaks up to 3.5 GB. Launch with at least 2.6 GB available for 90 s. On a busy machine 3 GB may
   never come; below about 2.5 GB a 134,000-cell run cannot finish without squeezing the person's own work.
3. **Run a RAM watchdog** ([ram_watchdog.ps1](ram_watchdog.ps1)) for the whole run. It stops only the solver's
   processes when free RAM falls below a limit (500 MB) and logs it. Start it before the solver; end it with
   `stop.flag`.
4. **Run serial or with few cores, at below-normal priority**, so the person's own work comes first.
5. **If the watchdog stops a run, wait and retry** ([wait_and_run.sh](wait_and_run.sh)): wait for RAM to free up,
   then run again, a few times within a time limit. Do not go below these limits to make a run finish. If the
   RAM never frees up, ask the person whether to run a coarser mesh that fits (30,000 to 60,000 cells, about
   1.4 GB in all), and say in the write-up that the mesh is coarse.
6. After the runs, check no solver process is left. An orphan that will not stop is reported to the person, not
   killed again and again.

## Write-up

Every study gets a README beside its files, written so it can be read alone and shown later (a portfolio):

1. **The question** and why it matters to the design.
2. **Method:** the model, the geometry and where it came from, the unknowns and their ranges.
3. **Assumptions and calibration:** what was measured, how many draws were kept.
4. **Results:** a table (median and 10–90 % band for each variant) and one chart.
5. **Limits:** lumped or CFD, steady state or not, what is approximate; that the ranking is more reliable than
   the absolute values.
6. **Next:** the check that would settle it (a CFD run, a measurement on the first unit).
7. **Files:** each script and result, and how to run it again.

Each result that should change the design is raised as a finding for the person to decide, with a recommendation.
If the project keeps a log of results to demonstrate later, add a row with the chart.

## Tools

| Tool | What it does |
|---|---|
| [thermal_network.py](thermal_network.py) | Thermal resistance network over random draws; calibration, bands, drivers |
| [fusion_geometry.py](fusion_geometry.py) | Reads occurrence bounding boxes and transforms from a Fusion assembly (read-only) |
| [voxel.py](voxel.py) | Voxelises closed STLs onto a rectilinear grid |
| [fluent_msh.py](fluent_msh.py) | Writes a zoned grid as a Fluent ASCII mesh |
| [cfd_build_example.py](cfd_build_example.py) | Example: STLs and CAD boxes to a Fluent mesh |
| [fluent_setup.py](fluent_setup.py) | Runs inside Fluent: sets up, solves in chunks to convergence, writes results |
| [fluent_run.sh](fluent_run.sh) | Runs one Fluent case in batch, serial, below-normal priority |
| [ram_watchdog.ps1](ram_watchdog.ps1) | Stops only the solver when free RAM falls below a limit |
| [wait_and_run.sh](wait_and_run.sh) | Waits for free RAM, runs, retries after a watchdog stop |

The shell scripts are for Git Bash on Windows; the watchdog is PowerShell.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands without it.

- **Where it lives:** a design study goes beside the design sources, in its own folder under `02_design/` (e.g.
  `02_design/thermal/`): the scripts, the inputs read from the CAD, the results, the chart and the README. Large
  solver files (meshes, `.cas.h5`, `.dat.h5`) are not committed; the scripts that make them are.
- **Findings:** each result that should change the design is a line in `02_design/reviews/findings.csv`, with a
  recommendation, `not decided`, and the README as its record (SOP-003 section 6a). The study never makes the
  design change itself; the decision is the human's.
- **Verifying a requirement:** a study used to verify a requirement without a test is an analysis, `AN-nnn`
  (SOP-007): its source is kept with the test procedures in `02_design/test_procedures/` and issued in appendix
  A03. A design study that only informs the design is not an `AN`.
- **Not tied to a gate:** a study may be run at any stage, but a change it recommends follows the current gate
  or change request.
- **Time:** simulation work is logged under `design` in the worklog.

Neither this skill nor an organization add-on may contradict an SOP.
