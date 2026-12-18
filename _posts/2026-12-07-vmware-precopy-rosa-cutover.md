---
title: "Will Your VMware Pre-Copy Finish Before the ROSA Cutover?"
description: "Measure VMware pre-copy rounds, size a migration wave, and budget the application outage window before moving VMware VMs to Red Hat OpenShift Service on AWS."
categories: [OpenShift, Virtualization]
tags: [openshift, rosa, vmware, migration, mtv]
date: 2026-12-07 00:00:00 -0600
permalink: /posts/vmware-precopy-rosa-cutover/
youtube_short: "qW7LImtLERA"
youtube_short_at: "2026-12-23T09:00:00-06:00"
social_title: |-
  Will VMware pre-copy finish
  before the ROSA cutover?
social_label: VMware Migration
social_subtitle: Changed blocks · Transfer rate · Cutover window
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

The first copy of a VMware VM can finish on Tuesday and still leave you with a Friday cutover that runs long. A database can change more blocks during an hour of batch work than it changes during the rest of the afternoon. If you size the window from the first copy alone, you miss the data the migration has to catch up on after the application stops.

Red Hat’s December 2 guide covers moving VMware VMs to Red Hat OpenShift Service on AWS (ROSA) with the Migration Toolkit for Virtualization (MTV). Before I book a production window, I’d use a pilot to find out how much data is likely to remain at shutdown and how long it takes to get the application back. [Red Hat’s VMware-to-ROSA migration guide](https://www.redhat.com/en/blog/migrating-virtual-machines-red-hat-openshift-service-aws)

## What a warm migration actually moves

In a VMware warm migration, MTV copies the disks while the source VM runs. Subsequent rounds copy changed blocks using VMware Changed Block Tracking (CBT), which must be enabled for the VM and each disk. At cutover, MTV shuts down the source VM, transfers the remaining changes, and converts the guest. The target boots from disk. The running memory state stays behind. [MTV 2.12 planning guide, pre-copy and cutover](https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/2.12/pdf/planning_your_migration_to_red_hat_openshift_virtualization/Migration_Toolkit_for_Virtualization-2.12-Planning_your_migration_to_Red_Hat_OpenShift_Virtualization-en-US.pdf#page=12)

Pre-copy can keep taking incremental snapshots until cutover. For the schedule, I call it ready when the initial copy is complete, the latest incremental round has finished, and the remaining delta is small enough to fit the outage budget. The delta can grow again as the source keeps writing.

## Run the pilot under the load you plan to move

Pick a quiet VM, a typical application VM, and a guest with a known write burst. Use the same vSphere-to-ROSA path, destination storage class, and snapshot cadence you intend to use in production. Run a pilot at the planned concurrency as well as a single-VM run. A solo transfer tells you what one VM can do with the path to itself. It can't tell you what happens when several imports share the same source datastore, link, or destination storage.

| Measure | What I’d capture |
| --- | --- |
| Initial copy | Wall-clock duration and bytes copied. Start it early enough that a slow initial transfer leaves time for incremental rounds. |
| Incremental rounds | Snapshot times, start and finish times, and changed bytes transferred where available. Watch whether the rounds stay within cadence during the busiest write period. |
| Effective throughput | Bytes copied divided by transfer time under the planned concurrency, in consistent units. Compare source datastore, network, and target storage behavior if the rate falls. |
| Guest write activity | Guest write rate and the timing of batch jobs. Cross-check against the transferred delta because repeated writes to the same blocks can make guest write volume differ from CBT changed bytes. |
| Application cutover | Time to quiesce and shut down, copy the final delta, convert, boot, and pass an application check from the client network. |

MTV 2.12 documents supported real-time network and storage throughput monitoring. Use those views to spot bottlenecks, and keep timestamps for the steps that happen before the first byte moves and after the last byte arrives. If several VMs make up one service, measure from the first user-visible interruption until the whole service passes its checks. [MTV 2.12 release notes](https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/2.12/html/release_notes/ref_rn-2-12_release-notes)

## Turn the pilot into a go/no-go rule

Suppose a representative VM has a projected **30 GiB** final delta and the pilot sustains **64 MiB/s** for that VM with the rest of the wave running. That’s **8 minutes** for data transfer. If quiescing and shutdown take 4 minutes, conversion and boot take 12, application checks take 6, and you reserve 10 for contingency, budget **40 minutes**. These are illustrative numbers. Use the pilot’s slower observed rates and time the application steps with its owner.

For a **45-minute** window, that leaves **13 minutes** for the final copy after the other steps and contingency. At 64 MiB/s, that’s about **48 GiB** of remaining data. Estimate the delta from the last successful snapshot through the planned source shutdown, allowing for any write-heavy jobs in between. If an incremental round is still in flight or you can't bound the remaining data with confidence, hold the cutover. If you cut the wave size, retest it. Smaller waves help when concurrency is the bottleneck, and a single write-heavy VM can still need its own window.

Set a separate deadline for deciding whether to roll back before the destination accepts writes. Once the new application has accepted a transaction, bringing the old VM back involves deciding what to do with the new data. [Roll Back After Migrating to OpenShift Virtualization](https://thomasphall.github.io/posts/vmware-to-openshift-migration-rollback/)

Before I start a wave, I want three things in the change record: when the last successful incremental snapshot was taken, how much data we expect to remain at shutdown, and how long the service took to pass its checks in rehearsal. If those numbers fit the window at the concurrency we actually tested, the application owner has a defensible basis for the go decision.

## Related posts

- [Hyper-V to OpenShift Virtualization — Planning Your First Cold Migration](/posts/hyper-v-openshift-cold-migration/)
- [Roll Back After Migrating to OpenShift Virtualization](/posts/vmware-to-openshift-migration-rollback/)
- [VMware to OpenShift Migration Guide](/start-here/)
