---
title: "My Home Lab: One Always-On Hub and a GPU That Is Allowed to Sleep"
description: >-
  Series overview: how my home lab splits work between an always-on hub,
  a NAS, and a GPU PC that is not on 24/7, plus the design rules that
  keep it boring.
date: 2026-11-29 08:00:00 -0600
categories: [Homelab, Automation]
tags: [homelab, automation, local-llm, home-assistant, observability]
permalink: /posts/home-lab-overview/
mermaid: true
social_title: |-
  My home lab,
  one hub at a time
social_label: Homelab
social_subtitle: Always-on hub · GPU on demand · NAS for bulk
---


> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. This is a personal home lab, not
> a reference architecture. I have stripped hostnames, addresses, accounts, and
> anything that maps my house.
{: .prompt-info }

I spend my workdays telling customers the same few things. Know which component
has to be up and which ones are allowed to fail. Make failover automatic and
boring. Alert on things a human can act on, and nothing else. Keep secrets out
of Git.

My home lab used to ignore all of that. It started as "run Home Assistant on the
always-on hub" and grew into local LLMs, a photo library with AI search, a dashcam
archive, nightly backups, and a metrics and logging stack. At some point I
noticed I had a platform with no platform rules, so I wrote some down and
rebuilt around them.

This series is the result. It is practitioner notes, not a product review, and
every number in it is from my own lab notes.

## The roles

There are five kinds of machine. Each one has a job, and only one of them is
required to be up.

| Role | Machine | Always on? | What it does |
| ---- | ------- | ---------- | ------------ |
| Hub | 10 cores, 16 GB RAM | Yes | Runs the containers (Home Assistant, Open WebUI, Immich, monitoring), n8n, a last-resort Ollama with a small model, every scheduled job, and the backups |
| Bulk storage | 4 cores, 4 GB RAM, 4 x 16 TB in RAID 5 | Yes | Photo library, dashcam share, log chunks, overflow for the hub |
| GPU accelerator | 6 cores / 12 threads, 32 GB RAM, 16 GB GPU memory | No | Preferred host for local LLMs and Immich machine learning when it is on and not running a game |
| Second host | 128 GB memory | No | Extra local LLM host: takes overflow when the GPU PC is busy, and its place when the PC is gaming or off |
| Edge appliance | Small computer in the truck | No | Archives dashcam footage to the NAS when it is home |

```mermaid
flowchart LR
  subgraph AlwaysOn[Always on]
    HUB[Always-on hub<br/>containers, jobs, last-resort LLM]
    NAS[(NAS<br/>bulk storage)]
  end
  subgraph Optional[Allowed to be off]
    GPU[GPU PC<br/>preferred LLM and ML]
    SEC[Second host<br/>overflow LLM host]
    EDGE[Dashcam computer]
  end
  HUB -- SMB and SSH --> NAS
  HUB -. prefer when up .-> GPU
  GPU -. busy, gaming, or off .-> SEC
  SEC -. only if both are out .-> HUB
  EDGE -. sync when home .-> NAS
```

Dashed lines are paths that are allowed to disappear. Nothing on the solid
lines depends on them.

## Design rules

These are the rules the rest of the series keeps coming back to.

1. **One machine has to be up. Everything else is optional.** Every GPU-backed
   path ends on the always-on hub, after the second host. The GPU PC makes things faster. It never makes
   them possible.
2. **A machine that is allowed to be off does not page me.** The GPU PC has
   no uptime monitor, no Home Assistant automation, and no Grafana alert. When
   it is off, dashboards say OFFLINE and that is the whole story.
3. **Games win.** When I start a game, the lab gets out of the way: models
   unload, the GPU services stop, and callers fail over to the next host in the
   chain without waiting on timeouts.
4. **Databases stay on local disk. Bulk data goes to the NAS.** Photo originals
   and dashcam clips live on the NAS. Postgres, caches, and SQLite files do not.
