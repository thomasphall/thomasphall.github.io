---
title: "Dashcam Archive Retention: 90-Day Rotation Plus a Quota Prune"
description: >-
  What happened when my dashcam archive share hit its quota and silently stopped
  syncing, and the two retention jobs (a 90-day RecentClips rotation and an
  hourly quota prune) that keep it from happening again.
date: 2026-11-29 08:05:00 -0600
categories: [Homelab, Automation]
tags: [homelab, tesla, storage, automation]
permalink: /posts/dashcam-archive-retention-quota-prune/
social_title: |-
  The dashcam share
  filled up quietly
social_label: Homelab
social_subtitle: SentryUSB · NAS quota · Retention jobs
---


> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. Part 5 of my
> [home lab series](/posts/home-lab-overview/). This is about footage from my
> own vehicle on my own NAS. Paths and names are generic.
{: .prompt-info }

In [Tesla Sentry clips to the NAS with a small truck computer](/posts/tesla-sentry-synology-archive/)
I covered getting dashcam and Sentry clips off the truck: a small computer in the truck running
SentryUSB pretends to be the USB drive, and when the truck is home it syncs the
footage over Wi-Fi to a dedicated share on the NAS.

That post ended at "the clips land on the NAS." This one is about what happens
next, because an archive with no retention policy is just a slow-motion outage.

## The outage

The archive stopped working and nothing broke loudly.

The dashcam share had a quota of about 1 TB. When the share reached it, new
writes from the truck computer failed with "No space left on device." The NAS volume itself
had tens of terabytes free, so every volume-level check was green. The truck computer kept
trying, left 0-byte temp files behind, and the newest complete clip on the NAS
stayed weeks old.

What caught it was a daily footage staleness check in Home Assistant. It
compares the newest complete clip from each camera source against an age
limit. The dashcam source was far past its 7 day limit, so it alerted.

Two lessons before any code:

1. **Watch the share quota, not just the volume.** A quota is a second, smaller
   disk you can fill.
2. **Alert on freshness, not just on errors.** The truck computer's failure was only visible
   on that device. "Newest clip is too old" caught it from the NAS side.

I raised the share quota to 5 TB. That bought time, not a policy. Then I wrote
two jobs.

## The folder layout

SentryUSB writes the usual TeslaCam layout on the share:

| Folder | Contents | Naming |
| ------ | -------- | ------ |
| `RecentClips/` | Rolling dashcam footage | Day folders, `YYYY-MM-DD` |
| `SavedClips/` | Clips I chose to save | Event folders, `YYYY-MM-DD_HH-MM-SS` |
| `SentryClips/` | Sentry Mode events | Event folders, `YYYY-MM-DD_HH-MM-SS` |
| `backups/` | SentryUSB config backups | Never touched |

The dates in the folder names are what both jobs use for age.

## Job 1: 90-day RecentClips rotation (nightly)

RecentClips is the bulk of the footage and the least valuable. The nightly job:

- Deletes only `RecentClips/YYYY-MM-DD` folders whose **name** is more than 90
  days old in America/Chicago time. Age comes from the folder name, not file
  mtimes.
- Never touches `SavedClips`, `SentryClips`, `backups`, or anything outside
  `RecentClips`.
- Holds a lock file so nothing else prunes at the same time.
- Has `--dry-run` and `--apply` modes. The LaunchAgent passes `--apply`. I ran
  the dry run first and read the list before the first real run.

## Job 2: quota prune (hourly)

The rotation keeps the share in check on a normal month. The quota prune is
the safety net for an abnormal one, like a long road trip or a burst of Sentry
events. It runs at 15 minutes past every hour:

- If share usage is below 90% of the quota, it logs and exits.
- At or above 90%, it deletes the **oldest dated folders across RecentClips,
  SavedClips, and SentryClips** until usage is at or below 85%.
- It always keeps folders newer than 7 days, so an in-progress sync and recent
  events are never touched. If that is not enough to get under 85%, it logs a
  warning and leaves the new footage alone.
- It only deletes folders that look like clip folders (dated names, with the
  video and event files SentryUSB writes). `backups` and other files are off
  limits.
- It skips its run if the rotation job holds its lock.
- It sends a Home Assistant push **only when it actually deletes something**,
  listing the range it removed and the new usage.

