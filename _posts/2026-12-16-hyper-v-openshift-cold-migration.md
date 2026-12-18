---
title: "Hyper-V to OpenShift Virtualization — Planning Your First Cold Migration"
description: "Size a Hyper-V cold migration to OpenShift Virtualization with MTV 5. Check WinRM and the SMB disk share separately, and set a rollback deadline first."
date: 2026-12-16 08:00:00 -0600
categories: [OpenShift, Virtualization]
tags: [openshift, openshift-virtualization, migration, mtv, hyper-v]
permalink: /posts/hyper-v-openshift-cold-migration/
youtube_short: "rr5NZHmI-1s"
youtube_short_at: "2026-12-20T09:00:00-06:00"
social_title: |-
  Plan a Hyper-V
  cold migration
social_label: OpenShift Virtualization
social_subtitle: MTV 5 · Downtime · Rollback
---

If I have a two-hour maintenance window and it takes 25 minutes to get the original application back online, I have 95 minutes to decide whether the migration worked. At minute 96, the team has already spent a minute it promised to the business.

That’s where I’d start a Hyper-V migration to OpenShift Virtualization. Before I open the migration wizard, I want a clock, a recovery plan and someone who can tell me whether the application works.

> Personal site note. These views are my own and do not necessarily represent Red Hat.
> The numbers below are a worked planning example. Replace them with measurements from your environment.
{: .prompt-info }

## What changes if you’ve been moving VMware VMs?

