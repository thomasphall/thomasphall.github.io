---
title: "VMware Is Only Half the Conversation — What About Your Horizon Desktops?"
description: "Plan a Horizon 8 2609 pilot on OpenShift Virtualization. Choose one desktop pool, test the morning sign-in rush, and decide when that pilot should expand."
date: 2026-12-16 09:00:00 -0600
categories: [OpenShift, Virtualization]
tags: [openshift, openshift-virtualization, migration, omnissa, horizon]
permalink: /posts/horizon-desktops-openshift/
youtube_short: "pjLFgeenckY"
youtube_short_at: "2026-12-28T09:00:00-06:00"
mermaid: true
social_title: |-
  Where will Horizon
  desktops run?
social_label: OpenShift Virtualization
social_subtitle: Horizon 8 2609 · VDI · Pilot planning
---

Imagine the server team has a date to turn off its last vSphere cluster. Then someone from the desktop team asks where the Monday morning shift is going to log in.

There are 400 desktops in inventory. The desktop team could rebuild most of them from an image. What it needs to reproduce is the five minutes at the start of a shift when 120 people sign in, load their profiles, launch the same application and pick up a headset.

That’s the unit of work I’d take into an Omnissa Horizon pilot on OpenShift Virtualization. **Can the next shift start on time?**

> Personal site note. These views are my own and do not necessarily represent Red Hat.
> The contact center, thresholds and figures in this guide are illustrative. They are not vendor sizing limits or benchmark results.
{: .prompt-info }

## What changed in December

