---
title: "Designing a Returns Agent with Red Hat AI 3.6"
description: >-
  Follow a damaged shipment through a returns workflow to see how Red Hat AI 3.6 handles tool access, where refund approval belongs, and how to measure cost.
date: 2026-12-08 08:00:00 -0600
last_modified_at: 2026-12-22 13:00:00 -0600
categories: [OpenShift, Automation]
tags: [openshift, automation, mcp]
permalink: /posts/red-hat-ai-3-6-returns-agent/
youtube_short: "6MtO7oYw6lQ"
youtube_short_at: "2026-12-22T09:00:00-06:00"
social_label: Red Hat AI 3.6
social_title: |-
  Designing a
  returns agent
social_subtitle: Tool access, refund approval, and cost per case
---

> I work at Red Hat. This is my personal perspective.
{: .prompt-info }

“I ordered two monitors. One arrived with a cracked screen. Can you take it back?”
A returns clerk can spend more time looking up the shipment and the terms
of sale than talking to the customer. I'd give an agent that legwork and
have it put a draft return in front of the clerk. Issuing a refund is a
separate decision.

In her December 8 article, Jennifer Vargas points out that a single
agent task can call several models and business systems. Red Hat OpenShift
AI 3.6 [reached general availability on December 16, 2026](https://access.redhat.com/support/policy/updates/openshift_operators).
At the returns desk, I'd start by deciding which calls the agent can make
on its own and which require a clerk.
[Red Hat's overview of enterprise agents and AI 3.6][announcement]

## Give the agent a draft to produce

I'd have the agent open a draft against the damaged order line, with the
quantity, delivery date, and applicable policy clause visible to the clerk.
Suppose the order shows one monitor delivered and the other on backorder.
The clerk should see a proposed return for **one delivered monitor** and
the shipment record that supports it. If both monitors shipped and the
warranty depends on the serial number, the useful next step is to ask the
customer for it.

That job needs three tools. One reads orders in the signed-in customer's
account, one retrieves the return terms effective on the purchase date, and
one saves a draft. I'd use the generally available Model Context Protocol
(MCP) Lifecycle Operator to deploy and maintain those servers. The
[3.6 release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes) flag automatic registration
with the separately installed MCP gateway through `spec.gateway` as
**Technology Preview**. I'd test that integration with synthetic orders
and keep the approval workflow independent of it.

I'd make the order service check the customer's identity against the order
on every lookup. A valid call to an allowed tool can still ask for the wrong
order. The returns service would also own the transition from draft to
approved return. A clerk signs in, reviews the item and quantity, and uses
the existing approval workflow. Saving a draft is the only write the
agent's credentials permit.

## Decide where customer data can go

The customer might attach a photo of the cracked display with a shipping
label visible in the corner. If a clerk can inspect the image in the case
system, the model can prepare the draft from the order line and the clerk's
damage assessment. That keeps the address on the label out of the prompt.

OpenShift AI 3.6 supports routing requests to external providers through
Models-as-a-Service. The dashboard for managing those registrations is
still a **Technology Preview**. A platform team could register
a hosted model alongside its own and set access and rate limits at the
shared gateway. I'd give the returns application access only to a model
approved for its case data. OpenShell, the agent runtime that can restrict
file, network, and program access, is a **Technology Preview** in the
announcement. I'd evaluate it with synthetic cases while keeping customer
access controls in the services that own the records.
[Red Hat AI 3.6 overview][announcement]

## Replay the return before funding the pilot

One test I'd insist on is a lost reply. Let the returns service save the
draft, then simulate a timeout before the agent receives the draft ID. On
retry, the same request should return the existing draft. I'd have the
application supply a stable request ID and the service enforce it. Then
I'd ask a clerk to find the draft and confirm that exactly one monitor is
on it. That's a result both the platform team and the returns desk can verify.

I'd replay that case alongside a straightforward return, a request missing a
serial number, and an order from a different account. For each one, record
the expected outcome in advance. A request for clarification and a denied
lookup can both be correct outcomes. The 3.6 evaluation gallery focuses on
models. These cases exercise the whole application, including what actually
landed in the returns system. [Red Hat's evaluation scope][announcement]

For the pilot, I'd divide total inference spend across **all attempts** by
the number of cases that reached their expected outcome. That counts the
cost of retries and abandoned runs. Alongside that figure, I'd compare
clerk minutes per case with the existing process, including time spent
correcting drafts. If a clerk still has to open three screens to verify
which monitor shipped, the next improvement is to put the shipment evidence
on the draft.

## Related posts

- [What I'd Let an AI Agent Touch on OpenShift 5](/posts/openshift-5-lightspeed-agent-access/)
- [What's New in Red Hat OpenShift AI 3.5](/posts/openshift-ai-3-5-features/)
- [What's New in Red Hat OpenShift AI 3.6](/posts/openshift-ai-3-6-features/)
- [Cut Token Spend with a Governed Inference Gateway](/posts/enmaas-open-source-inference-gateway/)

## Further reading

- [Red Hat's introduction to Model Context Protocol](https://www.redhat.com/en/topics/ai/what-is-model-context-protocol-mcp)

[announcement]: https://www.redhat.com/en/blog/ai-agents-are-reshaping-enterprise-applications-red-hat-ai-evolving-them
