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
