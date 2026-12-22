---
title: "Cross-Cluster VM Live Migration with ACM 2.17"
description: >-
  Enable cross-cluster VM live migration in ACM 2.17 with GitOps, see where MTV and KubeVirt each fit, and verify that the guest keeps running through cutover.
date: 2026-12-02 07:00:00 -0600
categories: [OpenShift, Virtualization]
tags: [openshift, openshift-virtualization, acm, gitops, migration, mtv]
permalink: /posts/acm-217-cross-cluster-vm-live-migration/
youtube_short: "bqg3pyH2xEg"
youtube_short_at: "2026-12-27T09:00:00-06:00"
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.

If I’m emptying an OpenShift Virtualization cluster for maintenance, the first VM I move is a canary with a client making requests throughout the move. I want to answer two questions. Did the guest keep its running state? How long did the client lose service? Those answers can differ even when the migration succeeds.

My earlier fleet post covered what Red Hat Advanced Cluster Management for Kubernetes (RHACM) can see and operate. The ACM 2.17 virtualization docs are out, so this time I’m walking through how I’d enable a pair of clusters in Git, determine which migration path I’m on, and verify the result. Cross-cluster live migration was already available in earlier releases. [Fleet control plane post][fleet] · [ACM 2.17 virtualization guide][acm]

## Enable the integration from Git

On the hub, update the existing `MultiClusterHub` manifest. The example shows the relevant fields at the default name and namespace. Keep the other component entries in the rendered manifest and update the existing entries by name. A GitOps patch that replaces the entire `components` list can drop unrelated overrides. Enable `fine-grained-rbac` if it’s missing and you’re using the documented Fleet Virtualization permissions. Its prerequisites include a self-managed hub and consistent user and group identities across the clusters. [ACM migration setup][acm] · [ACM fine-grained RBAC][rbac]

```yaml
apiVersion: operator.open-cluster-management.io/v1
kind: MultiClusterHub
metadata:
  name: multiclusterhub
  namespace: open-cluster-management
spec:
  overrides:
    components:
      - name: cnv-mtv-integrations
        enabled: true
      - name: fine-grained-rbac
        enabled: true
```

On the hub, add the label to the two existing `ManagedCluster` objects. Here’s an excerpt from a Kustomize overlay that already includes both objects as resources. The JSON patches merge the individual label into each existing labels map. If ACM or another workflow owns registration, have that workflow render the label or use a GitOps mechanism that patches only the label on the existing object. ACM installs OpenShift Virtualization on the labeled managed clusters and MTV on the hub. Check existing operator ownership and subscriptions before opting in. [ACM migration setup][acm]

```yaml
# kustomization.yaml excerpt
patches:
  - target:
      group: cluster.open-cluster-management.io
      version: v1
      kind: ManagedCluster
      name: virt-east
    patch: |-
      - op: add
        path: /metadata/labels/acm~1cnv-operator-install
        value: "true"
  - target:
      group: cluster.open-cluster-management.io
      version: v1
      kind: ManagedCluster
      name: virt-west
    patch: |-
      - op: add
        path: /metadata/labels/acm~1cnv-operator-install
        value: "true"
```

This patch assumes each base object already has a `metadata.labels` map. Add the map in the base if needed. The `~1` escapes the slash in the label key for JSON Patch. Review the rendered diff before syncing. I’d reconcile the hub component first, then opt in the canary pair and verify the install in both contexts before adding more clusters.

```bash
oc --context hub get managedclusters -l 'acm/cnv-operator-install=true'
oc --context hub get clustermanagementaddon \
  mtv-operator kubevirt-hyperconverged kubevirt-hyperconverged-operator
oc --context hub -n openshift-mtv get forkliftcontroller
oc --context virt-east -n openshift-cnv get hco
oc --context virt-west -n openshift-cnv get hco
```

Seeing the add-on objects is the first check. Inspect their installation conditions, then verify the MTV and HyperConverged status and confirm the effective `DecentralizedLiveMigration` gate on both endpoints. ACM documents the corresponding `spec.featureGates.decentralizedLiveMigration` setting on `HyperConverged`. Manage it through the owning configuration if your deployment needs it. For console operators, the 2.17 security guide lists `acm-vm-fleet:admin` on the hub, `acm-vm-cluster-migration:view` for readiness checks, and `kubevirt.io:admin` plus `acm-vm-extended:admin` on both endpoints. Follow the documented binding scopes. [ACM migration setup][acm] · [ACM migration RBAC][rbac] · [MTV prerequisites][mtv-req]

