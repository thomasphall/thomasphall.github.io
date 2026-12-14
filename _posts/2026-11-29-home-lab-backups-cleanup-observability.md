---
title: "Home Lab Backups, Disk Cleanup, and Observability Without Exposing Endpoints"
description: >-
  Three backup layers with verification, a conservative disk cleaner with an
  allowlist and a dry run, and a Grafana, InfluxDB, Loki, and Alloy stack that
  stays on the LAN and scrubs secrets before storage.
date: 2026-11-29 08:06:00 -0600
categories: [Homelab, Automation]
tags: [homelab, backup, observability, grafana, loki, automation]
permalink: /posts/home-lab-backups-cleanup-observability/
mermaid: true
social_title: |-
  Backups, cleanup,
  and logs that stay home
social_label: Homelab
social_subtitle: Verified backups · Allowlisted cleanup · Grafana and Loki
---


> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. Part 6 of my
> [home lab series](/posts/home-lab-overview/). No endpoints, ports, or
> dashboard screenshots on purpose.
{: .prompt-info }

The first five posts are about things the lab does. This one is about the
three things that keep it from becoming a pile of unknown state: backups that
are verified, a cleaner that cannot delete the wrong thing, and enough
observability to know what happened without publishing any of it to the
internet.

## Backups: three layers, three purposes

| Layer | When | What | Where | Keep |
| ----- | ---- | ---- | ----- | ---- |
| Encrypted config snapshot | Nightly | Lab configs, scripts, LaunchAgents, and app data in one archive | Local and off-site storage | Separate retention policies |
| Restorable database dumps | Nightly, after the snapshot | Per-app dumps you can restore independently | Backup storage | 14 days |
| Time Machine | Daily | The whole always-on hub | Dedicated backup storage with a quota | Time Machine's own policy |

Each layer answers a different question. "Can I rebuild the lab on a new hub?"
is the snapshot. "Can I get yesterday's Immich database back in five minutes?"
is the dumps. "Can I get the whole machine back?" is Time Machine.

### Layer 1: the encrypted snapshot

The nightly archive is encrypted before it leaves the hub:

```bash
# encrypt (pattern)
tar czf - <lab files> | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 \
  -pass file:<key file> -out lab-backup-YYYYMMDD-HHMMSS.tar.gz.enc

# restore (pattern)
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass file:<key file> \
  -in lab-backup-YYYYMMDD-HHMMSS.tar.gz.enc | tar xz -C <restore dir>
```

Uptime Kuma's SQLite database is backed up with `sqlite3` inside its container
rather than by copying the live file. A watchdog checks the
local success stamp and alerts if the newest backup is more than two days old.

### Layer 2: dumps you can actually restore

Encrypted archives are great for disasters and annoying for "I broke one
database." So a second nightly job creates a separate restore point for each app:

- Postgres apps (Immich) with `pg_dumpall --clean` or `pg_dump`, gzipped.
- Home Assistant's recorder database with SQLite's backup API, run inside the
  container.
- n8n and the other SQLite app databases.
- Non-secret config files. Any environment value that looks like a secret is
  replaced with `REDACTED`. `.env` files, `secrets.yaml`, keys, and tokens are
  never copied.

The part I care about most is the verification:

1. Stream the files into a temporary backup folder.
2. Verify a `MANIFEST.sha256` at the destination, plus `gzip -t` on every archive.
3. Only then finalize the day's folder.
4. Prune folders older than 14 days **only after a verified run**. A failed
   night never deletes a good old backup.

Folders are mode 700 and files 600. The job updates a "last backup" sensor in
Home Assistant with status, size, and item count, and pushes to my phone only
on failure. A restore looks like:

```bash
gunzip -c immich_postgres.sql.gz | docker exec -i <immich-postgres-container> psql -U postgres -d postgres
```

### Proving the restore: a monthly test

A dump you have never restored is still a hope. So on the second of every month,
early in the morning, a job restores the newest backup set into a scratch folder
and into throwaway Postgres containers with no network and a 1 GB memory cap. It
checks integrity and row counts for each app database, then deletes the scratch
copy and the containers. It never touches live services. The result goes to a
Home Assistant sensor and one push. The first run, on December 10, passed.

### Layer 3: Time Machine

Time Machine keeps an encrypted backup with its own storage quota. I set the interval to daily
(`AutoBackupInterval 86400`) after it had been running hourly. The OS picks the
start time. Big, rebuildable folders are excluded with `tmutil addexclusion`:
Ollama models, the Colima VM disks, the npm cache, and `~/Library/Caches`.

### The config repo

The lab config also lives in a private Git repo, and that repo is the reason I
am comfortable having it at all. A sync script:

1. Copies an **allowlist** of files (compose files, scripts, LaunchAgents,
   Home Assistant YAML, dashboards).
2. Replaces secret values with placeholders that say where the real value
   lives.
3. Exports n8n workflows with credential IDs kept and credential bodies
   removed.
4. Runs `gitleaks` plus a pattern scan. If anything looks like a live secret,
   it exits without committing or pushing.

It is not scheduled. I run it after a lab change, the same way I would not let
a cron job commit to a GitOps repo unattended.

## Disk cleanup: conservative on purpose

The always-on hub has a small internal SSD and a lot of things that grow on it. The
cleanup job runs daily in the early morning at low priority (`Nice 10`,
`LowPriorityIO`, `ProcessType Background`).

**Light tasks, every run:**

- `brew cleanup -s` (`brew autoremove` is reported, never run).
- Files in `~/Library/Caches` older than 30 days, for apps that are not
  running. Browser, meeting, editor, Ollama, and OS system caches are
  always skipped.
- Log rotation in `~/Library/Logs`: logs over 50 MB keep their last 10 MB, and
  rotated logs older than 30 days are deleted.
- Xcode DerivedData and simulator caches, if present.
- **Trash items older than 30 days.** This needs Full Disk Access for the job.
  Without it, the job logs a warning and skips Trash.

**Heavy tasks, Sundays or in an emergency (under 20 GiB free):**

- `uv cache prune`, `npm cache clean --force`, `pip cache purge`.
- `docker image prune --filter dangling=true` (never `-a`, never volumes).
- `docker builder prune` for build cache older than 7 days.
- `fstrim` inside the Colima VM.

**Report only, never deleted:** Ollama models, app data, local Time Machine
snapshots, large files in Downloads, and unused tagged Docker images older than
14 days.

**Never touched:** Docker volumes (`docker system prune --volumes` is never
run), Immich, Home Assistant config, Colima mounts, Documents, Desktop,
Downloads, and Git repos. It never kills apps, never restarts Colima, and never
reboots.

It holds a lock, has `--dry-run` and `--apply`, and pushes a notification only
if it freed at least 1 GiB or free space is still under 25 GiB.

### Two small jobs that fill gaps

- **A daily log rotation.** The cleanup job only rotated logs over 50 MB. Since December 8 a separate daily job rotates any
  live log over 10 MB in the hub's log folders. It keeps the newest 2 MB in place
  (copy, then truncate, so the writers keep appending and nothing restarts),
  gzips the older head, keeps 4 rotated files, and deletes them after 30 days.
  The first run rotated three logs between 16 and 23 MB, and the content stayed
  continuous across the compressed and live files. One side effect: Alloy
  may re-read the kept tail once after a truncation, so a small duplicate
  slice can show up in Loki.
- **Rollback image pruning.** Before an upgrade the weekly update job tags the
  old container image so it can roll back. Those tags pile up. Since December 10
  a small script keeps only the newest rollback tag per image and removes the
  rest with a plain `docker rmi`, never forced and never a prune. The first run
  removed 36 old tags and freed about 2.2 GB inside the VM.

### What I learned about "freeing space" in a VM

- **Pruning images inside Colima does not free host disk.** A manual
  `docker image prune -a` reclaimed about 11 GB inside the VM, but the VM's
  sparse disk file on the hub stayed the same size. `fstrim` inside the VM is
  what lets the host file shrink.
- **Local Time Machine snapshots hold old blocks.** Freed space does not show up
  on the host until snapshots that reference those blocks are gone. The daily
  job reports them. I thinned them once by hand with `tmutil
  thinlocalsnapshots`, which recovered about 14 GiB.

## Observability without exposing endpoints

```mermaid
flowchart LR
  HA[Home Assistant] --> INF[(InfluxDB)]
  HM[Host metric collectors] --> INF
  DOCK[Container logs] --> ALY[Alloy on the hub]
  MAC[Hub job logs] --> ALY
  LAN[LAN syslog and remote shippers] --> ALY
  ALY -- scrubbed --> LOKI[(Loki<br/>localhost only)]
  INF --> GRAF[Grafana]
  LOKI --> GRAF
  KUMA[Uptime Kuma] -- webhook --> HA
  HA --> PUSH[Phone push]
```

### Metrics

Home Assistant writes state changes to InfluxDB, and small collectors write host
metrics (CPU, GPU, memory, disk, network, loaded models) to a separate bucket.
Hosts that are allowed to be off, like the GPU PC, are polled by the hub
and simply have no data when they are off.