That means SavedClips and SentryClips are not sacred under the quota prune.
That is deliberate. If the share is about to fill, losing the oldest saved
event is better than losing every new clip, which is what the outage did.

```text
# quota prune, in pseudocode
usage = du(share)
if usage < 0.90 * quota: exit
eligible = [f for f in clip_folders if f.date_from_name < now - 7d and f.looks_like_clips]
for f in sorted(eligible, by=date_from_name):
    if usage <= 0.85 * quota: break
    delete(f); usage -= f.size
push_if_deleted()
```

### Quota units are not what the UI says

The NAS UI says "5 TB." The old "1 TB" quota blocked writes at 1000 GiB. So
the prune treats 5 TB as 5000 GiB (5 x 1000 x 1024^3 bytes). Check how your NAS
counts before you set thresholds as a fraction of a quota.

## Running it from the hub, over SSH

Neither job runs on the NAS. Both run on the always-on hub as LaunchAgents
and act over SSH as a non-admin NAS user:

- The NAS's own task scheduler and root-only quota tools were not available to
  that user, and I did not want to hand it admin.
- A local `rm` on the NAS **bypasses the SMB recycle bin**, so deleted footage
  frees quota immediately. Deleting over an SMB mount would have moved it to the
  recycle bin and freed nothing.
- Both jobs still check the share's recycle bin and remove only leftovers of
  folders they just pruned, if any landed there.
- Logs go to the hub's log folder, which Loki already collects (part 6).

## Path A vs Path B

**Path A: NAS-native retention.** Use the NAS's scheduled tasks or a recycle
bin retention policy. Fewer moving parts if your NAS user can do it. You do not
get "oldest across three folders until 85%," and deletes through the share may
land in the recycle bin and keep counting against the quota.

**Path B: a hub job over SSH with folder-name ages.** A bit more code, but the
policy is exactly what you want, the dry run is real, and the same push channel
as everything else tells you when it acted.

I run Path B, mostly because Path A could not do the quota math without admin.

## Tie-in: the storage watch

The read-only storage watch from
[part 3](/posts/immich-gpu-ml-failover-storage-watch/) tracks this share too,
including a projection of when it would reach 90% of its quota at the current
7 day growth rate. If that projection is inside 14 days, I get a push before the
prune ever has to run.

One more note from testing: the truck computer's built-in Wi-Fi tops out around 80 to 100
Mbps, which matches the archive rate SentryUSB reports. A big backlog is not
a quick sync. If the truck sleeps before the sync finishes, the rest
waits for next time. Retention has to assume the archive is sometimes behind.

## Shipping the truck computer's logs

The truck computer also ships its own journal to the log stack on the hub (part
6). On December 9 I fixed a stale-cursor bug in that shipper. It saves a journal
cursor so it knows where to resume, but the entry that cursor pointed at could
disappear: the journal rotated, or the last second of journal was lost in a
power cut. The shipper then had nowhere valid to resume from.

It now checks that the saved cursor still points at a real journal entry. If it
does not, it resumes from the timestamp of the last line it shipped, and a 4xx
answer from the log store drops that batch instead of retrying it forever. I
verified that lines show up in the log store within seconds, and that the hourly
counts are continuous except for the hours the computer was off.

## SA takeaway

Retention is part of the design, not cleanup you add later. Decide three things
up front: the normal policy (90 days of rolling footage), the emergency policy
(oldest first above 90%, down to 85%, never the last 7 days), and the signal that
tells you the pipeline has stopped (freshness, not errors). It is the same
conversation I have about log and backup retention on a cluster: the volume is
fine until the quota you forgot about is not.

Next: [part 6, backups, disk cleanup, and observability](/posts/home-lab-backups-cleanup-observability/).

## Related posts

- [Tesla Sentry clips to the NAS with a small truck computer](/posts/tesla-sentry-synology-archive/)
- [Archiving Blink Camera Clips to a NAS](/posts/blink-camera-synology-archive/)
- [Home lab series overview](/posts/home-lab-overview/)

<!-- PART 7 PENDING: uncomment this item when Part 7 is published. The link would
     404 before then. Title is TBD; the slug is the draft's permalink.
- [Part 7 title TBD: truck computer brownouts, a CPU cap, and syncing over Starlink](/posts/truck-computer-brownouts-cpu-cap-starlink-sync/)
-->