Red Hat’s [December 11 announcement for Migration Toolkit for Virtualization (MTV) 5](https://www.redhat.com/en/blog/expanding-your-migration-paths-whats-new-red-hats-migration-toolkit-virtualization-5) introduced production support for Windows and Linux guests from standalone Hyper-V hosts and Windows Server Failover Clusters. The supported path in MTV 5 is **cold migration**.

In my [VMware pre-copy walkthrough](/posts/vmware-precopy-rosa-cutover/), the question was how much changed data would remain when we stopped the application. With Hyper-V, the source VM has to be off before disk transfer begins. The entire transfer goes on the outage clock.

| Planning question | VMware warm migration | Hyper-V cold migration in MTV 5 |
|---|---|---|
| What can I copy while the guest runs? | Initial disk data and successive changes | Plan for the disk copy after shutdown |
| What should I measure? | Whether successive pre-copy rounds shrink | Sustained transfer rate to the destination storage class |
| What can I do before the window? | Pre-copy and verify readiness | Validate access, rehearse with a representative VM and approve mappings |

## A populated inventory proves only half the path

MTV uses Windows Remote Management (WinRM) for discovery and orchestration. It reads the VHD or VHDX files over a Server Message Block (SMB) share. That distinction gives you a useful troubleshooting shortcut. If the VM appears in inventory but the transfer fails immediately, check the disk path before spending another hour on discovery.

I’d build a small worksheet for the first VM. Here’s a fictional example.

| Item | Source | Destination or evidence |
|---|---|---|
| VM | APP-07 on a failover cluster | Project `orders-pilot`, VM `app-07` |
| Network | Virtual switch `Orders-Prod` | Multus network attachment `orders-vlan120`, verified from a test guest |
| OS and data disks | Two VHDX files on separate volumes | Both paths readable via SMB, both mapped to the intended storage class |
| Service | Internal order lookup | Known order returns the expected line items from a client subnet |

On a standalone host, verify the disk paths on that host. For a cluster, record the current owner and check what happens to those paths if ownership changes. I’d repeat the access check after a planned ownership change in the lab. A share that works only on the original owner is a poor dependency for a Saturday cutover.

Before approving the plan, register the Hyper-V source and OpenShift destination in MTV. Check guest support for your installed release, inspect the checkpoint and disk chain, and resolve plan warnings. Verify that the migration account can read each required disk through the configured share. A successful test from an administrator’s laptop tells you little about the path from the migration environment.

Then rehearse with a representative copy in an isolated network. Record when the copy starts, when it ends, how long guest conversion takes and when the application owner completes the first successful lookup. Keep the original VM isolated from the copy wherever duplicate identities could collide.

## Will it fit in two hours?

Suppose the rehearsal moves 480 GiB at an effective 120 MiB/s. Use bytes actually transferred when available. A dynamically expanding disk’s advertised capacity can be a poor proxy. If you only have a capacity figure, label it as an estimate and run a slower scenario too.

**Copy minutes = GiB transferred × 1,024 ÷ effective MiB/s ÷ 60**

For this example, that’s 68 minutes and 16 seconds. I round each copy estimate up to a whole minute for scheduling.

| Activity | Minutes | Clock from a 10 p.m. start |
|---|---:|---|
| Drain requests and shut down the source | 8 | 10:08 p.m. |
| Transfer disks | 69 | 11:17 p.m. |
| Convert with `virt-v2v` and boot | 12 | 11:29 p.m. |
| Validate the application and switch traffic | 10 | 11:39 p.m. |
| Reserved recovery time if validation fails | 25 | 12:04 a.m. |

The happy path fits. The recovery plan misses midnight by four minutes. **I’d decline this window.** There’s also no allowance for a slow shutdown or a late application owner.

With 30 minutes of non-copy work and 25 minutes reserved for recovery, the transfer gets 65 minutes. That requires just over 126 MiB/s sustained. At 150 MiB/s, the copy rounds up to 55 minutes, leaving ten minutes of margin. If your pilot ran alone, repeat it under the concurrency you intend to use. Four VMs sharing one SMB path may change that decision.

{% include hyperv-window-calculator.html %}

## Make the decision while you can still reverse it

For APP-07, I’d agree on three checkpoints before anyone shuts down Hyper-V.

1. **Before the copy**, drain traffic, pause scheduled writers, verify the recovery point and confirm the source stays off. Record the last completed order ID.
2. **Before opening traffic**, boot the target on a controlled path. Check both disks, IP configuration, DNS and service dependencies. Have the owner retrieve that order through the application from the client network. Keep production writes blocked.
3. **At the deadline**, require an explicit decision. If validation is incomplete, stop the migration safely, confirm the target is isolated and off, restore the source network path, start the original VM and repeat the lookup. Time that whole sequence in rehearsal, including traffic restoration.

Once the target accepts production writes, the source can be stale. At that point, powering it back on could lose orders. Agree in advance who can authorize a data reconciliation or a forward repair and how the team will capture writes made after cutover.

My first pilot would be a small application with a real dependency, a willing owner and a repeatable business transaction. A blank test VM will tell you the disks can move. APP-07 tells you whether you can keep the promise you made for midnight.

For the recovery discussion, see [Roll Back After Migrating to OpenShift Virtualization](/posts/vmware-to-openshift-migration-rollback/).

## The solutions architect takeaway

The Hyper-V source has to be off before MTV 5 copies the disks, so the whole transfer sits on the outage clock. Separate a WinRM discovery failure from an SMB read failure, measure the copy at the concurrency you will actually run, and name the minute when incomplete validation means you return to the source. Once the target accepts production writes, the source is no longer a rollback.

> Want help planning a Hyper-V cold migration window?
> Reach out to your Red Hat account team, and rehearse one application VM with a measured transfer rate and a timed return to the source before you book production.
{: .prompt-tip }

## Related posts

- [Will Your VMware Pre-Copy Finish Before the ROSA Cutover?](/posts/vmware-precopy-rosa-cutover/)
- [Roll Back After Migrating to OpenShift Virtualization](/posts/vmware-to-openshift-migration-rollback/)
- [VMware Is Only Half the Conversation — What About Your Horizon Desktops?](/posts/horizon-desktops-openshift/)
- [VMware to OpenShift Virtualization: Copy Offload](/posts/mtv-storage-copy-offload-vmware/)

## Further reading

- [What’s new in Migration Toolkit for Virtualization 5](https://www.redhat.com/en/blog/expanding-your-migration-paths-whats-new-red-hats-migration-toolkit-virtualization-5)
- [Migration Toolkit for Virtualization 5.0 release notes](https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/5.0/html/release_notes/ref_rn-5-0_release-notes)
