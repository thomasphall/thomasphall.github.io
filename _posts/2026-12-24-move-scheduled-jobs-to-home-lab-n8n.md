---
title: "Move Scheduled Jobs to the Home Lab Without Running Them Twice"
description: >-
  How I move recurring checks from a cloud assistant to n8n on the always-on
  hub: one scheduler per job, deterministic checks, alerts only on change,
  and a local model only where judgment actually helps.
categories: [Homelab, Automation]
tags: [homelab, n8n, automation, local-llm, scheduling, observability]
date: 2026-12-24 00:00:00 -0600
permalink: /posts/move-scheduled-jobs-to-home-lab-n8n/
short: false
social_title: |-
  Move the schedule home.
  Don't run it twice.
social_label: Homelab
social_subtitle: n8n · One scheduler · Alert on change
---

> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. This is a personal home lab, not
> a reference architecture. I have stripped hostnames, addresses, accounts, and
> anything that maps my house.
{: .prompt-info }

Some of my recurring checks ran in a cloud assistant: an hourly stock check, a daily listing check, small lookups. Each run used part of my cloud allowance just to fetch a page, compare it with the last result, and maybe send a message. My always-on hub (10 cores, 16 GB RAM) already runs n8n and the lab's other scheduled jobs. The hub can run those checks without using more of that allowance.

The move itself is easy. The mistakes are easy too, and most of them come from the cutover, not from the workflow.

## The rule: one scheduler per job

When you move a scheduled job, there is a window where the old scheduler and the new one both exist. If both are active, the job runs twice. For a check that only reads, that means duplicate notifications. For a job that writes, sends, or buys, it means duplicate actions.

So the rule I wrote down for these moves is blunt: **use one scheduler per watch, never both.** That applies whether the old scheduler is a cloud routine, a `launchd` job on the hub, or a cron entry on another machine.

Here's how I make the switch.

1. Build the new workflow and leave it unpublished. Disconnect any nodes that send notifications, write data, or place orders.
2. Run the check with the Manual Trigger. Compare the result with the old job's output for the same input.
3. If you want a day or two of comparisons, repeat the manual check. Keep the old scheduler in charge during that time.
4. Pause the old schedule and let any run in progress finish.
5. Reconnect the action nodes, [publish the new workflow](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/), and check the first scheduled run in the execution history.

I'd rather miss one check during the handoff than place the same order twice.

## Keep the check deterministic

A stock check or a listing check doesn't need a language model. It needs an HTTP request and a comparison. Every workflow I moved follows the same shape:

```text
Schedule Trigger ─┐
                  ├─> HTTP Request ─> Evaluate (Code) ─> Should notify? ─> Push notification
Manual Trigger  ─┘
```

The Manual Trigger lets me test the same fetch and evaluation nodes the schedule uses, with the notification node disconnected.

The Evaluate node decides, and it decides with code. Here is the shape of that decision, with the details generalized:

```javascript
// Read-only check. Never takes an action beyond notifying.
const sd = $getWorkflowStaticData('global');   // survives between runs
const now = Date.now();
const out = { should_notify: 'no', title: '', message: '', status: '' };

const item = parseTarget($input.first().json);

if (!item) {
  // Could not read the source. This is NOT the same as "the thing is gone".
  sd.consecutive_errors = (sd.consecutive_errors || 0) + 1;
  if (sd.consecutive_errors === ERROR_ALERT_AFTER) {
    out.should_notify = 'yes';
    out.message = 'Check failed ' + sd.consecutive_errors + ' runs in a row';
  }
  out.status = 'check failed';
} else {
  sd.consecutive_errors = 0;
  if (changedForTheWorse(item, sd) && shouldRemind(sd, now)) {
    out.should_notify = 'yes';
    out.message = describe(item);
    sd.last_alert = now;
  }
  sd.last_item = item;
}

return [{ json: out }];
```

