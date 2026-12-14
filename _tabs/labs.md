---
title: Labs & Guides
order: 6
permalink: /labs/
icon: fas fa-flask
social_label: Hands-on OpenShift
description: Reproduce a VM alert, test storage and measure inference latency.
---

## Build a local lab

1. [Tour the home lab](/posts/home-lab-overview/) to see which services run continuously.
2. [Boot an ARM64 VM on Apple silicon](/posts/openshift-virtualization-on-mac/) with the experimental nested KVM setup.
3. [Simulate a stalled application](/posts/openshift-vm-unresponsive-alert/) and verify the guest stays up. Get the [manifests and evidence](/tools/).

## Prepare for a maintenance window

1. [Benchmark a representative VM](/posts/benchmark-openshift-vms-before-migration/) before moving a wave.
2. [Rehearse a node drain](/posts/openshift-virtualization-vm-maintenance-capacity/) and record the elapsed time.
3. [Verify a cross-cluster migration](/posts/acm-217-cross-cluster-vm-live-migration/) from the client and guest.

## Measure an AI workload

- [Compare cold and warm inference](/posts/openshift-shared-kv-cache-benchmark/) to decide whether sharing a cache is worth the overhead.
- [Replay an on-call incident](/posts/openshift-ai-on-call-triage/) and compare diagnosis times.

## Run the examples locally

- [Did the guest restart?](https://github.com/thomasphall/openshift-virtualization-labs) — Replay an OpenShift Virtualization guest outage and check VM identity, boot ID and alert state across three recorded observations.
- [Plan a VMware cutover](https://github.com/thomasphall/vmware-to-openshift) — Test a migration wave against its outage window using final deltas and per-VM throughput. Includes a 24-point production readiness workbook.
- [OpenShift architecture calculators](https://github.com/thomasphall/openshift-architecture-tools) — Run seven browser-based planning tools offline for VM sizing, maintenance, migration, GPUs, upgrades and inference costs.
- [Measure inference latency](https://github.com/thomasphall/openshift-ai-labs) — Compare time to first token by cache mode and replica placement using a local CSV of request timings.
- [ACM virtualization label overlay](https://github.com/thomasphall/openshift-gitops) — Render an opt-in label for two managed clusters while preserving existing metadata and leaving a third cluster unchanged.
- [Plan for a missing GPU host](https://github.com/thomasphall/homelab-architecture) — Explore a sanitized home lab design with always-on storage and optional GPU compute. Simulate outages without connecting to any device.
