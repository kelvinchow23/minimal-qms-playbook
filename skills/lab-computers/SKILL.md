---
name: lab-computers
description: Name, set up and rename the small computers in lab instruments and on lab benches (Raspberry Pi, mini PCs, PCs) so each one can be found on the network, reached remotely and traced to its unit. Use when flashing, naming or renaming a lab computer, or when making a reusable SD card image.
metadata:
  rev: A
  status: draft
---

# Lab computers

Carries out SOP-002 section 7 (serial numbers) and SOP-006 section 4 (build traveller) for
the computers in lab instruments and on lab benches: single-board computers such as a
Raspberry Pi, mini PCs and PCs.

## Names

1. Every lab computer gets a hostname from the organization's naming scheme (add-on) before
   its first boot. Never leave a default name such as `raspberrypi`.
2. Hostnames use only lower-case letters, digits and hyphens. They start and end with a letter
   or digit and are at most 63 characters long.
3. A computer that is part of a built unit carries the unit's serial number (SOP-002
   section 7) in its hostname. The name on the network then leads to the unit and its build
   record. A computer that is not part of a unit carries a short role name instead (e.g.
   `liquid-handler`).
4. Record the hostname on the unit's traveller (SOP-006 section 4), beside the serial number.
5. Rename a running computer everywhere the name is held: the OS hostname, `/etc/hosts` on
   Linux, and the remote-access network. Then check that you can log in under the new name.

## Setting up a Raspberry Pi

1. Use the organization's prepared image when there is one (add-on). Otherwise flash the
   current Raspberry Pi OS with Raspberry Pi Imager and set the hostname, user and network in
   its OS customisation.
2. Never apply Imager's OS customisation on top of a prepared image. It rewrites the user,
   network and hostname setup that the image carries.
3. Set the hostname before the first boot (with a prepared image, the add-on says where).
4. Keep remote login working for whoever supports the computer (add-on).
5. After the first boot, check that:
   - the computer is on the network under its name;
   - you can log in, and `sudo` works;
   - the hardware it drives answers (e.g. `i2cdetect -y -q 1` lists the expected I2C
     addresses). Record the result in the unit's test record.

## Reusable images

An image that holds network credentials or a join key for a remote-access network is a
secret.

1. Keep it off synced folders (OneDrive, Dropbox), shared drives, git and email. Store it on
   a guarded drive.
2. Beside it, keep a README listing:
   - what it was built from (OS release, tools and their versions);
   - its SHA-256;
   - the keys and accounts inside it, so they can be revoked if the drive is lost.
3. Rebuild it when a key expires or the OS has a new release. Computers already set up are
   not affected.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/lab-computers/lab-computers-private-addon.md`. It adds
local conventions. Where it conflicts with this file, the add-on applies. Neither may conflict
with an SOP.
