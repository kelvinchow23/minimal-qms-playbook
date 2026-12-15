---
name: purchasing
description: Order the parts for a build and record the order, using the OTS library's requisition.py and record_order.py - count the stock, make one order file per supplier, and have a person review the order sheet before anything is ordered. Use when someone asks for order files for N units, says an order was placed, or records parts received.
metadata:
  rev: A
  status: draft
---

# Purchasing

The tools are in the `minimal-qms-parts-library` repo; run them from its root. They read a
product's BOM (`bom.csv`) and look each part up in the library. The organization's own
ordering steps (its purchasing system, approvals, who places the order) are in the
organization add-on, not here. An agent never places an order.

## Adding a part to the OTS library

The OTS library is a shared register, like a shared spreadsheet: an internal number tied to a
supplier's part and a link to its data. It needs no review.

1. Add a part as soon as it is chosen, straight onto the library's `main`: pull, add the row
   with `new_pn.py`, run the library's check, commit and push at once. No branch, no pull
   request. The same goes for its model's row in the organization's private library
   (`models.csv`) and for a correction to a part's description or supplier data.
2. Never keep a new part number on a branch. Two branches cut from the same `main` take the
   same next number, and one of them then renumbers everything that cites it (BOM, schematic,
   board, CAD, fabrication files).
3. If the push is refused because `main` moved, pull, let `new_pn.py` allocate again, and push.
4. Do not hold a part back because the product may not use it in the end. An unused part in
   the library costs nothing. A part that turns out wrong is marked `Obsolete:` with the
   reason, never deleted, and its number is never reused.

## Before ordering

1. The design is approved for building. Parts for design work before that are the exception;
   mark them `proto` in `notes`.
2. Where the organization keeps a list of approved suppliers, each supplier is on it before
   its first order.
3. Prices have a date. Check any price older than 90 days.

## Deciding what to order

The BOM is per unit. What to order is decided now, by the human, for one build:
1. Ask how many units the build is for, what is already on hand (inventory, spares from
   an earlier build), and whether anything else should go on the same supplier reqs (other
   projects, side projects, stock). For a line that must be one manufacturer part number (BOM
   `match: mpn`), check that the stock is that MPN or one of the part's `alternates` in the OTS
   library; for a line bought to a description (`match: spec`), that it matches the
   description, and if it differs from the listed part, that the `match_check` feature has
   been checked.
2. Write the stock to `stock.csv` in the build's folder (`pn,qty_on_hand,source`, in pieces;
   `source` is where the stock came from: a purchase line, a supplier and rough date, the
   original unit of an adopted design, or `unknown`) and run the tool with it, writing
   everything for the order into the build's folder:

   ```
   python tools/requisition.py <bom.csv> <TOP-PN> <units> \
       --stock <build folder>/stock.csv --out <build folder>/ \
       --plan <build folder>/parts_plan.csv --sheet <build folder>/order_sheet.md \
       [--extra <build folder>/extras.csv] [--build <build name>]
   ```

   **Extras** are lines that are not for this build but ride on the same req (one req per
   supplier). `extras.csv` has `pn,qty,for`, e.g. `ECM-0005,2,inventory`. Add a part you will
   buy again to the OTS library first (`new_pn.py`), with its supplier part number and price
   read from the supplier's page; a true one-off may leave `pn` blank and give description,
   supplier, supplier_pn, unit_price, pack_qty, currency and link. Extras are ordered as
   listed; the order sheet shows what each line is for and the total per purpose. When the
   order is recorded, only this product's lines go in its purchase record: pass the parts plan
   to `record_order.py` (`--plan <build folder>/parts_plan.csv`).

3. **The human reviews the order sheet** (`order_sheet.md`): how many purchase reqs to send
   (one per supplier), each req's lines, quantities, prices and totals (also in CAD), the
   parts taken from stock (each with what it must match), the parts made in house, and a short
   checklist. Report every warning on it (missing or old prices, unknown PNs); do not guess a
   missing value. Change the stock or the quantity and rerun until the human agrees with the
   sheet.

## Making the purchase reqs