5. **Watchers read. Cleaners delete. They are different jobs.** The storage
   monitor never deletes anything. Each cleanup job has an allowlist, a
   dry-run mode, and a lock.
6. **One alert path, and only for actionable things.** Everything that needs me
   ends up as a Home Assistant push notification. Most jobs push only on
   failure.
7. **Secrets never land in the config repo.** The lab config lives in a private
   repo. A sync script copies an allowlist of files, replaces secret values with
   placeholders, and runs a secret scanner before it will commit.

## The series

1. [Always-On Hub, NAS, and a GPU PC That Is Allowed to Sleep](/posts/home-lab-always-on-gpu-on-demand/):
   the hardware roles, and how a desktop joins a lab without becoming a server.
2. [Local LLM Routing: Prefer the GPU, Fail Over to the Hub, Get Out of the Way for Games](/posts/local-llm-gpu-failover-gaming-guard/):
   two routers, a second host, a gaming guard, and a gate that answers 503 on purpose.
3. [Immich with GPU Machine Learning, Local Failover, and a Storage Watch](/posts/immich-gpu-ml-failover-storage-watch/):
   photo AI on the GPU when it is free, the hub when it is not, and a
   days-to-full forecast.
4. [Estimating Powershare Backup Hours in Home Assistant](/posts/home-assistant-powershare-backup-hours/):
   the method, the published pack size, and a reserve floor.
5. [Dashcam Archive Retention: 90-Day Rotation Plus a Quota Prune](/posts/dashcam-archive-retention-quota-prune/):
   what happened when the share filled up, and the two jobs that keep it from
   happening again.
6. [Home Lab Backups, Disk Cleanup, and Observability Without Exposing Endpoints](/posts/home-lab-backups-cleanup-observability/):
   three backup layers, a monthly restore test, a conservative cleaner, and a
   Grafana and Loki stack that stays on the LAN.

<!-- PART 7 PENDING: keep this item commented out until Part 7 is published.
     The link would 404 before then. Title is TBD; the slug is the draft's permalink.
7. [Part 7 title TBD: truck computer brownouts, a CPU cap, and syncing over Starlink](/posts/truck-computer-brownouts-cpu-cap-starlink-sync/):
   keeping the dashcam computer alive on car power, and getting Saved and Sentry
   clips to the NAS when the truck is away from home.
-->

A later post might cover how the lab supports a small hosted app with health
checks. I'll decide that one separately.

## What this series leaves out on purpose

Remote access, DNS, certificates, the cameras around the house, and anything
that would let you map my network. Those are real parts of the lab. They are
also exactly the parts that should not be on a public blog.

<!-- PART 7 PENDING: uncomment this paragraph when Part 7 publishes. It softens
     the sentence above, because Part 7 does describe how the truck computer
     reaches the NAS from away from home, at a conceptual level only.
The one exception is part 7, which describes at a high level how the truck
computer reaches the NAS when it is away from home. It has no addresses, no
endpoints, and no configuration, for the same reason as everything above.
-->

## SA takeaway

The lab got reliable when I stopped asking "which machine is most powerful?"
and started asking "which machine has to be up?" That is the same question I
ask on a customer cluster before we talk about node pools. Pick the one thing
that must survive, make every fallback land there, and stop alerting on things
that are allowed to be off.

## Related posts

- [Your Lab Cluster Is Private. Its Certificate Doesn't Have to Be Self-Signed](/posts/lab-openshift-trusted-wildcard-certificate/)
- [Single-Node OpenShift Is Installed. Now Give It Storage and a Registry](/posts/single-node-openshift-nas-storage-registry/)
- [Move Scheduled Jobs to the Home Lab Without Running Them Twice](/posts/move-scheduled-jobs-to-home-lab-n8n/)
- [One Bot per Domain: Running My Personal Life on Grok Bot](/posts/grok-bot-personal-life/)
- [Tesla Sentry clips to the NAS with a small truck computer](/posts/tesla-sentry-synology-archive/)
- [Archiving Blink Camera Clips to a NAS](/posts/blink-camera-synology-archive/)