On December 9, Red Hat [announced limited availability of Omnissa Horizon 8 2609 on OpenShift Virtualization](https://www.redhat.com/en/blog/more-choice-virtual-desktops-omnissa-horizon-red-hat-openshift-virtualization). Horizon continues to deliver desktops and applications. OpenShift Virtualization runs the underlying VMs. You can introduce new desktop deployments alongside existing hypervisors, which gives the desktop team room to move one group at a time.

**Start with Omnissa onboarding.** Existing customers can request access through their Omnissa representative or partner. New customers can contact [Omnissa’s limited availability team](mailto:GetHorizon8onOpenShiftLA@omnissa.com). Before quoting a production date, get the applicable deployment guide, supported version combinations, scale targets, licensing terms and escalation process for your design.

The announcement identifies four capabilities worth matching to your inventory.

| Horizon capability in limited availability | What I’d bring to the design review |
|---|---|
| Connection Server, Unified Access Gateway and Horizon Edge can run on OpenShift | Current component locations and a decision about which ones, if any, move with the pilot |
| Automated persistent and nonpersistent Windows single-session pools, with floating and dedicated assignments | Pool settings, assignment rules and a list of everything stored locally |
| Automated Windows Server Remote Desktop Session Host (RDSH) farms for multi-session desktops and published apps | Peak sessions per host, app dependencies and user impact if a host drains |
| Single-session vGPU desktops inherit the GPU profile from the parent golden image VM | Image-to-profile mapping, eligible hosts and capacity during maintenance |

If your inventory includes a Linux desktop pool, a specific cloning workflow or a specialized peripheral, get confirmation for that exact requirement. A supported Windows pool doesn’t settle those questions.

## Sketch the path from the headset to the application

Here’s the logical layout I’d draw for a design review. It separates the login decision from the display session. Actual gateways and session routing depend on the approved Horizon topology.

```mermaid
flowchart TD
    A["External Horizon client"] --> B["Unified Access Gateway"]
    B -->|Sign-in request| C["Horizon Connection Server"]
    C -->|Identity check| D["Directory services"]
    C -->|Broker assignment| E["Windows desktop with Horizon Agent"]
    B -->|Display session| E
    subgraph O["OpenShift Virtualization"]
      E --> F["VM disk on persistent storage"]
    end
    E --> G["User profile share"]
    E --> H["Contact center application"]
```

For an external user, a successful sign-in tells me the broker got far enough to authenticate the user. It says very little about how quickly the profile attaches or whether the headset works. I want timestamps at each handoff so the service desk knows where to start when someone reports a slow desktop.

I’d keep the existing access path in place for the first comparison wherever the approved design allows it. Moving the gateway, changing the image and switching storage in the same test makes a slow login much harder to explain.

## Choose a pool by asking what has to survive logoff

For the contact center, I’d start with a **floating, nonpersistent Windows pool** if the users already work that way. Have one agent change an application preference, save a document in the approved location and sign out. Give the agent a different desktop on the next login. Verify the preference, document and headset selection.

That simple test exposes a surprising amount of local state. A setting saved only inside the original desktop can disappear even when Windows reports a clean sign-out.

For a **persistent desktop**, I’d ask a different question. If we lose the VM disk, which user changes can we restore, how long will it take and who owns that restore? Pick a disposable pilot desktop, restore it and have its assigned user verify the result.

If the business only needs one published application, include an **RDSH farm** in the evaluation. Measure concurrent sessions per host and the effect of one unavailable host. Counting desktops would give you the wrong denominator for that workload.

## Recreate 8 a.m. before buying for noon

Suppose 120 of the 400 users arrive in five minutes. That averages 24 new sessions per minute. A pilot with 24 people logging in over five minutes generates exactly a fifth of that arrival rate. Have those 24 people sign in during one minute instead. You’ve reproduced the average arrival rate for a minute, though you still haven’t tested the sustained burst or full concurrency.

I’d run the same exercise on the current platform first. Use the same endpoints, image build, profile sizes and application transaction. Capture the busiest 30 seconds as well as the five-minute average. Repeat with cold and warm caches and record failed attempts separately.

| Measure | Start and stop | What to inspect if it regresses |
|---|---|---|
| Time to usable application | Credential submission to first successful customer lookup | Authentication, profile attach, policy processing and app startup |
| Profile attach time | Profile attach request to completion | File service latency and concurrent requests |
| Pool recovery | First sign-out to restored ready-desktop count | Image provisioning, VM scheduling and storage latency |
| Call quality | Place a test call, disconnect, reconnect and call again | Audio redirection, endpoint policy and network path |

For a concrete acceptance rule, suppose the current platform’s 95th percentile time to a usable application is 42 seconds. The service owner allows a 10% regression. That makes **46.2 seconds** the proposed ceiling. A 48-second result misses it even if every VM is healthy. Report failed logins alongside the percentile so a failed session can’t disappear from the results.

Repeat across several shifts with enough sessions to make the tail meaningful. A single 24-person run is a rehearsal. Before expanding, run the full burst at the intended concurrency within the approved scale limits.

## The maintenance test I wouldn’t skip

Repeat the burst in a lab with one worker out for planned maintenance. Use the [spare capacity calculator](/posts/openshift-virtualization-spare-capacity/) for the initial CPU and memory budget. Then check whether the remaining hosts can actually place the desktops.

For a graphics pool, imagine three eligible hosts with room for eight instances each of the required vGPU profile. At 20 desktops, the cluster appears to have four slots free. Take one host out and only 16 slots remain. Four desktops have nowhere to run, even if the cluster has plenty of spare CPU and RAM.

That arithmetic assumes all 16 remaining slots are available to the pool. Confirm hardware, drivers, licensing, profile compatibility and the supported maintenance procedure before relying on them.

## My go-live checklist

- [ ] **Architecture** has written confirmation of limited availability access, supported versions, scale and licensing.
- [ ] **Desktop engineering** has rebuilt the pool from a controlled image and demonstrated how to return to the previous image.
- [ ] **Identity and networking** have tested internal and external sign-in, reconnect and the required authentication policies.
- [ ] **Storage** has measured VM disk latency and profile share latency separately during the full burst.
- [ ] **Operations** has repeated the test with one worker unavailable and recorded how long the pool took to recover.
- [ ] **The service desk** can trace a failed session from user and timestamp to the assigned desktop and worker.
- [ ] **The business owner** has approved login time, failed-session limits and peripheral behavior.
- [ ] **The pilot lead** has rehearsed returning users to the original pool while preserving profile changes and preventing concurrent writes.

I’d keep the original pool available through the first agreed acceptance period. If the pilot misses its target, stop new assignments to the pilot, drain active sessions, confirm profile writes have completed and restore the original entitlements. Ask a returning user to verify the last change they made.

The date I’d put on the renewal plan is the first shift the desktop team can run, support and recover on the new platform. That date may be weeks after the last server VM moves. It belongs on the project plan now.

## The solutions architect takeaway

The server migration date is not the desktop migration date. Prove one pool can take the morning arrival rate, survive a worker being out, and return users to the original pool before you expand the pilot or put a date on the renewal.

> Want help planning a Horizon pilot on OpenShift Virtualization?
> Reach out to your Red Hat account team, and confirm limited-availability access before you run one pool through the morning sign-in rush.
{: .prompt-tip }

## Related posts

- [How Much Spare Capacity Does Your VM Cluster Need?](/posts/openshift-virtualization-spare-capacity/)
- [Windows VMs on OpenShift: Build a Repeatable Standard](/posts/windows-vms-openshift-repeatable-standard/)
- [Hyper-V to OpenShift Virtualization — Planning Your First Cold Migration](/posts/hyper-v-openshift-cold-migration/)
- [vSphere to OpenShift Virtualization: Translation Guide](/posts/vsphere-to-openshift-translation-guide/)

## Further reading

- [Omnissa Horizon on Red Hat OpenShift Virtualization](https://www.redhat.com/en/blog/more-choice-virtual-desktops-omnissa-horizon-red-hat-openshift-virtualization)
- [Horizon 8 on OpenShift (Omnissa)](https://docs.omnissa.com/Desktops-and-Applications-in-Horizon-V2609/HorizonOpenShift/)