1. Each req section on the order sheet names its upload file (`<supplier>-<date>.csv` in the
   build's folder, one per supplier, for the "order" lines only). Its Notes column says what
   each line is for and its internal PN (`LSN-A-0001 build B001 | ECM-0001`), so the line in the
   organization's system traces back to the build. That file is what the organization's
   purchase-req step reads (organization add-on).
2. Make one req per section, only after the human has approved the order sheet.

## Recording the order

1. Ask the human for the order reference (requisition or PO number) and the actual order date.
2. Record it in the product's folder:

   ```
   python tools/record_order.py <build folder>/<supplier>-<date>.csv <Supplier> "<order_ref>" <product folder> \
       --plan <build folder>/parts_plan.csv [--date YYYY-MM-DD]
   ```

   It adds `P-nnnn` lines to `purchasing/purchases.csv` there and stores the upload file in
   `purchasing/requisitions/`.

**When the organization's purchasing system is the purchase list** (it already holds each
line's PN, quantity, supplier, link, order date, order reference and what the line is for),
skip `record_order.py`. Add the order reference to the build's record instead, and keep a
copy of each order outside the system (the requisition PDF, or a list of order references
with supplier, date and total). The organization add-on says whether this applies.

## Receiving

1. Fill in `received_date`, `received_qty` and the supplier lot or job number on each line.
2. Inspect the parts the design asks to be checked on arrival, and record the result.

## Using this with minimalQMS

Skip this section if your project does not use
[minimalQMS](https://github.com/kelvinchow23/minimal-qms-rulebook). Everything above stands
without it.

Carries out SOP-005.
- **When:** the build document is approved for build (G2) or released (SOP-002 section 5,
  SOP-005).
- **Approved suppliers** are in the organization's `suppliers.csv` in the lab repository
  (`minimal-qms-rulebook` `docs/INTERFACES.md`, "Lab repository"). Add a new supplier before
  its first order, with a basis (SOP-005 section 3). Parts whose A01 Purchasing column says
  "any supplier" need no approved supplier.
- **What must match** (SOP-002 section 4) is the A01 Purchasing column: "this MPN" is
  `match: mpn`, "to spec" is `match: spec`.
- **The BOM the tool reads** is the source, `<product>/02_design/build_document/bom.csv`. The
  issued A01 in `03_build_package/` is the same BOM written for a person. The tool finds the
  product repo from the BOM's path; with an older copy of the parts library, add
  `--repo <product>`.
- **The build's folder** is `<product>/builds/B00n/` (`--build B00n`). The `source` column of
  `stock.csv` is SOP-005 section 5a.
- **Where the files go** (product repo):

  | File | Where | When |
  |---|---|---|
  | **Order sheet to review** (reqs, lines, totals, stock, checklist) | `builds/B00n/order_sheet.md` | when the order is decided |
  | Parts plan, stock count and extras for a build | `builds/B00n/parts_plan.csv`, `stock.csv`, `extras.csv` | when the order is decided |
  | Upload file per supplier (draft until the req is made) | `builds/B00n/<supplier>-<date>.csv` | when the order is decided |
  | Order file as submitted | `purchasing/requisitions/<order_ref>.csv` | after ordering (`record_order.py`) |
  | One line per item ordered | `purchasing/purchases.csv` | after ordering (`record_order.py`) |
  | Approved suppliers (status, basis, evidence) | lab repository `suppliers.csv` | before a supplier's first order |

- **Recording:** on a branch, with a pull request for the new lines (SOP-001).
- **Purchase list in the organization's system** (SOP-005 section 4a): the product's plan
  names the system (`purchase_list`), the build lists its `order_ref`s in `build.yaml`
  (`purchases`), there is no `purchases.csv`, and receipt is recorded only on the incoming
  inspection record of critical parts, with `line_id` set to the `order_ref`.
- **A new part** goes straight onto the library's `main` (SOP-002 section 5): it is not a
  change under SOP-001 and needs no ECR, pull request or gate. Marking a part `Obsolete:`
  changes what products may use, and follows SOP-001.
- **Receiving:** the parts with incoming checks are the critical parts in the build document
  (SOP-006 section 3). The result is recorded once, on the filled incoming inspection record
  (appendix A05, `builds/B00n/incoming_<date>.csv`); the `inspection` column of
  `purchases.csv` names that record. A failed inspection opens a nonconformance (SOP-008).

Neither this skill nor an organization add-on may contradict an SOP.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/purchasing/purchasing-private-addon.md`. It says how the
organization places and approves orders, and where its order documents are kept. Where it
conflicts with this file, the add-on applies.
