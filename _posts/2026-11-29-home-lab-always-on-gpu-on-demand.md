---
title: "Always-On Hub, NAS, and a GPU PC That Is Allowed to Sleep"
description: >-
  How my home lab keeps a small always-on hub and a NAS on 24/7, treats a
  GPU PC as an optional accelerator, and makes that desktop
  manageable without turning it into a server.
date: 2026-11-29 08:01:00 -0600
categories: [Homelab, Automation]
tags: [homelab, automation, local-llm]
permalink: /posts/home-lab-always-on-gpu-on-demand/
mermaid: true
social_title: |-
  The GPU box
  is allowed to sleep
social_label: Homelab
social_subtitle: Always-on hub · Optional GPU · No down alerts
---


> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. Part 1 of my
> [home lab series](/posts/home-lab-overview/). Hostnames, addresses, and
> accounts are stripped.
{: .prompt-info }

The obvious way to build a home lab with a good GPU is to make the GPU box the
server. It has the most cores, the most RAM, and the card you actually want for
local models. I went the other way. The always-on part of my lab is a small hub (10 cores, 16 GB RAM) and a NAS. The GPU PC (6 cores / 12 threads, 32 GB RAM, 16 GB GPU memory) is an accelerator that
the lab uses when it is there and ignores when it is not. A laptop with 128 GB of
unified memory backs it up as overflow.

This post covers why, and the specific things I had to set up so a desktop can
join a lab without becoming a server.

## The hardware, by role

| Role | Resources | Runs |
| ---- | ------------------------ | ---- |
| Always-on hub | 10 cores, 16 GB RAM | Colima containers (Home Assistant, Open WebUI, Immich, Grafana, InfluxDB, Uptime Kuma), n8n, Loki and Alloy, Ollama as the last-resort fallback, all LaunchAgent jobs |
| Bulk storage | 4 cores, 4 GB RAM, 4 x 16 TB in RAID 5 | Photo library, dashcam share, Loki chunks, overflow for the hub |
| GPU accelerator | 6 cores / 12 threads, 32 GB RAM, 16 GB GPU memory | Preferred Ollama host, Immich machine learning, games |
| Overflow laptop | 128 GB unified memory | Second Ollama host: overflow when the GPU PC is busy, fallback when it is gaming or off |
| Edge | Small computer in the truck | Dashcam archive to the NAS |

## Path A vs Path B

**Path A: the GPU box is the server.** Everything runs on the biggest machine.
You get one host to manage, plenty of headroom, and the GPU is always available
to every service.

**Path B: a small always-on hub, plus a GPU that is optional.** The hub runs
everything that must be up. The GPU box adds speed when it is on, and every
GPU-backed path has a fallback on the hub.

I run Path B. The GPU PC is my desktop first. I play games on it, it
reboots for updates, and it is not on 24/7. If the lab depended on it, every
one of those would be an outage. With Path B they are a performance change.

The cost of Path B is that the fallback is slower. The chain is the GPU PC, then
the overflow laptop, then the hub. The 16 GB hub only runs a 4B model, because
larger ones pushed it into swap, so it is the last stop and not the first. I
accept that. A slow answer at 3 AM is better than no answer because I shut my PC
down.

## The always-on hub: what "always on" actually took

"Always on" for the hub took more than unchecking the sleep setting.

- **Power.** Restart after power loss is on, and I tested it by pulling the
  plug. The hub came back on its own. The NAS and the network gear are on
  a UPS, and the hub is joining them on it.
- **Wired only.** I turned Wi-Fi off on the hub after confirming the default
  route, LAN, NAS SSH, and internet all worked over Ethernet. One less path to
  reason about.
- **Everything is a LaunchAgent.** Services, forwards, and scheduled jobs each
  have their own `launchd` job. Background jobs run with `ProcessType`
  `Background`, `LowPriorityIO`, and a `Nice` value, so they do not compete with
  interactive use.
- **Ollama is tuned to be a fallback.** On the hub, `OLLAMA_MAX_LOADED_MODELS=1`,
  `OLLAMA_NUM_PARALLEL=1`, and `OLLAMA_KEEP_ALIVE=2m`. A login job sets them with
  `launchctl setenv` and restarts the app once if the running server does not
  have them. The hub only needs to hold one small model, and it should let go
  of the memory quickly.

### The lesson that cost me a Zoom call

The hub froze for about five seconds at a time during a video call. The cause
was not the lab services. A background indexing and analysis job had just been
pointed at a large new library and was running at normal priority, at roughly
368% CPU, while swap was already tight.

The fix was to put heavy analysis where it belongs:

- Scanner processes run at background priority, and the heavy analysis moved
  from "as soon as new files appear" to the scheduled maintenance window.
- A small watcher applies `taskpolicy -b` and `nice 20` to the analysis helper
  processes, but leaves interactive ones alone.
- The library refresh job asks the app for a normal, non-forced refresh through
  its local API on a fixed schedule, and skips the run if a meeting is in
  progress.

After the change, load average dropped from about 8 or 9 to the 4 to 6 range
during a scan, and there were no new swapouts during the check. The general rule: an always-on hub that is
also a desktop needs a priority policy, not just more RAM.

## The GPU PC: joining the lab without becoming a server

