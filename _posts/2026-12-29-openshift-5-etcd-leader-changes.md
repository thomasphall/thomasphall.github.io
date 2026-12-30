---
title: "Seeing More etcd Leader Changes After Upgrading to OpenShift 5?"
description: "Use PromQL and etcd logs to tell a planned leadership transfer from control plane instability after upgrading to OpenShift 5."
categories: [OpenShift]
tags: [openshift, etcd, monitoring, prometheus, troubleshooting]
permalink: /posts/openshift-5-etcd-leader-changes/
youtube_short: "2QPH3auL7rM"
social_title: |-
  More etcd leader changes
  after the upgrade?
social_label: OpenShift Operations
social_subtitle: OpenShift 5 · etcd · PromQL
---

It's the first morning after an OpenShift 5 upgrade. The dashboard shows three etcd leader changes overnight. Someone asks whether to raise the alert threshold.

I'd ask to see the query behind that panel first.

**Three etcd members can all report the same leadership transfer.** OpenShift 5 also introduces a reason for etcd to change leaders on purpose. I'd keep the alert in place and check what happened at the time of the change.

> These views are my own and do not necessarily represent Red Hat. The numbers below are illustrative. The commands assume a self-managed cluster with three etcd members and access to platform metrics and control plane logs.
{: .prompt-info }

## How one handoff turns into three

Suppose the panel adds up the increases in `etcd_server_leader_changes_seen_total` across all three members. Here are the raw counter values on either side of a single handoff.

| Member | 02:13 UTC | 02:15 UTC | Change |
| --- | ---: | ---: | ---: |
| control-0 | 42 | 43 | +1 |
| control-1 | 37 | 38 | +1 |
| control-2 | 51 | 52 | +1 |

Each member [counts the leader changes](https://etcd.io/docs/v3.6/metrics/) it has seen since startup. At 02:14 UTC, all three saw the same handoff. The panel shows **three observations of one event**. The counters alone can't tell us why leadership changed.

I wouldn't divide by three, either. A restart or a missing scrape can leave you with a different set of observations. Keep the member labels and line up the timestamps.

## Why OpenShift 5 might move the leader

[Defragmentation](https://etcd.io/docs/v3.6/op-guide/maintenance/) returns unused database space to the filesystem. While etcd rebuilds the database on a member, reads and writes on that member block. If that member is the leader, a long pause risks an election when its peers time out.

In [OpenShift 5.0](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/whats_new-rn_ocp_release_notes_notable_changes), the etcd Operator transfers leadership before it attempts to defragment the leader. Another member takes over through an expedited election.

Red Hat puts a useful limit on what that change explains. Under normal conditions, it adds **at most one election per defragmentation reconciliation cycle**. That's one pass through the Operator's defragmentation checks. It doesn't give you a fixed number of elections to ignore every hour. Red Hat also says the existing alerts for excessive elections should remain reliable.

## Reconstruct the 02:14 change

If the API is timing out or the excessive-election alert is firing, start your incident response now. You can run these checks while the team investigates.

### 1. Compare the members

In **Observe → Metrics**, select the affected cluster and graph the raw counter around the incident. Zoom in until you can see when each line stepped up.

```promql
etcd_server_leader_changes_seen_total
```

For a longer review, this query helps locate the busy periods. Keep each series separate.

```promql
increase(etcd_server_leader_changes_seen_total[15m])
```

[Prometheus extrapolates](https://prometheus.io/docs/prometheus/latest/querying/functions/#increase) to the edges of the range, so you might see a fractional result. A single change can also appear in several overlapping 15-minute windows. Go back to the raw steps before counting events.

### 2. Find out who handed off leadership

For a recent incident, I'd start with these read-only checks. Adjust the lookback to cover the event.

```bash
oc get clusteroperator etcd
oc get pods -n openshift-etcd -l app=etcd -o wide

oc logs -n openshift-etcd -l app=etcd -c etcd \
  --since=2h --timestamps --prefix --tail=-1 \
  | grep -Ei 'leader|transfer|defrag'
```

The pod prefix tells you which member wrote each line. Compare timestamps across pods because the combined output can group lines by pod. With a label selector, `--tail=-1` overrides the [default limit of ten lines per pod](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/).

I'd look for two things in the logs. First, did `control-0` hand leadership to `control-1`? Then, did defragmentation start and finish on `control-0`, the former leader? A defrag message on a follower around the same time wouldn't explain the election.

If the logs have rotated, check retained logs for that window. A healthy Operator this morning can't tell you what happened at 02:14.

### 3. Check for API impact

Look at API request latency, timeouts, and failed writes over the same interval. Graph `etcd_server_has_leader` by member. A value of `1` means that member sees a leader. It doesn't identify which member is leading. Treat a zero as a member reporting no leader. A gap leaves you without a reading.

If the changes repeat, I'd put these two [etcd performance metrics](https://etcd.io/docs/v3.6/metrics/) alongside the timeline. Both queries return the 99th percentile in milliseconds.

**Write-ahead log sync time by member**

```promql
1000 * histogram_quantile(
  0.99, rate(etcd_disk_wal_fsync_duration_seconds_bucket[5m])
)
```

**Round-trip time between peers**

```promql
1000 * histogram_quantile(
  0.99, rate(etcd_network_peer_round_trip_time_seconds_bucket[5m])
)
```

A rise in sync time on the old leader *before* the election gives the storage team a specific node and time to investigate. If several slow peer paths share one node, check that node's CPU pressure and network path. A five-minute percentile can hide a brief stall, so check the logs for the seconds around the change.

## What I'd put in the change ticket

If the evidence lines up, here's how I'd close the overnight review.

> At 02:14 UTC, all three members observed one leadership transfer from control-0 to control-1. The former leader then completed defragmentation. We saw no further changes through 03:00 UTC and no increase in API errors or latency. Alert thresholds are unchanged.

If the only evidence is three counter increments, I'd leave the cause open. If the counters rise again at 02:18 and 02:21 while the API is timing out, I'd investigate both later changes. The planned handoff explains only the 02:14 change.

The dashboard change I'd make after the upgrade is simple. **Show the three members on separate lines and label the panel “Leader changes observed per member.”** The next person on call can see whether those lines moved together.
