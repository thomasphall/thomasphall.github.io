---
title: "Should You Convert Rocky Linux to RHEL Before or After Migrating from VMware?"
description: "Use two disposable clones to decide when to convert a Rocky Linux VM to RHEL, what to test on vSphere, and where to draw the OpenShift Virtualization rollback line."
categories: [OpenShift, Virtualization]
tags: [openshift-virtualization, vmware, migration, mtv, rhel, rocky-linux]
date: 2026-12-21 00:00:00 -0600
permalink: /posts/rocky-linux-before-or-after-vmware/
youtube_short: "qeLbls6Qpcs"
social_title: |-
  Convert Rocky Linux to RHEL
  before or after migration?
social_label: VMware Migration
social_subtitle: RHEL · OpenShift Virtualization · Rollback
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

The VMware exit plan has one row for an invoice server. The Linux team has the same server on its list for conversion from Rocky Linux to Red Hat Enterprise Linux (RHEL). Both teams want the same Saturday night.

I'd give the Linux team the first window.

For an eligible Rocky Linux 9 guest, **I'd convert to RHEL 9 on vSphere, run the application through a full business cycle, then move the proven RHEL VM to OpenShift Virtualization.** If the business also wants RHEL 10, I'd put that upgrade on the calendar separately.

The reason starts with a question I want answered before anyone estimates downtime. Which operating system will the Migration Toolkit for Virtualization (MTV) see when it picks up the VM?

## Two tools use the term “conversion”

Convert2RHEL changes the Linux distribution inside the guest. During a VMware migration, MTV uses `virt-v2v` to adapt the guest to run on the Kernel-based Virtual Machine (KVM) hypervisor. If you move first, the guest that goes through that second process is still Rocky Linux.

The [MTV 5 VMware prerequisites](https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/5.0/plan-ref_vmware_prerequisites) call for checking both guest certification on OpenShift Virtualization and support for conversion with `virt-v2v`. As of December 21, 2026, RHEL 9 appears on both lists for the x86-64 example here. I can't find Rocky Linux on either. I'd keep a direct Rocky migration out of a production wave that requires documented support. [Certified OpenShift Virtualization guests](https://access.redhat.com/kb/4234591) · [Supported virt-v2v conversions](https://access.redhat.com/kb/1351473)

The [December 17 Leapp announcement](https://www.redhat.com/en/blog/convert-rocky-linux-and-oracle-linux-red-hat-enterprise-linux-leapp) gives us another option to evaluate. The destination release matters.

| Starting point | Intended result | What I'd put in the plan |
| --- | --- | --- |
| Rocky Linux 9.9 | RHEL 9.9 | Red Hat lists this exact pair as a supported Convert2RHEL path. Check the guest against the remaining prerequisites. |
| Rocky Linux 9 | RHEL 10 in one operation | Red Hat describes this combined Leapp conversion and major upgrade as self-service and unsupported. It currently requires custom repositories. |

The second row changes the distribution and the major release together. If your application vendor certifies the current build only on RHEL 9, that settles the immediate question. Check the [current conversion table](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/8/html/converting_from_a_linux_distribution_to_rhel_using_the_convert2rhel_utility/con_supported-conversion-paths_converting-from-a-linux-distribution-to-rhel) against the exact release in the guest before copying either row into a change request.

## Give both clones the same invoice

Suppose the web front end reads invoices from a database, while a nightly job renders PDFs to a separate disk under `/srv/invoices`. The help desk can sign in and open yesterday's invoice even if tonight's batch is going to fail.

Start with two disposable clones from the same recovery point. Give each clone an isolated network, a test database, and a test output destination. Disable outbound mail and production job triggers. Before changing anything, generate a PDF for a known invoice on each clone. Record the expected total, page count, and output location.

Here's the read-only capture I'd take in the guest before the first change and after each reboot. Substitute the application's actual output directory.

```bash
cat /etc/os-release
uname -r
lsblk -o NAME,TYPE,FSTYPE,UUID,MOUNTPOINTS
findmnt --target /srv/invoices --output TARGET,SOURCE,FSTYPE,OPTIONS
systemctl --failed --no-pager
```

Pay attention to the **target** column. If the directory exists and the data disk failed to mount, `findmnt` might report `/`. The batch can still write a perfectly good PDF. It's now filling the root filesystem, and the downstream process looking on the data volume will never see it.

### Clone A — convert on vSphere first

Use the [Convert2RHEL guide](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/8/html/converting_from_a_linux_distribution_to_rhel_using_the_convert2rhel_utility/index) to run the pre-conversion analysis. Resolve blockers and review third-party packages with the application owner. For this server, I'd specifically check the PDF renderer, its fonts, and the backup agent.

Convert the eligible clone, reboot it on vSphere, and run the invoice job again. Have the downstream process retrieve the file. If the totals are right but the PDF layout changed, you've reproduced a customer-visible problem while the VM still has its original virtual hardware.

Once it passes, migrate that RHEL clone with MTV. Repeat the capture and the job on OpenShift. Check the filesystem’s universally unique identifier (UUID) against the baseline even if the Linux device name changed. Record the elapsed time from application shutdown to the first invoice the downstream process successfully retrieves.

### Clone B — test the proposed shortcut

If someone wants to move Rocky first, start with the MTV prerequisites and the migration plan's validation results. Record any blockers. If the team requires vendor support for every step, the missing Rocky entries are enough to stop here.

If the team has an isolated lab for evaluating that gap, try the move with Rocky still installed, leaving any blocking checks in place. If it boots, run the same invoice test **before** touching the operating system. Then, if the guest meets the conversion prerequisites, convert it to the same RHEL 9 release as Clone A and repeat the test. Keep the target releases identical so the order of operations is the variable you're measuring.

A passing run tells you what worked for this guest in the lab. The support decision still comes from the published matrices. I'd reserve the combined Leapp path for a separate RHEL 10 compatibility exercise.

## What goes in the change ticket

For the first production window, I'd take a recoverable backup of the Rocky VM and prove the restore on an isolated network. After conversion, keep the RHEL VM on vSphere through the nightly invoice run. The application owner signs off when the receiving system picks up the right PDF. Create a fresh recovery point of that working RHEL system.

For the second window, stop the scheduler, let active jobs finish, and record the last invoice the receiving system acknowledged. Keep the source powered off and the target's production jobs disabled while you check the mount and run a test invoice against the test destination.

**If the OpenShift cutover fails before production writes resume, the VM I want back is the working RHEL guest on vSphere.** Isolate the target before restarting the source. Once the target processes real invoices, reconcile the batch ledger and delivered files before enabling either scheduler. Otherwise, a recovery could send a customer the same invoice twice. [Roll Back After Migrating to OpenShift Virtualization](https://thomasphall.github.io/posts/vmware-to-openshift-migration-rollback/)

That's what the extra night on vSphere buys us. When the migration team gets on the bridge, everyone has already seen this version of RHEL produce an invoice the business can use.