Grafana dashboards are code. Python build scripts generate the dashboard JSON,
an organize script files each one into a folder, and Grafana provisions them
from disk with `foldersFromFilesStructure: true`, re-reading every 60 seconds.
One gotcha: my organize script used to replace the dashboards directory, and
Grafana's bind mount kept pointing at the old, now-empty directory until the
container restarted. It now swaps the contents in place.

### Logs

- **Alloy is the only way in.** Alloy on the hub collects container logs,
  hub job logs, Ollama logs, syslog from LAN devices, and pushes from small
  shippers on other hosts. Remote shippers save their position only after a
  successful push, so a busy hub does not lose lines.
- **Loki listens on localhost only.** Nothing off the hub talks to Loki
  directly.
- **Chunks on the NAS, WAL local.** Loki's chunks live on the NAS. The WAL,
  active index, and caches stay on the hub's SSD. Retention is 30 days.
- **Scrub before storage.** Every stream passes through a scrub stage that
  redacts authorization headers, values after keys like `token`, `password`,
  `api_key`, or `secret`, and anything shaped like a JWT. A leaked token in a log
  line never reaches disk.
- **Drop the noise.** Two kinds of benign lines were a large share of all volume:
  a host malloc warning from metric subprocesses (about 2,600 lines an hour) and
  successful Ollama health polls (about 240 lines an hour per host). Alloy drops
  both. Failures are still kept.

### Alerts

Uptime Kuma checks the lab services every 60 seconds with 2 retries, and posts
a webhook to Home Assistant when a monitor goes down or comes back. Home
Assistant cannot watch itself, which is why Kuma is the primary service check.
Alerts from Kuma, the backup watchdog, the storage watch, and the cleanup jobs
all end up as Home Assistant push notifications on my phone. Nothing else
pages me.

### Self-healing, with an allowlist

A small on-box job, lab-keeper, ticks every minute and does a full health pass
every 15 minutes. It checks the services, every container, the scheduled jobs,
disks, RAID and drive health on the NAS, certificate expiry, and whether the
backups are fresh. Machines that are allowed to be off never alert.

It can fix a short list of things by itself: restart a listed scheduled job,
restart one listed container (never Home Assistant, never the VM, never a prune),
or start the emergency disk cleanup. An HTTP failure has to repeat on two passes
before it acts, and it gets 3 tries per problem before it stops and tells me. No
cloud model is involved. When an alert fires, a local model writes a short
explanation and a suggested fix, but a suggestion only becomes a one-tap button
if it is already on the allowlist, and I tap it. Nothing outside the allowlist
ever runs on its own.

### "Without exposing endpoints"

None of this is published to the internet. Grafana, InfluxDB, Loki, Alloy, and
Uptime Kuma are reachable only on the home network, and Loki only from the hub
itself. That is also why this post has no screenshots: a dashboard of a home lab
is a map of the home network.

## The cross-cutting lesson: SQLite on a virtiofs bind mount

Two different apps taught me the same thing. Home Assistant's recorder
database was corrupted twice. Uptime Kuma's database failed `PRAGMA
integrity_check`. Both lived on a bind mount from the host into the Colima VM.

Both were recovered with `sqlite3 .recover` and moved to Docker named volumes on
the VM's own disk. Grafana and InfluxDB data are still on bind mounts and pass
integrity checks, and they are next on the list to move during a maintenance
window. If you run containers in a VM on the hub, keep databases on volumes inside the
VM.

## Path A vs Path B

**Path A: one big backup.** Time Machine or a single nightly archive, and call it
done. Simple, and fine until you need one database back quickly or need to
prove the backup is good.

**Path B: layered backups with verification.** More jobs, but each one has a
purpose, the restorable dumps are verified before old ones are pruned, and the
config repo can rebuild the lab without ever containing a secret.

For a lab that runs things I care about (photos, home automation history), Path B
is worth it. For a lab that is mostly experiments, Path A plus a config repo is
enough.

## SA takeaway

Backups you have not verified are hopes, cleanup without an allowlist is a
future incident, and observability you publish is an attack surface. Verify
before you prune, list exactly what a cleaner may touch, scrub secrets before
logs hit disk, and keep the dashboards on the inside. Those are the same rules I
would bring to an OpenShift platform review, just at a much smaller scale.

## Related posts

- [Home lab series overview](/posts/home-lab-overview/)
- [Part 3: Immich with GPU ML and a storage watch](/posts/immich-gpu-ml-failover-storage-watch/)
- [Part 5: Dashcam archive retention](/posts/dashcam-archive-retention-quota-prune/)
- [OADP for VMs: Backup Is Not DR](/posts/oadp-vms-backup-is-not-dr/)