The GPU PC needed to be reachable, observable, updatable, and
restartable without me signing in. It also needed to never generate an alert
just because it was off.

### Reachable after a reboot, without a sign-in

- **OpenSSH Server, start type Automatic.** The optional OS feature
  installs as Manual. One reboot left `sshd` Manual and stopped, which quietly
  cut the hub off. I set it back to Automatic and added a scheduled task that
  re-asserts the network profile, the firewall rule, and the service state at
  boot.
- **Check connectivity after a reboot.** I verify that the hub can still reach
  the services it needs.
- **GPU services start at boot too.** The Immich machine learning runner and the
  image generation service used to start only at logon, so an update reboot left
  them down until I signed in. Since December 10 they are scheduled tasks that run
  as my user with S4U (no stored password), with a boot trigger after a short
  delay, and the old logon trigger stays as a backstop. I confirmed the GPU is
  usable from a session with no one signed in.
- **Ollama starts at boot, not at logon.** A scheduled task runs `ollama serve`
  at startup after a 45 second delay. It runs as my user with S4U, so it needs
  no stored password and no interactive login. If the Ollama API already answers,
  the script waits on that process instead of starting a second server. The
  task restarts the process up to 10 times if it crashes.
- **Fast Startup is off.** Fast Startup can skip a clean service start after a
  shutdown and power-on. A real Restart already does a full boot, so this only
  matters for the shut down and power on path.
- **Wake-on-LAN.** The NIC has Wake on Magic Packet enabled, and the hub can
  send a magic packet from a script or from a Home Assistant button. I have not
  confirmed the BIOS settings for power-on after AC loss, so I do not rely on the
  PC coming back after an outage.
- **A boot health check that never alerts.** About two minutes after startup, a
  SYSTEM task checks the services, tasks, and firewall rules and writes a log. I
  can run the same check on demand from the hub. It does not send
  notifications, because the PC being off or half-booted is a normal state.

### Observable, with no agent on the PC

I did not install an exporter or a log shipper on the GPU PC. The hub pulls
instead.

- Every 30 seconds a hub job does a 2 second TCP check on SSH. If the PC is off,
  it writes nothing and logs one line per state change.
- When the PC is up, the job runs a read-only PowerShell script over SSH that
  prints JSON: CPU, memory, page file, uptime, disks, disk I/O, network,
  GPU stats, GPU temperature, and which Ollama models are loaded.
  The hub writes that to InfluxDB under a host label for the desktop.
- The same poller ships new System and Application event log entries at
  Warning and above, plus new Ollama server log lines, to Loki. Routine
  successful request lines are dropped. Record IDs and offsets are saved on the
  hub only after a successful push, so nothing is lost if the hub is busy.
  Logs written while the PC was off are picked up at the next boot.

In Grafana the PC is just another value in the host dropdown. When there is no
data it shows OFFLINE. Nothing pages.

### Updatable, without wrecking a game

Updates run on two schedules. A daily pass applies the updates that do not need
a reboot, and the weekly job on Sunday does the rest. Both include a desktop
step that runs over SSH:

- Ollama is upgraded with `winget` unless a model is loaded, then the boot task
  is restarted.
- Every other `winget` upgrade is applied one package at a time, silently.
- The whole step is skipped when GPU use is 40% or more, because that probably
  means I am playing something. The daily pass also checks the gaming gate first.
- One networking package is skipped because its installer resets networking and
  would cut the SSH session that is running the update.
- It never reboots. A pending restart shows up in the daily report and I pick
  the time.

The weekly run is scheduled when the PC is usually off, so it often logs
one line and moves on, and the daily pass catches the PC on the days it is up. I can run the desktop step by hand from the hub, with a
dry-run flag, any time the PC is up.

## Failure modes I have actually hit

| What happened | What the lab did | Fix or rule |
| ------------- | ---------------- | ----------- |
| PC off | Routers skipped it after a short health check; metrics showed OFFLINE | Working as designed |
| PC rebooted, nobody signed in | Ollama was down until sign-in | Boot-time `ollama serve` task with S4U |
| Update reboot, nobody signed in | Immich ML and image generation stayed down until sign-in | S4U tasks with a boot trigger (December 10) |
| Reboot reset `sshd` to Manual | Hub lost SSH, so metrics and updates stopped | Boot task that re-asserts service, profile, and firewall |
| Game running | Models unloaded, callers failed over to the laptop, then the hub | Gaming guard (part 2) |
| Background analysis job on the hub | Five second UI freezes | Background priority and a maintenance window |

## SA takeaway

Decide which nodes are infrastructure and which are capacity, and treat them
differently. Infrastructure gets restart-on-power-loss, a UPS, and alerts.
Capacity gets health checks, automatic failover, and silence when it is gone.
That is the same split I push for with dedicated infra nodes versus worker pools
on a cluster. At home, the "worker pool" is a gaming PC, and it still deserves
the same rule: never let the optional node become the one you cannot lose.

Next: [part 2, local LLM routing and the gaming guard](/posts/local-llm-gpu-failover-gaming-guard/).

## Related posts

- [Home lab series overview](/posts/home-lab-overview/)
- [One Bot per Domain: Running My Personal Life on Grok Bot](/posts/grok-bot-personal-life/)
