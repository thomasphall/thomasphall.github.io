---
title: "Single-Node OpenShift Is Installed. Now Give It Storage and a Registry"
description: >-
  Here's how I used iSCSI to provision persistent volumes from my NAS,
  fixed a stuck snapshot, and brought up the internal image registry
  on a single-node OpenShift cluster.
categories: [Homelab, OpenShift]
tags: [homelab, openshift, single-node-openshift, storage, iscsi, csi, image-registry]
date: 2026-12-24 00:00:00 -0600
permalink: /posts/single-node-openshift-nas-storage-registry/
short: false
social_title: |-
  Installed is not ready.
  Add storage and a registry
social_label: Homelab
social_subtitle: Single-node OpenShift · iSCSI · Snapshots · Registry
---

> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. This is a personal home lab, not
> a reference architecture. I have stripped hostnames, addresses, accounts, and
> anything that maps my house.
{: .prompt-info }

A single-node OpenShift cluster can report every cluster operator available and still be useless for real work. Mine did. The node was Ready, the console loaded, and there was nowhere to put a persistent volume and no internal registry to push an image to.

On bare metal, the internal image registry starts as `Removed`. Without a storage driver, a PVC just sits `Pending`. [How to Get Started with an OpenShift PoC](/posts/getting-started-openshift-poc/) lists the required day-2 order: network configuration, then CSI and StorageClasses, then the internal registry on persistent storage. This post is what that order looked like on my small lab server (6 cores / 12 threads, 32 GB RAM, one internal SSD), with a NAS already on the network holding the bulk storage.

## Why iSCSI from the NAS

I wanted the cluster's volumes to live on the NAS rather than carve up the node's only SSD, and I wanted the same storage to work for virtual machines later.

- I chose block volumes for VM disks so the guest could use the device directly, without an extra filesystem layer on the host. In my setup, the NAS exports each thinly provisioned LUN through its own iSCSI target.
- **Snapshots, clones and expansion** are what OpenShift Virtualization expects from a storage class. The NAS supports LUN snapshots.
- **The link is the ceiling.** The NAS and the server both connect at 1 GbE, so don't expect more throughput than that link gives.

The trade-off is honest: this is one NAS on one network link. It is fine for a lab. It is not a highly available storage design, and I wouldn't describe it as one to a customer.

## Getting the driver running

The NAS vendor's CSI driver supports iSCSI. Three things got in the way before a single PVC worked.

**1. The image I wanted wasn't published.** The container registry's newest published tag was older than the driver release I needed for this Kubernetes version. I built the newer release from source. Two details from that build:

- Cross-compiling for amd64 by running the amd64 Go toolchain under emulation on an arm64 hub crashed with a segmentation fault. Building with the native arm64 toolchain and `GOARCH=amd64` worked.
- The upstream image build expects packages from entitled RHEL repositories. For a lab image, I installed the filesystem tools from a freely available RHEL-compatible rebuild instead.

I loaded the image straight into the node's container storage. That creates a quiet failure mode: **the image exists only on that node.** If the node is reinstalled, the driver pods can't start until the image is rebuilt and loaded again. For anything beyond a lab, push it to a registry the cluster can always reach.

**2. iSCSI needs the initiator on the node.** The node runs an immutable OS, so I enabled `iscsid.service` with a MachineConfig instead of logging in and changing it by hand. That reboots the node once.

```yaml
apiVersion: machineconfiguration.openshift.io/v1
kind: MachineConfig
metadata:
  name: 99-master-enable-iscsid
  labels:
    machineconfiguration.openshift.io/role: master
spec:
  config:
    ignition:
      version: 3.2.0
    systemd:
      units:
        - name: iscsid.service
          enabled: true
```

On a single node, `master` is also the worker, so this one pool covers everything. Wait for the pool to finish before testing storage:

```bash
oc get mcp
oc debug node/<node> -- chroot /host systemctl is-active iscsid
```

**3. The snapshot sidecar was too old.** The upstream manifests shipped a snapshotter sidecar that failed on this Kubernetes version. The first `VolumeSnapshot` stayed `readyToUse: false` with:

```text
sourceVolumeMode is required once set
```

I upgraded the snapshotter sidecar and granted it the `patch` verb on `volumesnapshotcontents`. The snapshot then became ready. **CSI sidecars have their own Kubernetes version requirements.** When a snapshot or resize hangs, check the sidecar versions before blaming the storage.

The driver's credentials for the NAS are in a Secret created out of band, with a NAS account used only by the driver. Not in Git.

## Prove storage with more than "Bound"

A `Bound` PVC tells me the claim has a volume. I still need to prove I can write data, read it back, and restore it from a snapshot. My test namespace exercised each operation I care about:

