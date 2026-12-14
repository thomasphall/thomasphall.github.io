---
title: Tools & Calculators
order: 5
permalink: /tools/
icon: fas fa-calculator
social_label: OpenShift Virtualization
social_subtitle: Capacity planning · Readiness checklist · VM alert lab
description: Estimate spare capacity, download a production readiness workbook and reproduce a guest availability alert.
---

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
