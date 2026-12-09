# minimal-qms-playbook

Work instructions for hardware development: how to model in Fusion, Onshape or KiCad, design a
part so it can be made and assembled, write assembly instructions, order parts, 3D print, check
a design for heat and airflow, set up a Raspberry Pi.

Each work instruction is a `SKILL.md`: plain Markdown that a person reads as an instruction
and an agent loads as a skill. One file serves both, so the two can't drift apart.

**Each skill stands alone.** You can copy one `SKILL.md` (with the scripts beside it) into any
project and use it; it needs nothing else from this repo. Some skills use the tools and part
numbers of the [parts library](https://github.com/kelvinchow23/minimal-qms-parts-library).

The skills are also the work instructions of
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook), a small quality system for
hardware. What ties a skill to it (which procedure it carries out, where files go, what is
recorded) is in one section at the end of the skill, "Using this with minimalQMS". Skip that
section if you do not use minimalQMS.

| Skill | Use it when |
|---|---|
| [fusion-cad](skills/fusion-cad/SKILL.md) | Modelling in Autodesk Fusion, and releasing a part or assembly from it |
| [onshape-cad](skills/onshape-cad/SKILL.md) | The same, in Onshape |
| [design-for-x](skills/design-for-x/SKILL.md) | Designing a part or assembly so it is easy to make (3D printing by default, machining, other processes), assemble and service, in any CAD tool |
| [kicad-design](skills/kicad-design/SKILL.md) | Schematic and PCB design in KiCad, and releasing a board |
| [simulation](skills/simulation/SKILL.md) | Checking a design for heat or airflow before it is built: a calibrated thermal network, then CFD in Ansys Fluent, without running the computer out of memory |
| [assembly-instructions](skills/assembly-instructions/SKILL.md) | Writing the assembly instruction for an in-house assembly |
| [purchasing](skills/purchasing/SKILL.md) | Ordering parts for a build and recording the order |
| [3d-printing](skills/3d-printing/SKILL.md) | Slicing the released STLs for a build (Bambu Studio 3MF), recording the prints, and releasing the proven plates |
| [lab-drivers](skills/lab-drivers/SKILL.md) | Writing firmware or host drivers for lab devices and sensors |
| [naming](skills/naming/SKILL.md) | Naming something that has no part number: a unit's hostname, a bench computer, an instrument |
| [raspberry-pi](skills/raspberry-pi/SKILL.md) | Setting up or renaming a Raspberry Pi, and keeping a reusable SD card image |

## Public playbook, private add-ons

This repo is public and generic. Steps that belong to one organization (its purchasing
system, approval limits, accounts, internal contacts) go in a private repo,
`minimal-qms-playbook-private`, cloned beside this one. It mirrors the folders here and
holds only add-on files:

```
minimal-qms-playbook/skills/purchasing/SKILL.md                              public, generic
minimal-qms-playbook-private/skills/purchasing/purchasing-private-addon.md   private, additions only
```

Each public skill ends with an **Organization add-on** section telling the reader to check
for that file (a few skills have nothing to add and no such section). The add-on holds only what differs. It never copies the public text, so a
fix to the public skill reaches every organization.

## Using the skills

- **Any agent:** point it at the `SKILL.md` for the work at hand, from the project's
  `AGENTS.md` or in the conversation. A minimalQMS product repo's `AGENTS.md` already points to
  `../minimal-qms-playbook/skills/`.
- **Agents that load skills from a folder** (e.g. Claude Code's `~/.claude/skills/` or a
  project's `.claude/skills/`): link or copy the skill folders there.
- **People:** read the `SKILL.md` directly.

## Changing a skill

Skills are revised through a PR (see [AGENTS.md](AGENTS.md)). The rulebook may rely on a
skill; a skill never relies on the rulebook outside its "Using this with minimalQMS" section.
That section must not contradict an SOP: if the work requires a different rule, change the SOP
in `minimal-qms-rulebook` first.

## Licence

MIT. See [LICENSE](LICENSE).
