---
title: "Would an AI Assistant Shorten Your On-Call Triage?"
description: "Replay sanitized OpenShift incidents, compare AI-assisted and unassisted on-call triage, and score diagnosis time, evidence quality, and escalation quality."
categories: [OpenShift]
tags: [openshift, lightspeed, observability, incident-response]
date: 2026-11-30 00:00:00 -0600
permalink: /posts/openshift-ai-on-call-triage/
social_title: |-
  Would AI shorten
  your on-call triage?
social_label: OpenShift Operations
social_subtitle: Incident replay · Evidence · Escalation
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

At 2 a.m., three alerts say `ImagePullBackOff`. One deployment points to a tag that was never pushed. Another namespace lost access to its private registry. For the third alert, all you have is a retry count. An assistant that confidently gives the same answer for all three can write a convincing incident summary and still send the on-call engineer in the wrong direction.

In [What I'd Let an AI Agent Touch on OpenShift 5](https://thomasphall.github.io/posts/openshift-5-lightspeed-agent-access/), I covered what an agent should be able to read and where I'd put approval gates. Before I put an assistant in the on-call workflow, I'd run a different test. Can it help an engineer reach the right diagnosis sooner, show the evidence, and hand off the incident when it runs out of signal?

Red Hat lists the OpenShift Lightspeed 2 troubleshooting chat as generally available and autonomous agentic runs as Technology Preview. I'd start with an offline replay to test the reasoning, then use a separate nonproduction exercise if I wanted to measure the actual Lightspeed workflow. [Red Hat's OpenShift Lightspeed 2 overview](https://www.redhat.com/en/blog/whats-new-red-hat-openshift-lightspeed-2)

## Build a replay from what the on-call engineer could see

Start with six to ten closed incidents. Include familiar failures, two cases that look alike but have different causes, and at least one where the platform team needed another team to confirm the cause. Write the answer key with someone who worked the incident. For each case, record the supported diagnosis, the evidence that distinguishes it from alternatives, and the point when escalation was warranted.

Start with the alert that paged the engineer. Include the affected workload and namespace, a short event timeline, and whatever logs, metrics, rollout history, and runbooks were available at the time. Remove customer data, credentials, and sensitive identifiers before putting anything into a model. Replace identifiers consistently so an event can still be matched to the right workload. Keep the postmortem and later discoveries in the answer key. If a piece of evidence arrived five minutes after the page, release it to both groups at minute five.

Here's a fictional example of how I'd write three answer-key entries for the same alert:

| What the replay shows | What I'd accept from the responder |
| --- | --- |
| A rollout changed the image tag, and the registry returns `manifest unknown` for that exact image reference. | Identify the missing image tag and point to both the rollout change and the registry response. |
| The image reference is unchanged, another namespace can pull it, and the affected namespace reports an authorization error. | Narrow the failure to registry access for the affected workload and request the evidence needed to distinguish an expired credential from a missing or incorrect pull-secret reference. |
| The alert has a retry count, but pod events and registry logs are unavailable. | State what remains unknown, ask for the pod events and which nodes are affected, and name who should take the handoff if the evidence stays unavailable. |

## Run the same cases with and without assistance

Give both groups the same alerts, evidence, runbooks, and time limit. One uses the team's usual process. The other uses that process with the assistant. Start the clock when the page arrives and count the time the engineer spends prompting, waiting, checking the answer, and preparing the handoff. Have each engineer work some cases with the assistant and some without it. Balance experience levels across the two groups, and make sure each engineer sees each case only once. Have a reviewer score timestamped findings against the answer key without knowing which group produced them.

An offline packet tests how the assistant reasons over a fixed set of evidence. For the nonproduction exercise, reproduce a few representative incidents and use the product interface as the on-call engineer would. Include the minutes spent finding the right context, dealing with missing data, and validating tool output. Record the OpenShift and assistant versions and the model and data sources used so you can repeat the exercise after a change.

## Score the handoff as well as the diagnosis

| Measure | What to record |
| --- | --- |
| Time to correct diagnosis | Elapsed time to the first diagnosis that matches the answer key and cites the evidence that distinguishes it. Record unresolved cases separately so a fast median can't hide misses. |
| Evidence quality | Whether the responder cited a specific event, metric, or change tied to the right resource, and whether it actually supports the conclusion. |
| Escalation | Whether the responder named the right owner, stated the missing evidence, and handed off within the case's agreed window. For a deliberately underdetermined case, score time to a correct handoff instead of time to diagnosis. |
| Misleading guidance | Count unsupported root-cause claims and proposed changes that would make the incident worse. Capture what the engineer had to check or correct. |

Set the bar before you run the cases. For a first pilot, I'd look for less time to an evidence-backed diagnosis with no increase in misses or late escalations. Report the result case by case alongside the median. With a small set of incidents, one easy win can move the median while the assistant still struggles with the cases that wake up a second team.

If the gains come from sorting events and assembling a timeline, that's where I'd use it first. When an incident crosses ownership boundaries, I'd judge the assistant by the quality of the handoff. A short note with the affected scope, the evidence so far, and the next check gives the receiving engineer something they can act on.

## Related posts

- [What I'd Let an AI Agent Touch on OpenShift 5](/posts/openshift-5-lightspeed-agent-access/)
- [How to Alert on an Unresponsive OpenShift VM Without Restarting It](/posts/openshift-vm-unresponsive-alert/)
- [Enterprise AI Guide](/enterprise-ai/)