| Test | What I checked | Result in my lab |
| --- | --- | --- |
| Filesystem PVC | Write a file, read it back, compare checksums | Matched |
| Block PVC (`volumeMode: Block`) | Write a marker at an offset, read it back | Matched |
| Snapshot | `VolumeSnapshot` reaches `readyToUse: true` | Ready after the sidecar upgrade |
| Restore | New PVC from the snapshot, same checksum | Matched |
| Expansion | Grow 1Gi to 2Gi online | `FileSystemResizeSuccessful`, data unchanged |
| Cleanup | Delete PVCs, check the NAS | LUNs and targets gone, no leftover sessions |

Delete the test namespace afterwards and confirm the backing LUNs are actually gone. With a `Delete` reclaim policy, a leftover LUN means something didn't finish.

## Turn on the internal registry

The registry needs a PVC first, then a config change.

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: image-registry-storage
  namespace: openshift-image-registry
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 100Gi
  storageClassName: nas-iscsi
  volumeMode: Filesystem
---
apiVersion: imageregistry.operator.openshift.io/v1
kind: Config
metadata:
  name: cluster
spec:
  managementState: Managed
  replicas: 1
  rolloutStrategy: Recreate
  storage:
    pvc:
      claim: image-registry-storage
  defaultRoute: true
```

I use one registry replica and the `Recreate` rollout strategy because [OpenShift requires both](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/registry/setting-up-and-configuring-the-registry) for registry storage backed by a `ReadWriteOnce` (RWO) volume. [RWO limits read-write mounts](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes) to one node. Multiple pods on that node can still share the volume. With `Recreate`, the old registry pod stops before its replacement starts, so I plan for a brief interruption.

The first mount took about four minutes. The kubelet logged two `MountVolume.MountDevice failed` events, first a deadline and then "apparently in use by the system" from `mke2fs`, before the mount succeeded. The pod then became Ready with no restarts. If you see those events on a first attach, give it time before you start deleting things.

Then prove it end to end, not just that the pod is running:

```bash
oc new-project registry-test
oc import-image busybox:latest --from=docker.io/library/busybox:latest --confirm
oc create deployment busybox-pull \
  --image=image-registry.openshift-image-registry.svc:5000/registry-test/busybox:latest
oc get events --field-selector reason=Pulled
```

In my lab the pull from the internal registry took about a second, and the blobs were on the registry PVC. Through the route, `GET /v2/` without credentials returned 401, and with a short-lived service account token it returned 200. The route stays on the LAN and VPN only.

One cleanup detail: deleting the test project removed the namespace, but an empty repository directory stayed on the registry volume. That's normal registry behavior. Blobs are shared and removed by a registry prune, not by deleting a project.

## Prepare it for virtual machines

Once OpenShift Virtualization is installed, its data importer creates a `StorageProfile` for each StorageClass. For VM disks on this storage, I want block volumes:

```yaml
apiVersion: cdi.kubevirt.io/v1beta1
kind: StorageProfile
metadata:
  name: nas-iscsi
spec:
  claimPropertySets:
    - accessModes:
        - ReadWriteOnce
      volumeMode: Block
```

ReadWriteOnce is enough on a single node, because live migration needs a second node anyway. Check `status.claimPropertySets` afterwards to see what the importer actually chose.

## Local disk or iSCSI from the NAS?

**Path A: local storage on the node's own disk** (for example, a local volume manager). Fewer moving parts, no dependency on another machine, and no network in the data path. The cost is capacity limited to that disk, and volumes that are gone with the node.

**Path B: network storage from the NAS over iSCSI.** More capacity, snapshots on the NAS, and volumes that survive a node reinstall. The cost is a dependency on the NAS and the network link, a CSI driver you have to keep compatible, and iSCSI on the node.

I picked Path B because the NAS already holds the lab's bulk data and I want VM disks and snapshots there. If the server had a spare disk and I only needed a few PVCs, Path A would be the smaller change.

## Solutions architect takeaway

1. **"Installed" is not "ready."** Put storage and the registry on the acceptance checklist, then prove one workload.
2. For the OpenShift image registry on RWO storage, use one replica and `Recreate`.
3. **Check sidecar versions when snapshots hang.** The storage may be fine.
4. **Know where your images come from.** A driver image loaded by hand onto one node is a rebuild waiting to surprise you.
5. **Say what the lab is.** One NAS on 1 GbE is a good lab design and a poor production availability story.

## Related posts

- [How to Get Started with an OpenShift PoC](/posts/getting-started-openshift-poc/)
- [OpenShift Storage Performance: Disks, IOPS, Architectures](/posts/openshift-storage-performance/)
- [Pure FlashArray on Single Node OpenShift with NVMe/TCP](/posts/pure-flasharray-sno-nvme-tcp/)
- [My Home Lab: One Always-On Hub and a GPU That Is Allowed to Sleep](/posts/home-lab-overview/)
