---
title: Tools & Calculators
order: 5
permalink: /tools/
icon: fas fa-calculator
social_label: OpenShift field guides
social_subtitle: Migration · Capacity · Upgrades · AI costs
description: Plan VMware migrations, worker capacity, live migration bandwidth, GPU demand, upgrade windows and token costs.
---

Choose a planning scenario or [check spare capacity](#estimate-spare-capacity) on an existing cluster. Replace the sample values with measurements from your environment. Calculations run in your browser.

{% include planners.html %}

For a worked example, see [VMware pre-copy and cutover timing](/posts/vmware-precopy-rosa-cutover/). For AI workloads, compare the estimate with a [measured inference benchmark](/posts/openshift-shared-kv-cache-benchmark/).

## Estimate spare capacity

[Open the VM capacity calculator](/posts/openshift-virtualization-spare-capacity/#try-the-capacity-calculator)

Enter your worker count, CPU and memory budgets, growth estimate and number of unavailable hosts. Run one scenario per worker pool. Check placement constraints separately before scheduling a drain.

## Review a migration wave

[Download the 24-point readiness checklist (Excel)](/assets/downloads/openshift-virtualization-production-readiness.xlsx)

Make a copy for each wave. Record an owner, evidence and a decision for each check. Use the [production readiness guide](/posts/openshift-virtualization-production-readiness/) to review gaps with the application team.

## Reproduce a guest alert

Read the [lab instructions](/posts/openshift-vm-unresponsive-alert/) before applying any manifests. The CRC monitoring example is specific to the lab environment.

- [Lab workload (YAML)](/assets/downloads/openshift-vm-unresponsive-alert/vm-alert-lab.yaml)
- [CRC metrics configuration (YAML)](/assets/downloads/openshift-vm-unresponsive-alert/crc-kubevirt-metrics.yaml)
- [Guest alert rule (YAML)](/assets/downloads/openshift-vm-unresponsive-alert/vm-guest-alert.yaml)
- [Recorded test observations (JSON)](/assets/downloads/openshift-vm-unresponsive-alert/vm-alert-evidence.json)

Prefer to run these offline? The seven calculators are packaged in the [OpenShift architecture calculators repository](https://github.com/thomasphall/openshift-architecture-tools).
