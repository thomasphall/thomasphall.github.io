---
mermaid: true
title: "How to Alert on an Unresponsive OpenShift VM Without Restarting It"
description: >-
  Alert on a running OpenShift VM whose guest stops responding. Follow a tested
  lab with PromQL, console screenshots, and proof that the VM never restarted.
date: 2026-12-14 10:06:00 -0600
categories: [OpenShift, Virtualization]
tags: [openshift, openshift-virtualization, homelab]
permalink: /posts/openshift-vm-unresponsive-alert/
youtube_short: "M9GOcTM9Yt0"
social_label: OpenShift Virtualization
social_title: |-
  Alert when a running VM
  stops responding
social_subtitle: Guest probe · PromQL · No VM restart
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

A VM can stay `Running` in OpenShift Virtualization while the application inside it stops responding. To catch that outage, I paired the VirtualMachineInstance (VMI) phase with an HTTP probe running outside the guest. The rule fires after two minutes of continuous probe failure while the VMI is still `Running`. It has no restart action.

I tested this on Red Hat OpenShift Local 5.0.0 with OpenShift Virtualization 5.0.0 and an ARM64 Fedora guest. My lab used an experimental CRC launch configuration that exposed nested KVM on an Apple M4 Pro. Use a cluster that supports OpenShift Virtualization if you need a supported setup. The same idea of checking application availability independently of VM state also applies when [upgrading OpenShift while VMs stay running](/posts/upgrading-openshift-while-vms-stay-running/). [OpenShift Local requirements](https://crc.dev/docs/installing/)

## How the alert works

```mermaid
flowchart TD
    A["Blackbox Exporter"] -->|HTTP probe| B["Guest health endpoint"]
    A -->|probe_success| C["Prometheus rule"]
    D["KubeVirt metrics"] -->|VMI phase| C
    C --> E{"Probe failed and VM running for two minutes?"}
    E -->|Yes| F["Fire warning"]
    E -->|No| G["No firing alert"]
```

## What happened in the lab

I suspended the HTTP server inside `vm-alert-lab/vm01` with `SIGSTOP`. The Blackbox Exporter probe timed out, `probe_success` dropped to `0`, and the OpenShift console showed one firing instance of `VMGuestUnresponsiveWhileRunning`. The VMI stayed `Running`.

![OpenShift Local Alerting rules showing one firing instance of VMGuestUnresponsiveWhileRunning](/assets/img/posts/openshift-vm-unresponsive-alert/alert-firing.png)

I resumed the same HTTP process with `SIGCONT`. The next successful scrape returned `probe_success=1`, and the rule returned to `inactive`. The rule details showed **Active alerts → None found**.

![OpenShift Local alert rule details showing no active alerts after the guest HTTP endpoint recovered](/assets/img/posts/openshift-vm-unresponsive-alert/alert-cleared.png)

The three observations below are from December 14, 2026, in Central Standard Time.

- **10:01:15 a.m.** The probe returned `1`, the alert was inactive, and guest uptime was 271.81 seconds.
- **10:03:48 a.m.** The probe returned `0`, the alert was firing, and guest uptime was 425.16 seconds.
- **10:05:14 a.m.** The probe returned `1`, the alert was inactive again, and guest uptime was 511.28 seconds.

The VMI UID was `bdb37765-0707-4a84-9806-89f6ab928763` at every observation. The Kubernetes watch reported no deletion or phase change during the test. The Linux boot ID stayed `62fd63e4-873a-4f1e-ab93-d59e6f399244` while uptime increased. Together, those checks show the instance was neither replaced nor rebooted. The HTTP server kept PID `914`, and its Linux process state went from `Ss` to `Ts` and back to `Ss`. [Timestamped observations and Kubernetes watch evidence](/assets/downloads/openshift-vm-unresponsive-alert/vm-alert-evidence.json)

## 1. Deploy the lab and enable monitoring

Use a test cluster with OpenShift Virtualization, platform monitoring, and user workload monitoring enabled. On CRC, the `enable-cluster-monitoring` setting controls platform monitoring. OpenShift enables user workload monitoring through `enableUserWorkload: true` in `data.config.yaml` of the `openshift-monitoring/cluster-monitoring-config` ConfigMap. Add the setting to any existing configuration. [CRC administrative tasks](https://crc.dev/docs/administrative-tasks/) · [OpenShift user workload monitoring](https://docs.redhat.com/en/documentation/monitoring_stack_for_red_hat_openshift/4.22/html/configuring_user_workload_monitoring/preparing-to-configure-the-monitoring-stack-uwm)

The [lab manifest](/assets/downloads/openshift-vm-unresponsive-alert/vm-alert-lab.yaml) creates a Fedora VM, a ClusterIP Service dedicated to that VM, and the Prometheus Blackbox Exporter. The manifest includes the guest probe's ServiceMonitor. The command below pins the ARM64 Fedora disk used in the verified run. Select the test cluster in `oc` and `virtctl` before applying it.

```bash
oc new-project vm-alert-lab
ssh-keygen -t ed25519 -N '' -C vm-alert-lab -f ./lab-ed25519

sed \
  -e "s|LAB_SSH_PUBLIC_KEY|$(cat ./lab-ed25519.pub)|" \
  -e 's|quay.io/containerdisks/fedora:latest|quay.io/containerdisks/fedora@sha256:636f0f015e1a5c6f1dc147f62eecb1187a8b8b555dfa3b43de9dd366dd84fff3|' \
  vm-alert-lab.yaml | oc apply -f -

virtctl -n vm-alert-lab start vm01
oc -n vm-alert-lab rollout status deployment/vm-blackbox
```

## 2. Scrape the guest check and VMI phase

The `vm01-guest-probe` ServiceMonitor in the lab manifest tells user workload Prometheus to scrape the exporter’s `/probe` endpoint every 30 seconds. The exporter checks `http://vm01-health:8080/healthz` and publishes `probe_success`. The ServiceMonitor assigns `guest_vm="vm01"` to that result. [Blackbox Exporter documentation](https://github.com/prometheus/blackbox_exporter) · [OpenShift ServiceMonitor configuration](https://docs.redhat.com/en/documentation/monitoring_stack_for_red_hat_openshift/4.22/html/configuring_user_workload_monitoring/configuring-metrics-uwm)

On my CRC cluster, enabling platform monitoring after installing Virtualization did not create the KubeVirt ServiceMonitor. I applied the following [local ServiceMonitor](/assets/downloads/openshift-vm-unresponsive-alert/crc-kubevirt-metrics.yaml) to collect `kubevirt_vmi_info`. Use the existing KubeVirt monitor if your cluster already collects that metric. `honorLabels: true` preserves the VM namespace on the metric. The YAML skips TLS certificate verification for the local KubeVirt metrics endpoint. [KubeVirt ServiceMonitor implementation](https://github.com/kubevirt/kubevirt/blob/main/pkg/virt-operator/resource/generate/components/prometheus.go)

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: crc-kubevirt-metrics
  namespace: openshift-cnv
spec:
  selector:
    matchLabels:
      prometheus.kubevirt.io: 'true'
  endpoints:
    - port: metrics
      path: /metrics
      scheme: https
      honorLabels: true
      tlsConfig:
        insecureSkipVerify: true
      relabelings:
        - action: keep
          sourceLabels: [__meta_kubernetes_service_name]
          regex: kubevirt-prometheus-metrics
```

In **Observe → Metrics**, verify that both queries return `1`.

```promql
probe_success{namespace="vm-alert-lab", service="vm-blackbox", guest_vm="vm01"}
```

```promql
kubevirt_vmi_info{namespace="vm-alert-lab", name="vm01", phase="running"}
```

## 3. Apply the alert rule

The rule requires both a failed HTTP probe and a running VMI in the same namespace. Each side explicitly selects `vm01`. The corrected aggregation keeps `guest_vm` in the query result so the alert summary can name the affected VM. [Download the verified alert rule](/assets/downloads/openshift-vm-unresponsive-alert/vm-guest-alert.yaml)

{% raw %}
```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: vm01-guest-alert
  namespace: vm-alert-lab
spec:
  groups:
    - name: vm-guest-health
      rules:
        - alert: VMGuestUnresponsiveWhileRunning
          expr: |
            (
              max by (namespace, guest_vm) (
                probe_success{namespace="vm-alert-lab", service="vm-blackbox", guest_vm="vm01"}
              ) == 0
            )
            and on (namespace)
            (kubevirt_vmi_info{namespace="vm-alert-lab", name="vm01", phase="running"} == 1)
          for: 2m
          labels:
            severity: warning
            guest_vm: vm01
          annotations:
            summary: "Guest endpoint for {{ $labels.namespace }}/{{ $labels.guest_vm }} is unresponsive"
            description: "The HTTP probe has failed for at least two minutes while the VMI is Running."
```
{% endraw %}

```bash
oc apply -f vm-guest-alert.yaml
```

## 4. Reproduce the outage and verify continuity

Watch the VMI phase and UID in one terminal. Keep the watch running through recovery.

```bash
oc -n vm-alert-lab get vmi vm01 -w \
  -o custom-columns=PHASE:.status.phase,UID:.metadata.uid
```

In a second terminal, SSH into the guest.

```bash
virtctl ssh -i ./lab-ed25519 fedora@vm/vm01/vm-alert-lab
```

Inside the guest, record the boot ID, uptime, and HTTP PID before the outage. Repeat these checks while the rule is firing and after recovery. [KubeVirt SSH access](https://kubevirt.io/user-guide/user_workloads/accessing_virtual_machines/)

```bash
cat /proc/sys/kernel/random/boot_id
cat /proc/uptime
systemctl show -p MainPID --value vm-health.service
```

Suspend the HTTP process. In **Observe → Alerting → Alerting rules**, clear the default **Platform** filter and search for `VMGuestUnresponsiveWhileRunning`. Wait for **1 Firing**. The timer starts when the rule first observes a failed probe.

```bash
sudo systemctl kill --signal=SIGSTOP vm-health.service
```

Resume the process. After a successful scrape and the next evaluation, open the rule details and confirm that **Active alerts** shows **None found**.

```bash
sudo systemctl kill --signal=SIGCONT vm-health.service
```

## If the alert stays silent

Check the two sides of the rule separately in the metrics console.

| Observation | What to check |
| --- | --- |
| No probe series | Check the exporter target and ServiceMonitor labels. A missing sample cannot satisfy the comparison with zero. |
| Probe returns zero but the rule has no result | Confirm that the running VMI series has the same namespace and the expected VM name. |
| Alert is pending | Check how long both conditions have held. The rule requires two continuous minutes. |

Compare your results with the [recorded lab observations](/assets/downloads/openshift-vm-unresponsive-alert/vm-alert-evidence.json).

## Wrap-up

This lab reproduces an unresponsive HTTP endpoint inside a running guest. In production, the same signal could indicate an application failure, a guest-wide hang, or a network problem along the probe path. If the exporter stops being scraped, `probe_success` can disappear and this rule has no failed sample to evaluate. Monitor exporter scrape health separately if loss of the probe also needs to page someone. The alert and workload signals can then feed a [broader on-call triage workflow](/posts/openshift-ai-on-call-triage/).

## Related posts

- [Upgrading OpenShift While VMs Stay Running](/posts/upgrading-openshift-while-vms-stay-running/)
- [Would an AI Assistant Shorten Your On-Call Triage?](/posts/openshift-ai-on-call-triage/)

## Further reading

- [OpenShift Virtualization monitoring and guest health checks](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/virtualization/monitoring)
- [KubeVirt component monitoring](https://kubevirt.io/user-guide/operations/component_monitoring/)
- [OpenShift user workload alerting and notifications](https://docs.redhat.com/en/documentation/monitoring_stack_for_red_hat_openshift/4.22/html/configuring_user_workload_monitoring/configuring-alerts-and-notifications-uwm)
