---
title: "Immich with GPU Machine Learning, Local Failover, and a Storage Watch"
description: >-
  How I run Immich on an always-on hub with the library on a NAS, send
  face recognition and smart search to a GPU PC first, fall back to
  the local container, and forecast days-to-full with a read-only storage watch.
date: 2026-11-29 08:03:00 -0600
categories: [Homelab, Automation]
tags: [homelab, immich, storage, local-llm, observability]
permalink: /posts/immich-gpu-ml-failover-storage-watch/
mermaid: true
social_title: |-
  Photo AI on the GPU,
  failover on the hub
social_label: Homelab
social_subtitle: Immich · GPU ML offload · Days-to-full
---


> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. Part 3 of my
> [home lab series](/posts/home-lab-overview/). No photos, people, or library
> stats in this one.
{: .prompt-info }

Immich is the photo library I wanted Google Photos to be: my own disk, my own
search, and face recognition that never leaves the house. It is also the most
resource-hungry thing in my lab. Upload bursts from a phone, thumbnail
generation, CLIP smart search, and face recognition all want CPU, memory, or a
GPU at the same time.

This post covers where each part of Immich runs, how machine learning prefers
the GPU and falls back on its own, and the storage watch that tells me how long
I have before something fills up.

## Where each piece lives

| Piece | Where | Why |
| ----- | ----- | --- |
| Immich server, Postgres, Valkey, ML model cache | Always-on hub, in the Colima VM, on Docker named volumes on local SSD | Databases stay on local disk, always |
| Library (uploads and originals) | NAS, mounted inside the Colima VM over SMB | Bulk data goes to bulk storage |
| Machine learning, preferred | GPU PC, 16 GB GPU memory | About 10x faster on faces in my tests |
| Machine learning, fallback | Always-on hub, the stock `immich-machine-learning` container | Always there |

```mermaid
flowchart LR
  PHONE[Phone uploads] --> SRV[Immich server<br/>always-on hub]
  SRV --> DB[(Postgres and Valkey<br/>local VM disk)]
  SRV --> LIB[(Library<br/>NAS over SMB)]
  SRV -- 1st --> WML[GPU PC ML]
  SRV -- 2nd --> MML[Hub ML container]
```

### Two storage rules I learned the hard way

**Never put the database on the NAS.** Postgres and the ML cache live on Docker
named volumes on the VM's local disk. Only the library goes over the network.

**Mount the NAS inside the VM, not through the host.** My first setup bind-mounted
the share from the host into the Colima VM. Immich saw wrapped, wrong free-space
numbers, because that path reports disk stats through a 32-bit `statvfs`. I now
mount the share directly inside the VM over SMB 3.1.1 with a systemd mount unit,
and Immich sees the real 64-bit numbers. The host mount stays for other uses.

### Memory limits, and the day they bit

The stock Immich compose file stays untouched so upgrades are a file swap. A
separate override sets restart policies and memory limits so Immich cannot
crowd out Home Assistant, Grafana, and Open WebUI in the same VM:

```yaml
# docker-compose.override.yml (pattern)
services:
  immich-server:
    restart: unless-stopped
    mem_limit: 3g
  immich-machine-learning:
    restart: unless-stopped
    mem_limit: 1g
  redis:
    restart: unless-stopped
    mem_limit: 128m
  database:
    restart: unless-stopped
    mem_limit: 1g
```

The server limit used to be 2g. During phone upload bursts, `immich-server` hit
its memory cgroup limit and was killed (exit 137) over and over. The phone app
showed hundreds of "could not connect to the server" upload failures while
every other container stayed healthy. The fix was two changes, with no VM or
Home Assistant restart:

1. Raise `immich-server` to 3g and recreate only that container.
2. Add a 4 GiB swap file on the Colima data disk, with a systemd swap unit and
   an `fstab` entry, created by a script that runs while the VM is up. The
   Colima start script calls it too, so it survives VM restarts.

If your containers share a VM with no swap, a memory limit that is too tight
looks exactly like a network problem from the client side.

**Update, December 8: the VM went from 8 GiB to 6 GiB.** Host swap was already
about 4.1 of 5.1 GB used when I shrank the VM with one stop and start. The VM's footprint on the host fell from about 8.2 GB to
about 6.2 GB. Host swap use barely moved, from about 4.1 GB to about 4.0 GB ten
minutes later. Inside the VM, about 1.9 GB was still available. All 27
containers came back, with no out-of-memory kills and no container restarts, so
I did not raise it to 7 GiB. The per-container limits above did not change. If
you resize a Colima VM, check the start script too: mine passes the memory flag
on every start, and it would have quietly put 8 back.

## ML on the GPU, with automatic fallback

### The GPU PC side

Immich's machine-learning service is Python, and the published images are
Linux. I run the same release's `machine-learning` code natively on the GPU PC
instead:

- A sparse checkout of the matching Immich release, `machine-learning/` only.
- A `uv` environment with the `cuda` extra on Python 3.12, plus the GPU
  runtime, cuBLAS, and cuDNN wheels. `onnxruntime-gpu` runs on the
  `CUDAExecutionProvider`. (An alternate GPU execution provider was Linux-only in that
  release.)
- A small shim, loaded through a `.pth` file so it applies to child processes
  too, that adds the GPU runtime DLL directories and stubs out POSIX-only modules the
  service imports (`gunicorn`, `fcntl`, and its allocator hook).
- The app runs under `uvicorn` bound to localhost, because `gunicorn` is
  POSIX-only.
- The same model revision setting as the hub's container, so the two sides
  run the same models.
