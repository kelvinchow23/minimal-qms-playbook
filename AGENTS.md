# AGENTS.md

Instructions for any AI agent working in this repo. `CLAUDE.md` imports this file.
This repo follows [minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook); its hard
rules apply here (never commit to `main`, never merge or approve, never backdate).

## What this repo is

Public work instructions, one `skills/<name>/SKILL.md` per topic. Each is both a work
instruction for people and a skill for agents. Each stands alone: someone may be sent one
skill and use it without minimalQMS. The dependency runs one way: the rulebook may point to a
skill; a skill does not need the rulebook.

## Related repos

The minimalQMS repos are cloned side by side in one parent folder. Agent sessions in
different repos do not share memory; they coordinate through these files. Local folder
names may differ from the GitHub names (e.g. `minimal-qms-rulebook` may be cloned as `mini-qms-ai`).

| Repo | What to read there |
|---|---|
| `minimal-qms-rulebook` | `docs/INTERFACES.md`: the authority on shared names, IDs, columns and the product repo layout. `sops/`: the procedures a skill's "Using this with minimalQMS" section refers to. |
| `minimal-qms-parts-library` | OTS parts, project codes, part number allocation and purchasing tools. |
| `minimal-qms-playbook` (this repo) | Public, generic work instructions. |
| `minimal-qms-playbook-private` | Private organization add-ons, one `<name>-private-addon.md` per skill. Not every user has it. |

## Rules for this repo

1. **A skill stands alone.** Its body names no SOP, gate, record or product-repo path, and does
   not say "minimalQMS": a reader who has never seen the rulebook can follow it. The parts
   library (its tools, part numbers and columns) may be named anywhere.
   **What ties the skill to minimalQMS goes in one section, "Using this with minimalQMS",**
   placed after the body and before the organization add-on: the SOP sections it carries out,
   where files go in a product repo, what is recorded, who approves. It opens by telling the
   reader to skip it if they do not use minimalQMS. A skill with nothing to say there has no
   such section. That section never contradicts an SOP; if a skill needs a different rule, the
   SOP changes first.
   A work instruction that is minimalQMS procedure from start to finish (e.g. walking someone
   through a repeat build) is not a skill: it belongs in the rulebook's product template.
2. **Nothing organization-specific here.** No system names, account details, approval limits,
   people or prices. Those go in the private add-on.
3. **Frontmatter:** `name` and `description` (what the skill does and when to use it), plus
   `metadata` with `rev` and `status` (`draft` or `released`). While a skill is `draft`, its
   `rev` stays `A`; git history records each change. After it is released, increment `rev`
   (B, C …) when the meaning of a step changes; typo fixes do not need a new revision.
   *Interim rule:* this changes once SOP-001 sets the rules for work instructions. Draft letters B–G used before 2026-11-30
   (e.g. `fusion-cad rev G`, cited in early product records) were draft revisions; find them
   in this repo's git history by the commit that set that letter.
4. **A skill that has an organization add-on ends with an "Organization add-on" section** naming
   its add-on file.
5. **Keep skills short:** what to do and the checks, not tutorials on the tool.
6. **In the minimalQMS section, use the shared names** from `minimal-qms-rulebook/docs/INTERFACES.md`
   (file paths, record names, columns).
7. Commit format: `[skill-name] summary`, e.g. `[kicad-design] add DRC report step`, or
   `[PB] summary` for repo-wide changes.
8. **Canadian English spelling** in prose (organization, colour, centre, licence as the
   noun). Proper names and code identifiers stay as they are.
