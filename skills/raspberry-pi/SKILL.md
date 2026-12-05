---
name: raspberry-pi
description: Set up a Raspberry Pi for a built unit or a lab bench, with a name, remote login and working I2C, and keep a reusable SD card image safe. Use when flashing an SD card, renaming a running Pi, or making or rebuilding a prepared image.
metadata:
  rev: A
  status: draft
---

# Raspberry Pi

Name every Pi by the [naming](../naming/SKILL.md) skill. A Pi that is part of a built unit
carries the unit's serial number in its hostname.

## Flashing

1. Use the organization's prepared image when there is one (add-on). Otherwise flash the
   current Raspberry Pi OS Lite with Raspberry Pi Imager, and set the hostname, user, Wi-Fi
   and SSH in its OS customisation.
2. Never apply Imager's OS customisation on top of a prepared image. It rewrites the user,
   network and hostname setup that the image carries.
3. Set the hostname before the first boot.
4. On Windows, `wsl --mount` usually cannot attach a USB SD card reader. To change an image
   with Linux tools, work on the image file instead: attach it as a loop device in WSL, edit
   it, then flash the file with Imager.

## Users and sudo

On Raspberry Pi OS Trixie, a user created from a `userconf` file on the boot partition is in
the `sudo` group, but `sudo` asks for that user's password. Somebody must know the password:
set one that is kept in the team's password manager, not a random one that nobody sees.

## Renaming a running Pi

```bash
sudo hostnamectl set-hostname <name>
sudo sed -i "s/^127\.0\.1\.1.*/127.0.1.1\t<name>/" /etc/hosts
```

Then rename it on the remote-access network (add-on), and log in under the new name. Without
the `/etc/hosts` line, every `sudo` warns that it cannot resolve the host.

## Check after the first boot

1. The Pi is on the network under its name, you can log in, and `sudo` works.
2. I2C, if the unit uses it, is on: either `sudo raspi-config nonint do_i2c 0`, or before the
   first boot `dtparam=i2c_arm=on` in `config.txt` plus `i2c-dev` in
   `/etc/modules-load.d/`.
3. `i2cdetect -y -q 1` lists the expected addresses. Use `-q`: some sensors (e.g. Sensirion
   SGP40) do not answer the default read probe.
4. Record the results in the unit's test record.

## Reusable images

A prepared image that holds network credentials or a join key for a remote-access network is
a secret.

1. Keep it off synced folders (OneDrive, Dropbox), shared drives, git and email. Store it on
   a guarded drive.
2. Beside it, keep a README listing:
   - what it was built from (OS release, tools and their versions);
   - its SHA-256;
   - the keys and accounts inside it, so they can be revoked if the drive is lost.
3. Rebuild it when a key expires or the OS has a new release. Pis already set up are not
   affected.

## Organization add-on

If the private playbook is cloned beside this repo, also read
`minimal-qms-playbook-private/skills/raspberry-pi/raspberry-pi-private-addon.md`. It adds
local conventions. Where it conflicts with this file, the add-on applies. Neither may conflict
with an SOP.
