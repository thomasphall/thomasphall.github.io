---
title: "Your Encrypted VMware VM Migrated. Will It Boot Unattended?"
description: "Choose a LUKS decryption method in MTV 5, then test whether a RHEL guest can unlock its disks and serve a request after a cold start on OpenShift Virtualization."
categories: [OpenShift, Virtualization]
tags: [openshift-virtualization, vmware, migration, mtv, rhel, luks]
date: 2026-12-22 00:00:00 -0600
permalink: /posts/vmware-luks-unattended-boot/
youtube_short: "V1oMKGu_9Cg"
social_title: |-
  Your encrypted VM moved.
  Will it boot unattended?
social_label: VMware Migration
social_subtitle: MTV 5 · LUKS · Clevis and Tang
---

It's Saturday night. The migration plan reports a successful migration. A Linux administrator types a passphrase at the console, the application comes up, and everyone on the bridge agrees the move went well.

At 2 a.m. on Monday, the VM restarts after patching. Who's going to type the passphrase?

**If the VM booted unattended on vSphere, I'd want to see it boot unattended on OpenShift Virtualization before signing off.** The person who knows the recovery passphrase can stay on the bridge. For this test, their hands stay off the keyboard.

> Personal site note. These views are my own and do not necessarily represent Red Hat. The claims server below is a worked example you can adapt for a migration rehearsal.
{: .prompt-info }

## Two different systems need to unlock the disk

Take a Red Hat Enterprise Linux (RHEL) 9 claims server with Linux Unified Key Setup (LUKS) encryption. The root filesystem lives on one encrypted volume. A second encrypted volume holds scanned documents under `/srv/claims`. The scope here is guest-managed encryption. VMware VM Encryption is a separate feature.

During conversion, the [Migration Toolkit for Virtualization (MTV) 5](https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/5.0/configure-con_migration_of_luks_encrypted_disks) needs access to the encrypted blocks it reads and changes to prepare the guest for the Kernel-based Virtual Machine (KVM) hypervisor. MTV re-encrypts those blocks with the same key.

On Monday morning, RHEL has to unlock its own root volume before it can finish booting. A passphrase you supplied to the migration plan doesn't configure an unattended unlock policy inside RHEL.

I'd put two questions next to each encrypted VM in the migration inventory. **How will MTV get in during conversion? How will the guest get in on every subsequent boot?**

## Choose the MTV method

| If the source VM looks like this | What I'd select in MTV 5 | What I'd verify first |
| --- | --- | --- |
| It already unlocks through Clevis and Tang | Network-bound disk encryption (NBDE) | The LUKS device has the expected Tang binding, and both the OpenShift cluster and migration network can reach Tang. |
| The team manages migration passphrases through Kubernetes Secrets | Use an existing Secret | The Secret is of type `Opaque`, lives in the migration plan's namespace, and has one passphrase per data entry. |
| An authorized operator will provide the passphrases for a one-off move | Manual entry in the wizard | The operator has the correct passphrase for each required device and a separate plan for the next boot. |

In the wizard, look under **Additional setup → Other settings**. The interface applies one decryption method to the whole plan. If you're moving a mix of guests, you can split the plans or configure individual VMs in YAML.

Here's the part of an illustrative `Plan` I'd review with the migration team. The IDs stand in for the source VMs already selected in the plan.

```yaml
spec:
  vms:
    - id: vm-421
      name: claims-01
      nbdeClevis: true
    - id: vm-422
      name: archive-01
      luks:
        name: archive-01-luks
```

**Adding a Secret to the first VM as a fallback won't work.** When both fields are set on the same VM, MTV uses `nbdeClevis` and ignores `luks`. Check **Plan settings → Disk decryption** before you run the plan. [Red Hat's MTV 5 configuration guide](https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/5.0/configure-proc_enabling_nbde_with_clevis)

Keep passphrases out of Git, screenshots, and change tickets. Restrict [access to the Secret](https://kubernetes.io/docs/concepts/security/secrets-good-practices/) and agree on who will retire it after the migration and rollback window.

## Why Tang works during conversion and fails at boot

Clevis is the client inside the guest. With a Tang binding, it uses a network service to unlock the volume. Tang doesn't store a copy of the guest's passphrase.

Suppose the migration network has working Domain Name System (DNS) resolution and a route to `tang.example.com`. The claims VM will run on a different virtual LAN (VLAN) with static addressing. Its early-boot configuration still refers to the interface name it used on vSphere.

Clevis needs the network while RHEL is running from its initial RAM filesystem (`initramfs`), before the encrypted root filesystem is available. If the interface name changed, the guest may never bring up the right network interface card (NIC) at that stage. Entering a recovery passphrase and reaching Tang from a fully booted guest can hide the problem.

I'd capture the following on the source and compare it with the rehearsal VM. Run these read-only checks inside RHEL.

```bash
lsblk -o NAME,TYPE,FSTYPE,UUID,MOUNTPOINT
findmnt --mountpoint / -o TARGET,SOURCE,FSTYPE,UUID
findmnt --mountpoint /srv/claims -o TARGET,SOURCE,FSTYPE,UUID
ip -br link
cat /proc/cmdline
```

Find each device marked `crypto_LUKS` in the `lsblk` output. Use the universally unique identifier (UUID) of each LUKS device in the command below. The filesystem UUID reported by `findmnt` identifies a different layer.

```bash
# Replace the example value with the UUID of the encrypted device.
luks_uuid='REPLACE_WITH_LUKS_UUID'
sudo clevis luks list -d "/dev/disk/by-uuid/$luks_uuid"
sudo lsinitrd "/boot/initramfs-$(uname -r).img" | grep clevis-luks
```

Check each binding against the expected Tang URL. For the root volume, compare the early network settings with the target NIC, address, route, and DNS requirements. The command above inspects the running kernel's image. If patching installed a different kernel for the next boot, inspect that image too.

Red Hat documents [early networking and static IP configuration for RHEL 9](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/security_hardening/configuring-automated-unlocking-of-encrypted-volumes-using-policy-based-decryption_security-hardening) in sections 11.6 and 11.7. I'd make any required changes on a rehearsal guest first.

## The test I'd run before cutover

Use a disposable copy with production writes and background jobs disabled. Give it a network that reproduces the target's boot-time dependencies without putting duplicate guest identities on the production network. Confirm the authorized recovery procedure works before testing an outage.

1. **Start with the VM powered off.** Watch the [VNC console](https://docs.redhat.com/en/documentation/red_hat_openshift_virtualization/4.22/administer-virt_connecting_vnc_console_web) and let the guest boot without input. Record how long it takes to serve the first application request. A prompt that disappears on its own is different from a boot that stalls until someone types.
2. **Open a known claim.** Confirm `/srv/claims` is a separate mount with the expected filesystem UUID. Retrieve a known test document through the application. A successful login alone says very little about the second disk.
3. **Rehearse the failure.** In the lab, block only the test guest's path to Tang and repeat the cold start. For a guest relying solely on that Tang endpoint for automatic root unlock, expect to need recovery. If it boots unaided, identify which other unlock path worked.
4. **Restore connectivity and repeat.** Shut down cleanly and start again with no manual input. Record the boot time, mount identity, and document retrieval result for the change ticket.

If the rehearsal needs a person at the console, I'd keep that VM out of an unattended migration wave until the team fixes the boot path or explicitly accepts a staffed restart procedure. At cutover, keep production writes paused until the checks pass and the [rollback decision](/posts/vmware-to-openshift-migration-rollback/) is clear.

My sign-off for the claims server would fit in one line. **After a cold start, the application returned the right document from the encrypted data disk without anyone entering a passphrase.**