- `MACHINE_LEARNING_MODEL_TTL=300`: the process exits after 5 idle minutes to
  free VRAM, and a runner loop restarts it on the next need.

The runner is a scheduled task that idles while a pause flag file exists. That
flag is what the gaming guard from
[part 2](/posts/local-llm-gpu-failover-gaming-guard/) creates when a game
starts, and the runner stops its own child process when the flag appears.

It used to start only at logon, so GPU offload only happened while I was signed
in. Since December 10 the task runs as my user with S4U (no stored password),
with a boot trigger after a short delay plus the old logon trigger. After an
update reboot, machine learning is back on the GPU with nobody signed in, and I
confirmed CUDA works from that session.

### The hub side

The hub reaches the GPU PC ML service through an SSH local forward kept alive
by a LaunchAgent (`ExitOnForwardFailure`, `ServerAliveInterval 10`). That means
no new desktop firewall rule: the service only listens on the PC's localhost.

Immich's ML settings take an ordered list of URLs:

1. The GPU PC service, through the forward.
2. The local `immich-machine-learning` container.

Immich pings each URL and tries healthy ones first. A stopped GPU PC service is
marked unhealthy within seconds, and the local container takes over.

### Numbers

Warm latency measured from the Immich server container:

| Task | GPU PC | Hub container |
| ---- | ------------------- | ------------------ |
| Face detect and recognize (6 faces) | about 0.06 s | about 0.6 s |
| CLIP visual embedding | about 0.02 s | about 0.11 s |

With forced gaming mode, Immich ML on the PC stopped in about a second, Immich
marked the GPU PC URL unhealthy, and the hub answered. After the guard's
45 second cooldown, the GPU PC service came back and was marked healthy again.

### The fallback that was quietly broken

When I tested failover, faces stopped working on the fallback. The hub's model
cache had a half-downloaded face recognition model (missing its weights file).
Clearing that cache folder fixed it. Test your fallback with the primary
actually down. A fallback that has never served traffic is a guess.

## Path A vs Path B

**Path A: run all of Immich on the NAS.** One box for the app and the data. The
catch for me is that my NAS has 4 cores and 4 GB of RAM, and machine
learning would still want a GPU somewhere else.

**Path B: app and databases on the hub, library on the NAS, ML on whichever
machine is free.** More moving parts, but each one sits where its resource is:
SSD for the database, spinning disks for originals, a GPU for inference when
it is available.

I run Path B. The thing that makes it work is not the GPU. It is that Immich
already supports an ordered list of ML URLs with health checks, so failover is
a setting, not a project.

## The storage watch

A photo library and a dashcam archive both grow without asking. I wanted to
know how many days I have, not just how full things are today. So I wrote a
read-only monitor that runs on the hub every 30 minutes, at low priority, and
uses no LLM calls.

### What it collects

| Tier | How often | What |
| ---- | --------- | ---- |
| Volumes | Every run | Free space on the hub, the Colima VM disks, the NAS volume, and the GPU PC drives (skipped quietly if the PC is off; it never wakes it) |
| Directories | About every 6 hours | `du` of a curated list of known-growth folders on the hub and NAS, the Immich library's first-level folders, and `docker system df` |
| Immich | Every run | Asset counts and original-file bytes from Immich's Postgres, read-only, plus database size |
| Deep scan | Daily, early morning | A top-N `du` scan; skipped on the GPU PC if the PC is off or busy |

On the NAS, `du` runs under `nice -n 19` in one SSH session and skips the
recycle bin and system folders. On the hub, `du` runs under `nice` and
`taskpolicy -b`. History goes to SQLite on the hub, and metrics go to InfluxDB
for a Grafana storage dashboard.

### The forecast

For each volume and directory, it computes growth in GB per day over 24 hours
and 7 days (newest sample against the one nearest the window start). Then:

```text
days_until_full = free_space / growth_rate_7d
```

It uses the 24 hour rate until it has two days of history. The dashcam share
also gets a projection against its quota, which ties into
[part 5](/posts/dashcam-archive-retention-quota-prune/).

### When it alerts

All alerts are Home Assistant push notifications, deduplicated per issue, one
combined push per run:

- A volume is above 85% used. Repeats at most every 72 hours, or after 24
  hours if usage grew by a point or more.
- A volume is projected to be full within 14 days. Growth under 0.2 GB per day
  is ignored.
- A directory is growing fast: at or above a per-host daily limit and fast
  enough to fill its volume within 90 days, or at least 4x its prior 7 day rate
  and at least 1 GB per day.
- The dashcam share would reach 90% of its quota within 14 days.
- A weekly summary on Sunday morning: every volume, the quota, and the top five
  growers.

A host that is offline or stale never alerts. That keeps the "allowed to be
off" rule from part 1.

The watcher deletes nothing. The one hook it has: if the hub drops under
20 GiB free, it can start the separate disk cleanup job in emergency mode. That
job has its own allowlist and lock and runs at most once every 6 hours. Part 6
covers it.

## SA takeaway

Capacity planning is a rate problem, not a percentage problem. "84% full" tells
you nothing without "growing how fast." Track growth over two windows, alert on
days-to-full, and keep the thing that measures separate from the thing that
deletes. It is the same reason I would never let a capacity dashboard on a
cluster also own the eviction policy.

Next: [part 4, estimating Powershare backup hours in Home Assistant](/posts/home-assistant-powershare-backup-hours/).

## Related posts

- [Home lab series overview](/posts/home-lab-overview/)
- [Part 2: Local LLM routing and the gaming guard](/posts/local-llm-gpu-failover-gaming-guard/)
- [Part 6: Backups, disk cleanup, and observability](/posts/home-lab-backups-cleanup-observability/)
