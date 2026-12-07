---
name: naming
description: Name things so each one is unique, readable and leads back to its record, e.g. a built unit's hostname, a bench computer, an instrument, a shared folder. Use when naming something that has no part number, or when checking that a name follows the convention.
metadata:
  rev: A
  status: draft
---

# Naming

For names that are not part numbers: a hostname, a bench computer, an instrument, a shared
folder. Part numbers and serial numbers have their own formats and are not set here.

## Rules

1. One name, one thing. Never give a name to a different thing, even after the first one is
   retired.
2. Build a name from fixed fields, in a fixed order, separated by hyphens, the most general
   field first: e.g. where it lives, what kind of thing it is, which one it is. The
   organization's fields are in the add-on.
3. Write names in lower case, with letters, digits and hyphens only, wherever the medium needs
   it: hostnames, URLs, and file or folder names shared across systems. A serial number
   inside such a name is lower-cased too: `PRX-A-0003-261118A` becomes `prx-a-0003-261118a`.
4. A built unit's names carry its serial number: its computer's hostname
   and the files and folders of the data it writes. The name then leads to the unit and its
   build record.
5. A thing that is not a built unit, such as a bench computer, instrument or fixture, is named
   by its role (e.g. `liquid-handler`). When it is equipment, record it in the equipment list
   under that name.
6. Hostnames are at most 63 characters, and start and end with a letter or digit.
7. Record each name where its thing is recorded: on a unit's build record, beside the serial
   number, or in the equipment list.
8. To rename something, change the name everywhere it is held, then check that the new name
   works (e.g. you can log in to the computer under it).
9. A document states the rule for a name, not only an example: e.g. "the organization's
   prefix, if it has one, then the serial number in lower case", with one real name as the
   example. A document that gives only an example goes out of date when the format changes.
10. When a name's format changes after a document that states it is released, search for the
    old format wherever it was written (build document, operating guide, software README, build
    records) and correct each place.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-002 (identification) for names that are not part numbers.
- The formats the tools rely on stay in `minimal-qms-rulebook` `docs/INTERFACES.md`, and this
  skill does not repeat them: part numbers ("Part numbers"), serial numbers ("IDs"), release
  file and tag names ("Release file names"). A unit's serial number is set by SOP-002 section 7.
- A unit's names are recorded on its traveller (SOP-006 section 4), beside the serial number.
  Equipment is recorded in the lab repository's `equipment.csv`.
- A corrected name in a released build document is a redline (SOP-004 section 10).

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/naming/naming-private-addon.md`. It adds local
conventions. Where it conflicts with this file, the add-on applies.
