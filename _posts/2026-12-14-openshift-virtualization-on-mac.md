---
title: "Run OpenShift Virtualization on an Apple Silicon Mac with OpenShift Local"
description: >-
  Run OpenShift Virtualization on an Apple silicon Mac with nested KVM. Follow
  the tested OpenShift Local setup and verify that an ARM64 Fedora guest boots.
date: 2026-12-14 10:19:00 -0600
categories: [OpenShift, Virtualization]
tags: [openshift, openshift-virtualization, homelab]
permalink: /posts/openshift-virtualization-on-mac/
youtube_short: "Iams-36GUDs"
youtube_short_at: "2026-12-19T09:00:00-06:00"
social_label: OpenShift Virtualization
social_title: |-
  Run OpenShift Virtualization
  on Apple silicon
social_subtitle: OpenShift Local · Nested KVM · ARM64 Fedora
---

> Personal lab note. These views are my own and do not necessarily represent Red Hat. CRC documents nested virtualization as unsupported. This walkthrough uses an internal CRC configuration file and is specific to the installer and release I tested. Use a disposable local cluster. [OpenShift Local requirements](https://crc.dev/docs/installing/)
{: .prompt-info }

Red Hat OpenShift Local already runs OpenShift inside a Linux VM on your Mac. To run an OpenShift Virtualization guest inside that cluster, the Linux node needs access to hardware virtualization of its own.

On my M4 Pro, the bundled `vfkit` hypervisor supported nested virtualization, but CRC launched it without the `--nested` flag. I added a wrapper for that one CRC instance, restarted it, and verified that the OpenShift node could see `/dev/kvm`. OpenShift Virtualization 5.0.0 then booted an ARM64 Fedora guest using QEMU with `-accel kvm`. The guest also answered an HTTP health check. [Apple’s nested virtualization API](https://developer.apple.com/documentation/virtualization/vzgenericplatformconfiguration/isnestedvirtualizationsupported) · [vfkit nested virtualization change](https://github.com/crc-org/vfkit/pull/327)

## 1. Install OpenShift Local and size the instance

This walkthrough uses **CRC 2.65.0** with **OpenShift 5.0.0** on an **Apple M4 Pro with 48 GiB of unified memory**. Apple exposes nested virtualization on M3 and later, and CRC requires macOS 15 or later. Install the macOS package from Red Hat, have your Red Hat pull secret available for the first start, and check that the bundled `vfkit` exposes `--nested`. The test guest uses an ARM64 image. [Red Hat OpenShift Local downloads](https://console.redhat.com/openshift/create/local) · [CRC 2.65.0 release notes](https://github.com/crc-org/crc/releases/tag/v2.65.0)

```bash
crc version
/usr/local/crc/vfkit --help | grep -- --nested

crc setup
crc config set cpus 6
crc config set memory 22528
crc config set disk-size 70
crc start
```

The allocation above gives CRC **6 vCPUs, 22 GiB of RAM, and a 70 GiB virtual disk**. Those settings worked on my Mac. On the default allocation, several Virtualization operator pods stayed pending with `Insufficient memory`, and the node reported `DiskPressure` as images accumulated. Leave enough memory and disk space for macOS and the rest of your workloads.

The first start creates the per-instance configuration file. If you already have a CRC instance, save any work in it before stopping it. Resource changes take effect at the next start.

## 2. Enable nested virtualization for the CRC instance

Stop CRC before editing its machine configuration. The script below saves a backup, writes a wrapper beside the instance configuration, and changes `Driver.VfkitPath` to point to it. It leaves the signed Red Hat `vfkit` binary in place. It also checks the original binary path before making any change. [CRC’s vfkit launch code](https://github.com/crc-org/crc/blob/v2.65.0/pkg/drivers/vfkit/driver_darwin.go)

```bash
crc stop

python3 - <<'PY'
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

machine = Path.home() / ".crc/machines/crc"
config = machine / "config.json"
backup = machine / "config.pre-nested.json"
wrapper = machine / "vfkit-nested"
original = config.read_bytes()
settings = json.loads(original)

vfkit = Path("/usr/local/crc/vfkit")
if settings["Driver"]["VfkitPath"] != str(vfkit) or not os.access(vfkit, os.X_OK):
    raise SystemExit("Unexpected vfkit path. Check the CRC version and config first.")

with backup.open("xb") as file:
    file.write(original)
backup.chmod(0o600)

wrapper.write_text('#!/bin/sh\nexec /usr/local/crc/vfkit --nested "$@"\n')
wrapper.chmod(0o700)
settings["Driver"]["VfkitPath"] = str(wrapper)

with NamedTemporaryFile("w", dir=machine, delete=False) as file:
    json.dump(settings, file, indent=2)
    file.write("\n")
os.replace(file.name, config)
PY

crc start
```

Before installing the operator, check for KVM inside the Linux node. A working macOS hypervisor tells you that CRC itself can run. The device check tells you whether CRC can run another guest inside it.

```bash
oc --context=crc-admin get nodes
oc --context=crc-admin debug node/crc -- \
  chroot /host ls -l /dev/kvm /dev/vhost-net
```

Before the change, `/dev/kvm` was absent on my CRC node. After the change, both devices were present.

## 3. Install OpenShift Virtualization

Use the Red Hat catalog’s `stable` channel on OpenShift 5.0.0. Save this as `virt-operator.yaml` and apply it to the local cluster. The `Subscription` installs the operator in `openshift-cnv`.

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-cnv
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: kubevirt-hyperconverged-group
  namespace: openshift-cnv
spec:
  targetNamespaces:
    - openshift-cnv
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: kubevirt-hyperconverged
  namespace: openshift-cnv
spec:
  name: kubevirt-hyperconverged
  channel: stable
  installPlanApproval: Automatic
  source: redhat-operators
  sourceNamespace: openshift-marketplace
```

```bash
oc --context=crc-admin apply -f virt-operator.yaml
oc --context=crc-admin -n openshift-cnv get csv -w
```

Wait for the operator’s ClusterServiceVersion to reach `Succeeded`, then create the `HyperConverged` resource. I disabled automatic imports of the default boot images to save disk space because the test VM uses a container disk directly. [OpenShift Virtualization installation](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/virtualization/installing) · [Version 5.0 boot-image import settings](https://docs.okd.io/5.0/virt/storage/virt-automatic-bootsource-updates.html)

```yaml
apiVersion: hco.kubevirt.io/v1beta1
kind: HyperConverged
metadata:
  name: kubevirt-hyperconverged
  namespace: openshift-cnv
spec:
  workloadSources:
    enableCommonBootImageImport: false
```

Save that as `virt-instance.yaml`, apply it, and verify that the operator is available and the node advertises KVM to workloads.

{% raw %}
```bash
oc --context=crc-admin apply -f virt-instance.yaml

oc --context=crc-admin -n openshift-cnv wait \
  --for=condition=Available hyperconverged/kubevirt-hyperconverged \
  --timeout=10m

oc --context=crc-admin get node crc \
  -o go-template='{{index .status.allocatable "devices.kubevirt.io/kvm"}}{{"\n"}}'
```
{% endraw %}

My node reported `1k` for the KVM resource. If the value is missing, check `/dev/kvm` again and inspect the `virt-handler` DaemonSet before creating a VM.

## 4. Boot an ARM64 test VM

Save the following as `mac-virt-smoke.yaml`. It uses the same pinned ARM64 Fedora container disk as my running lab VM. The `Once` run strategy starts the VM once, and the container disk keeps this test independent of boot-image imports and persistent storage. [KubeVirt container disks](https://kubevirt.io/user-guide/storage/disks_and_volumes/)

```yaml
apiVersion: kubevirt.io/v1
kind: VirtualMachine
metadata:
  name: mac-virt-smoke
  namespace: crc-virt-check
spec:
  runStrategy: Once
  template:
    spec:
      domain:
        resources:
          requests:
            memory: 2Gi
        devices:
          disks:
            - name: rootdisk
              bootOrder: 1
              disk:
                bus: virtio
          interfaces:
            - name: default
              masquerade: {}
      networks:
        - name: default
          pod: {}
      volumes:
        - name: rootdisk
          containerDisk:
            image: quay.io/containerdisks/fedora@sha256:636f0f015e1a5c6f1dc147f62eecb1187a8b8b555dfa3b43de9dd366dd84fff3
```

```bash
oc --context=crc-admin create namespace crc-virt-check
oc --context=crc-admin apply -f mac-virt-smoke.yaml
oc --context=crc-admin -n crc-virt-check get vmi mac-virt-smoke -w
```

Once the VMI is `Running`, open its serial console to confirm that Fedora booted. To check hardware acceleration, inspect the launcher’s startup log for `-accel kvm`.

```bash
virtctl --context=crc-admin -n crc-virt-check console mac-virt-smoke

oc --context=crc-admin -n crc-virt-check logs --tail=-1 \
  -l kubevirt.io/domain=mac-virt-smoke -c compute |
  grep -qF -- '-accel kvm' && echo 'QEMU is using KVM'
```

The checks answer different questions. The VMI phase shows that OpenShift started the instance. The serial console shows that the guest booted. The QEMU flag confirms hardware acceleration.

## 5. Measure the performance cost on an M4 Pro

I compared a Fedora 45 ARM64 container with a separate Fedora 45 ARM64 VM on the same OpenShift Local 5.0.0 cluster. The VM had one vCPU and used hardware-accelerated KVM. Both the container and the VM launcher had a verified one-CPU limit. I ran one workload at a time and report medians from three runs.

The single-threaded `sysbench` CPU test measured **5,028 events/s in the container** and **4,771 events/s in the VM**, a **5.1% drop**. The storage difference was larger.

| Disk workload | Container (MiB/s) | VM (MiB/s) | Container p99 (ms) | VM p99 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Sequential read | 13,931 | 8,220 | 1.00 | 2.28 |
| Sequential write | 6,247 | 3,159 | 2.24 | 38.01 |
| Mixed random read | 36.42 | 7.02 | 0.138 | 0.913 |
| Mixed random write | 15.67 | 3.05 | 0.342 | 0.987 |

I used `fio` 3.42 with direct I/O and `libaio` against a prewritten 1 GiB scratch file. Sequential reads and writes used 1 MiB blocks at queue depth 8. The mixed test used 4 KiB blocks at queue depth 1, with 70% reads and 30% writes. Each run measured 12 seconds after a 2-second warmup. The p99 values are medians of the per-run I/O completion percentiles. [fio output documentation](https://fio.readthedocs.io/en/latest/fio_doc.html#interpreting-the-output)

The container wrote to an XFS-backed Kubernetes `emptyDir`. The VM wrote to ext4 on a virtio scratch disk backed by a qcow2 file, with QEMU configured for `cache=none`. The VM delivered about **81% less throughput** in both directions of the mixed test. That gap reflects the full storage paths, including the filesystems and virtual disk layers. Repeated passes over the same 1 GiB file can still benefit from host-side caching even with direct I/O inside Linux. Treat the sequential figures as warm lab results for this setup.

## If the local cluster gets stuck on restart

If CRC reports that its VM is running but the OpenShift API stays unreachable, check `kubelet` and CRI-O inside the CRC VM before reinstalling anything. I hit a CRI-O startup stall involving an existing Multus configuration. Moving the generated config aside and letting Multus recreate it brought the cluster back. That was recovery for a specific symptom in this lab. [CRI-O and Multus startup issue and recovery](https://github.com/okd-project/okd/issues/2361)

If you need to undo the launcher change, stop CRC, restore `Driver.VfkitPath` to `/usr/local/crc/vfkit` using the saved configuration as a reference, and start CRC again. Nested guests require the nested launch setting, so stop them before reverting it. Recheck the launcher after recreating or upgrading the CRC instance.

## Wrap-up

The working setup was CRC 2.65.0 with enough headroom for the operator, `vfkit --nested` for the instance, and an ARM64 guest disk. Verifying `/dev/kvm` first kept the rest of the work focused on OpenShift. Once the Fedora guest was running, I used it to test [an alert that fired and cleared without restarting the VM](/posts/openshift-vm-unresponsive-alert/).

## Related posts

- [How to Alert on an Unresponsive OpenShift VM Without Restarting It](/posts/openshift-vm-unresponsive-alert/)
- [Upgrading OpenShift While VMs Stay Running](/posts/upgrading-openshift-while-vms-stay-running/)

## Further reading

- [OpenShift Local installation and requirements](https://crc.dev/docs/installing/)
- [KubeVirt on ARM64](https://kubevirt.io/user-guide/cluster_admin/virtual_machines_on_Arm64/)