## Which kind of move are you running?

| Workflow | What happens to the guest | What does the work |
| --- | --- | --- |
| In-cluster node migration | A running guest moves to another node in the same cluster. | OpenShift Virtualization uses KubeVirt for the host-to-host move. |
| Cross-cluster live migration | KubeVirt transfers the running guest’s state and applicable storage to the destination. Expect a brief switchover and measure it from the client. | MTV’s Forklift controller orchestrates the plan and prepares the destination. OpenShift Virtualization performs the transfer. |
| MTV cold migration | The source guest is off during the disk copy. The destination boots from migrated storage. | MTV runs a cold plan. |
| MTV warm migration | MTV copies disk data while the source runs, then shuts it down for the final sync and cutover. | MTV runs a warm plan for supported VMware vSphere or Red Hat Virtualization sources. |

Seeing an MTV plan is compatible with a genuine live move. The evidence is a **Live** plan for a running OpenShift Virtualization VM and a KubeVirt state transfer. MTV 2.10 and OpenShift Virtualization 4.20 on both ends are the documented feature floors. Check the support matrix for your exact ACM, OpenShift Virtualization and MTV versions. MTV 2.9 and earlier treat OpenShift Virtualization migrations as cold even when configured as live. If a current live plan can’t pass preflight, resolve the blocker or explicitly plan a cold move with a downtime window. [MTV migration types and workflow][mtv] · [MTV prerequisites][mtv-req]

## Move one VM and watch it from three places

Pick a powered-on canary. Verify CPU compatibility and available capacity. Check the storage and network mappings, the target namespace and any required network attachment definitions, instance types and preferences. Verify the actual intercluster state-transfer path. ACM management connectivity alone doesn’t establish that path. If the client uses a Service, Route, DNS record or external load balancer, have the destination traffic configuration ready and decide who changes it. [MTV planning guide][mtv] · [MTV prerequisites][mtv-req]

From the hub, use Fleet Virtualization to check the source and destination. To build the plan in the MTV wizard, choose **Live migration** after selecting the two OpenShift Virtualization providers and completing the network and storage mappings. If **Live migration** is absent, verify both provider types and the live-migration prerequisites before proceeding. [ACM migration setup][acm] · [MTV plan wizard and live migration workflow][mtv]

1. **From the hub**, watch the MTV plan and record errors against the VM. Inventory, permissions and destination preparation failures can surface here.
2. **From each cluster**, watch `oc --context <cluster> -n <vm-namespace> get vmi,vmim -w` using the appropriate namespace. Confirm that the destination VMI becomes ready and that the source VMI stops after transfer.
3. **From outside both clusters**, run a timestamped application probe and check guest boot ID and a stateful session. Record the longest outage and confirm the destination serves traffic before clearing the change. A VM can keep running while client connections reset.

I’d decide who owns recovery before starting. Once the destination is serving writes, starting the old source can leave two copies with diverging data. A return move needs a fresh preflight and an explicit decision about which copy is authoritative.

## Related posts

- [ACM as the Fleet Control Plane for OpenShift VMs](/posts/acm-openshift-virtualization/)
- [GitOps Should Manage ACM, Not the Cluster](/posts/gitops-should-manage-acm/)

## Further reading

[ACM 2.17 virtualization guide][acm] · [MTV migration planning guide][mtv]

[acm]: https://docs.redhat.com/en/documentation/red_hat_advanced_cluster_management_for_kubernetes/2.17/html/virtualization/acm-virt
[rbac]: https://docs.redhat.com/en/documentation/red_hat_advanced_cluster_management_for_kubernetes/2.17/html/secure_clusters/securing-cluster-intro
[mtv]: https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/2.11/html-single/planning_your_migration_to_red_hat_openshift_virtualization/index
[mtv-req]: https://docs.redhat.com/en/documentation/migration_toolkit_for_virtualization/2.11/html/planning_your_migration_to_red_hat_openshift_virtualization/assembly_provider-specific-requirements-for-migration_mtv
[fleet]: /posts/acm-openshift-virtualization/
