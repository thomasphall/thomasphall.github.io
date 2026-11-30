---
title: "What Day 0 NVIDIA Vera Rubin Support Means for OpenShift"
description: >-
  What Red Hat's Vera Rubin support enables at launch, and how OpenShift
  teams can verify GPU passthrough, container support, and the node upgrade path.
date: 2026-11-30 00:00:00 -0600
categories: [OpenShift, Virtualization]
tags: [openshift, openshift-virtualization, bare-metal]
permalink: /posts/openshift-nvidia-vera-rubin-day-0/
social_title: |-
  NVIDIA Vera Rubin
  Day 0 on OpenShift
social_label: OpenShift Operations
social_subtitle: GPU passthrough · Release scope · Upgrades
---

> Personal site note. These views are my own and do not necessarily
> represent Red Hat.
{: .prompt-info }

In my [OpenShift Virtualization 4.22 on NVIDIA HGX post](/posts/openshift-virtualization-nvidia-hgx/),
I started with one row in NVIDIA's certification list. It names OpenShift
Container Platform 4.22, OpenShift Virtualization 4.22, and Hopper NVL8.
That level of detail is what makes the listing useful when you have to sign
off on a design. With NVIDIA Vera Rubin, I'd start by asking for that same
level of detail for the rack, the OpenShift release, and the workload I
plan to run. [NVIDIA-Certified Hypervisors list](https://docs.nvidia.com/certification-technology/certified-hypervisors/hypervisors-list)

## What Red Hat enables at launch

Red Hat Enterprise Linux (RHEL) for NVIDIA is a specialized RHEL edition
that brings in hardware enablement for new NVIDIA platforms. For version
26.03, Red Hat describes changes to the Linux kernel, QEMU, and libvirt.
The release notes document GPU passthrough for Vera Rubin, which gives
a virtual machine direct access to a GPU. If a workload needs shared
virtual GPUs (vGPUs), check that mode separately. The vGPU entry in the
same release notes names Grace Hopper and Grace Blackwell.
[Red Hat's RHEL for NVIDIA overview](https://www.redhat.com/en/blog/rhel-nvidia-delivers-trusted-foundation-next-gen-ai-workloads) ·
[RHEL for NVIDIA 26.03 release notes](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux_for_nvidia/26.03/whats_new-26_03_new_features_and_enhancements)

The OpenShift release and its node image have their own version and support
status. Red Hat OpenShift for NVIDIA uses custom Red Hat Enterprise Linux
CoreOS (RHCOS) images built on RHEL for NVIDIA. Its 26.02 release notes
describe a Single Node OpenShift Technology Preview based on OpenShift
Container Platform 4.22 and RHEL for NVIDIA 26.02. The Vera Rubin
passthrough entry above is for **RHEL for NVIDIA 26.03**. Before I put a
Vera Rubin VM on an OpenShift deployment plan, I'd want the documentation
for the OpenShift release and node image that support that configuration.
[OpenShift for NVIDIA 26.02 release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_for_nvidia/26.02/whats_new-new_features_and_enhancements) ·
[OpenShift for NVIDIA documentation](https://docs.redhat.com/en/documentation/red_hat_openshift_for_nvidia/26.02/discover-about_ocp_for_nvidia)

## Decide where the first workload runs

For a VM, I'd verify the exact system, firmware, RHCOS image, OpenShift
Virtualization release, guest OS, and NVIDIA driver. I'd also check the
number of GPUs the guest needs and which GPU and network connections it
needs to see. A VM that can see one GPU has passed an initial check. If the
application needs several GPUs or direct access to a high-speed network
interface, run a representative job with that configuration. Check NVIDIA's
certification scope for the platform and VM configuration if certification
is a requirement. [NVIDIA hypervisor certification scope](https://docs.nvidia.com/certification-technology/certified-hypervisors)

For containerized inference, I'd verify the OpenShift release and node
image alongside the NVIDIA GPU Operator, driver, and serving runtime
versions. Then I'd deploy one representative model on the intended node
pool and record startup time, time to first token, and throughput under the
load I expect. If the deployment spans nodes, I'd repeat the test across
those nodes with the intended network. The [OpenShift AI 3.5 post](/posts/openshift-ai-3-5-features/)
covers the serving side of that decision.
[NVIDIA GPU Operator platform support](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/26.3/platform-support.html)

For either path, I'd keep a short record of the exact versions tested, where
each component's support is documented, and who opens the first case if
it fails. That gives the on-call engineer something to compare with the
running configuration after the first upgrade.

## Rehearse the first update

Red Hat's RHEL for NVIDIA lifecycle policy describes a forward-only release
model. Red Hat supports the latest version and leaves previous versions
without new fixes once the next version ships. Red Hat also describes a path
back to standard RHEL for hosts once the required enablement reaches a
stable RHEL release. For OpenShift nodes, I'd use the update and transition
instructions for the OpenShift release and its node image.
[RHEL for NVIDIA lifecycle policy](https://access.redhat.com/support/policy/updates/RHEL_for_NVIDIA)

I'd make one update rehearsal part of the pilot. Record the starting image
and driver, update through a documented path, and rerun the same VM or model
test. Include a node restart and check how long it takes to resume service.
If the pilot uses Single Node OpenShift, measure the interruption directly.
For a design that needs to survive losing a GPU node, test recovery on the
supported multi-node configuration you plan to deploy.

## The solutions architect takeaway

The HGX certification gives me a precise configuration to look up. For a
Vera Rubin evaluation, I'd ask for the same precision from the first design
review. Bring the exact hardware and software versions, a representative
workload result, and the outcome of the first upgrade rehearsal. Those
three pieces are what I'd use to decide whether the pilot is ready to
become a service someone has to operate.

## Further reading

- [Red Hat's Vera Rubin collaboration announcement](https://www.redhat.com/en/about/press-releases/red-hat-nvidia-pair-enterprise-open-source-rack-scale-ai-faster-production-ready-innovation)
- [RHEL for NVIDIA 26.03 documentation](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux_for_nvidia/26.03)
- [NVIDIA AI Enterprise infrastructure support matrix](https://docs.nvidia.com/ai-enterprise/support-matrix/latest/index.html)

## Related posts

- [OpenShift Virtualization 4.22 on NVIDIA HGX](/posts/openshift-virtualization-nvidia-hgx/)
- [What's New in Red Hat OpenShift AI 3.5](/posts/openshift-ai-3-5-features/)
- [Is OpenShift Virtualization Ready for Your Production VMs?](/posts/openshift-virtualization-production-readiness/)