A manual test tells me whether the decision logic works for that input. To check that the [error counter survives between runs](https://docs.n8n.io/code/cookbook/builtin/get-workflow-static-data/), I use a separate, published test workflow with a trigger, sample data, and no live actions. I feed it several failures in a row, then a successful response to confirm the counter resets.

Three behaviors are worth copying.

- **A failed fetch is never reported as the bad state.** If the source didn't answer, the workflow says the check failed. It does not say the item is missing, out of stock, or closed. One unofficial endpoint changing its format should not page me about a problem that doesn't exist.
- **Alert only on change, and don't repeat forever.** A condition that stays true sends a reminder at most every few hours, or once per distinct problem.
- **Wait for repeated failures before warning.** One timeout is noise. Several in a row are worth a message.

State between runs lives in workflow static data. That's simple, and it has a catch: it belongs to that workflow on that n8n instance. If you export and re-import the workflow somewhere else, expect the counters to start over, and expect one fresh alert.

## Where a local model belongs

The lab's local models are good at reading messy text and writing a short summary. They are not the right tool for "is this value different from last time." So I split the work:

| Step | Who does it | Why |
| --- | --- | --- |
| Fetch | HTTP Request | Deterministic, easy to retry |
| Decide whether to alert | Code node | Same input, same answer, every time |
| Summarize or classify text for a person | Local model through the n8n model router | Judgment and wording, where a small mistake is cheap |
| Notify | Push through the home automation hub | One delivery path for the phone |

When a workflow does call a model, it goes through the lab's existing router, which picks a host and falls back when the GPU machine is busy or off. That routing is covered in [Local LLM Routing](/posts/local-llm-gpu-failover-gaming-guard/), so I won't repeat it here. The point for scheduled jobs is narrower: **let the model write the message, not decide whether the message is sent**, unless a wrong decision is harmless.

And if the model host is down, the check should still run and still alert. A summary is a nice extra. A missed alert is not.

## Export workflows, keep credentials out

n8n workflows are JSON, so they belong in the lab's configuration repo like any other config. Credentials are referenced by ID, and the backup export keeps those IDs while leaving the credential bodies out. Check an export before committing it anyway: URLs, headers, and Code nodes can carry tokens or personal details that nobody meant to save.

```bash
# On the hub, export all workflows to files for review and commit
n8n export:workflow --all --separate --output=./workflows/
grep -rniE 'token|password|secret|api[_-]?key' ./workflows/ && echo "review before commit"
```

## Failure modes

| Failure | What happens | Guard |
| --- | --- | --- |
| Both schedulers are active. | Duplicate alerts or duplicate actions | Pause the old job before publishing the new workflow |
| Source endpoint changes format | Parser finds nothing | Treat "not found in response" as a failed check, not as the bad state |
| Hub reboots or n8n restarts | Missed runs during downtime | Know which jobs tolerate a missed run; check execution history after restarts |
| Notification path broken | Check runs, nobody hears | Send an occasional test notification through the same path |
| Workflow imported elsewhere | Static data reset | Expect counters to restart and possibly one repeat alert |
| Model host unavailable | Summary missing | Never block the alert on the summary |

## Which checks should stay in the cloud?

**Path A: keep scheduled checks in the cloud assistant.** No local dependency, and it keeps running if the house loses power or the hub is down. The cost is usage on every run, including the runs where nothing changed.

**Path B: run them in n8n on the always-on hub.** No per-run usage, the workflows sit next to the lab's other jobs and notifications, and they can call local models. The cost is that the hub becomes a dependency, and you own the cutover and the monitoring.

I use Path B for routine checks with simple logic, and I'd keep Path A for anything that genuinely needs a cloud assistant's reasoning or has to run when the house is offline.

## Solutions architect takeaway

1. Test the new check with its actions disconnected. Pause the old job before you publish the new one.
2. **Separate "the check failed" from "the thing failed."** Monitoring that confuses the two trains people to ignore it.
3. **Use models for judgment and wording, code for decisions** that must be repeatable.
4. **Treat workflow JSON as config**, review it for secrets, and keep it with the rest of the lab's configuration.

## Related posts

- [My Home Lab: One Always-On Hub and a GPU That Is Allowed to Sleep](/posts/home-lab-overview/)
- [Local LLM Routing: Prefer the GPU, Fail Over to the Hub, Get Out of the Way for Games](/posts/local-llm-gpu-failover-gaming-guard/)
- [Home Lab Backups, Disk Cleanup, and Observability Without Exposing Endpoints](/posts/home-lab-backups-cleanup-observability/)
