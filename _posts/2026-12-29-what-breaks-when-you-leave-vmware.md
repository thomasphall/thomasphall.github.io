---
title: "Leaving VMware? The VM Copy Is Rarely What Breaks"
description: "Six things that break after a VMware migration, even when the copy succeeds: disk unlock at boot, the outage clock, desktops, OS conversions, rollback, and the final delta."
categories: [OpenShift, Virtualization]
tags: [openshift-virtualization, vmware, migration, mtv]
permalink: /posts/what-breaks-when-you-leave-vmware/
social_title: |-
  Leaving VMware?
  The copy isn't what breaks.
social_label: VMware Migration
social_subtitle: MTV · Rollback · Cutover windows
---

"Can't we just lift and shift it?"

I hear some version of that in almost every VMware exit conversation. Copying the disks usually works. The Migration Toolkit for Virtualization (MTV) moves the VM, the plan turns green, and the VM boots on OpenShift Virtualization.

**What breaks is everything the old platform was quietly doing for you.** These are the six I'd check before calling a migration wave done. Each one has its own post this year if you want the details.

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

## 1. The VM boots once, with someone typing the passphrase

The migration succeeds. An administrator types the LUKS passphrase at the console and the app comes up. Then the VM reboots after patching at 2 a.m. on Monday, and nobody is there to type it.

MTV needs a way in during conversion, and the guest needs its own way in on every boot after that. Those are separate questions. If the VM unlocked through Clevis and Tang on vSphere, Clevis still needs the network from the initramfs, and a changed interface name can keep it from ever reaching Tang.

**Test an unattended cold boot before you sign off.** [Your Encrypted VMware VM Migrated. Will It Boot Unattended?](/posts/vmware-luks-unattended-boot/)

## 2. The outage clock starts earlier than you think

With a VMware warm migration, MTV copies disks while the source runs, and cutover only moves what's left. Teams get used to that.

Hyper-V in MTV 5 is cold migration. The source has to be off before the copy starts, so the whole transfer sits inside the outage window. Do the math with the slower rate you saw in testing, and include the time it takes to recover if things go wrong. If the recovery plan doesn't fit the window, I'd decline the window.

[Hyper-V to OpenShift Virtualization: Planning Your First Cold Migration](/posts/hyper-v-openshift-cold-migration/)

## 3. The desktops weren't on the server plan

The server team has a date to turn off the last vSphere cluster. Then the desktop team asks where Monday morning's shift logs in.

Horizon desktops have their own questions: what has to survive a logoff, how long a login takes during the morning rush, and what happens when a worker node is out for maintenance. **The server migration date isn't the desktop migration date.**

[VMware Is Only Half the Conversation: What About Your Horizon Desktops?](/posts/horizon-desktops-openshift/)

## 4. Two changes in one window

If a Rocky Linux VM is on both the VMware exit list and the RHEL conversion list, it's tempting to do both at once. Then something breaks and nobody knows which change caused it.

I'd convert to RHEL on vSphere first, run the application through a full business cycle, and then move the proven RHEL VM. One variable per window.

[Should You Convert Rocky Linux to RHEL Before or After Migrating from VMware?](/posts/rocky-linux-before-or-after-vmware/)

## 5. "The old VM is still there" isn't a rollback plan

The source disks are intact, so rollback feels covered. Then the new VM accepts an order.

If that order exists only on the new VM, powering the old one back on brings back an earlier version of the business. **Decide when you can still roll back by restarting the source, and what has to happen to new data after that point.**

[Roll Back After Migrating to OpenShift Virtualization](/posts/vmware-to-openshift-migration-rollback/)

## 6. The final delta doesn't fit the window

Warm migration copies most of the data ahead of time, but cutover still has to move whatever changed since the last snapshot. Add shutdown, conversion, boot, application checks, and some contingency, and see what's left for that copy.

If an incremental round is still running or you can't estimate the remaining data with confidence, hold the cutover.

[Will Your VMware Pre-Copy Finish Before the ROSA Cutover?](/posts/vmware-precopy-rosa-cutover/)

## What I'd put on every wave's checklist

- [ ] Every encrypted VM has booted unattended on the target.
- [ ] The cutover window includes the copy time for cold migrations and the time to recover.
- [ ] Desktops have their own plan and date.
- [ ] Only one major change per VM per window.
- [ ] There's a written point after which rollback means data recovery, not just a restart.
- [ ] The remaining data at cutover is estimated and fits the window.

## Related posts

- [VMware to OpenShift Migration Guide](/start-here/)
- [vSphere to OpenShift Virtualization: Translation Guide](/posts/vsphere-to-openshift-translation-guide/)
