---
title: "Cut Token Spend with a Governed Inference Gateway"
description: >-
  How Red Hat's EnMaaS pilot put frontier and open-weight models behind one
  gateway, shifted routine coding traffic, and cut its token spend by 40% to 70%.
date: 2026-12-10 07:00:00 -0600
categories: [OpenShift, AI]
tags: [openshift, ai-inference, vllm, llm-d]
permalink: /posts/enmaas-open-source-inference-gateway/
youtube_short: "oFZ6rhTNPiI"
youtube_short_at: "2026-12-21T09:00:00-06:00"
social_label: OpenShift AI
social_title: |-
  Cut token spend
  with one gateway
social_subtitle: Frontier APIs and hosted open-weight models
---

> I work at Red Hat. This is my personal perspective.
{: .prompt-info }

A coding assistant that calls a frontier API on every completion shows up
on a bill before it shows up in an architecture review. I'd give developers
one key, keep that frontier model available for the work that needs it, and
send the routine traffic to a model the platform hosts.

On November 9, Stephen Watt described how Red Hat did that for its own
engineering organization. Engineering Model-as-a-Service (EnMaaS) is the
internal pilot, deployed on Red Hat AI. [Praxis][praxis] is the gateway.
[llm-d][llmd] and vLLM serve the open-weight models. Commercial APIs,
including Anthropic and OpenAI, stay on the same key. In one 30-day window
the platform processed more than 1 trillion tokens. Usage that started
about 70/30 in favor of commercial frontier APIs moved to about 30/70
toward the hosted open-weight models, and that share was still growing.
Effective token spend landed 40% to 70% below the previous frontier
pricing. Watt is explicit that the range depends on prompt-cache efficiency
and which model the gateway selected. [EnMaaS pilot][enmaas]

I'd treat 40% to 70% as the result Red Hat measured on its own traffic.
The figure I'd take to a budget review comes from replaying the requests
this platform actually sends, through the same shape: one front door, a
quota the team can see, and a hosted model that is the default path.

## Put both model classes on one key

The friction EnMaaS removed was the extra signup. Developers had been
collecting provider accounts. The pilot replaced that with an SSO portal
and a single gateway key that reaches frontier APIs and the models hosted
inside the company. Administrators enable models per team. On the hosted
side, the models they named include GLM, served with llm-d in partnership
with IBM Research. Engineers kept the tools they already used: commercial
coding harnesses, open source harnesses, and agent frameworks.
[EnMaaS pilot][enmaas]

I'd publish two model names and leave both visible in the client
configuration. One name is the frontier API. One name is the hosted model.
When a completion is wrong, the person debugging it can say which model
produced it. Praxis inspects the prompt, routes on the request body,
translates APIs, and applies guardrails in one Rust process. A policy
engine contributed by IBM Research enforces the safety rules. Routing at
the gateway is what makes a single key possible. Logging the selected
model is what makes the result debuggable.

Praxis joined the Cloud Native Computing Foundation (CNCF) in September
2026. The proxy framework and the AI gateway built on it live in separate
repositories. I'd evaluate that gateway against the Red Hat AI release we
are installing. In [What's New in Red Hat OpenShift AI 3.5][rhai35], the
supported llm-d path uses Istio and the Gateway API Inference Extension. A
lab that puts Praxis in front should name that choice and run it beside
the gateway the installed release supports.

## Move the routine traffic first

Frontier models get early experiments started. The ongoing bill is the
coding, evaluation, and agent traffic that can run on an open-weight model
once that model is as easy to call. EnMaaS used Praxis to send the routine
share to hosted models, and the majority of that coding and evaluation
traffic left the external APIs. [EnMaaS pilot][enmaas]

I'd start with the workload that already dominates the invoice. For most
teams, that is IDE completion or a nightly evaluation harness. I'd record
a week of real traffic before I change the default:

| What to record                                         | Why it decides the move                                                                                    |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| Model name on each request                             | Shows the starting mix, the same way Red Hat's 70/30 split was measured.                                  |
| Input tokens, output tokens, and prefix-cache hits     | The 40% to 70% range in the pilot moved with cache efficiency and routing.                                |
| Whether the developer kept the completion              | A cheaper answer the developer discards and reruns on the frontier model still costs that rerun.         |
| Client-observed time to first token                    | The hosted tier has to stay inside the latency the tool already expects.                                  |

The serving tier under the pilot is llm-d, which joined the CNCF in March
2026. It schedules vLLM replicas on live load, predicted latency, and
prefix affinity. It tiers the key-value (KV) cache across GPU, CPU, and
NVMe so peers can reuse cache blocks, splits prefill from decode, and can
run multi-node expert parallelism for mixture-of-experts models. The
internal estate served about a dozen open-weight models across hundreds of
GPUs. That footprint is what the platform looked like after the traffic
moved. A first pilot on one team starts with the single workload in the
table. I'd measure prefix reuse with the replay in
[Will a Shared KV Cache Help Your AI Workload?][kvcache]
before I treat cache hits as part of the savings.

## Let a spent quota fall back to the hosted model

A gateway that only forwards requests still lets a team discover its bill
at the end of the month. EnMaaS accounts for tokens per user, team, and
model, applies rate limits, and can enforce a monthly budget. When a
commercial budget is exhausted, Praxis can answer from the hosted
open-weight model. The response is configurable: a soft limit that reports
the overrun, or a hard limit, including rules that change by time of day.
[EnMaaS pilot][enmaas]

I'd run a soft limit for one billing cycle and show each team the curve.
Then I'd turn on fallback for IDE completion and for agent loops that
should keep running after hours. A request that has to stay on the
frontier model should stop with an error the developer can read. The
client configuration is where that choice is written down, so a later
review can see which requests were allowed to change models.

The gateway holds the developer credential and injects the upstream key
for that tenant and destination. Provider keys stay off the laptop. The
platform team can rotate the upstream secret without issuing a new key to
every engineer.

## Keep the agent inside a runtime boundary

Once those agents called models through Praxis, the teams placed them in
[OpenShell][openshell], an open source agent runtime. OpenShell isolates
the agent and limits what it can do with local files, credentials, and the
network. Red Hat also uses it around the agents in its internal
software-delivery pipeline. [EnMaaS pilot][enmaas]

I'd keep the two controls separate. The gateway decides the model, the
quota, and the fallback. OpenShell decides which files, credentials, and
hosts the agent process may touch. I walked through a narrower version of
that split for cluster changes in
[What I'd Let an AI Agent Touch on OpenShift 5][agent-access].
In the Red Hat AI 3.6 announcement behind
[Designing a Returns Agent with Red Hat AI 3.6][returns],
OpenShell is a Technology Preview. I'd try it in a lab with synthetic
cases, and I'd leave authorization on the systems that own the records.

## The solutions architect takeaway

When someone brings me the 40% to 70% figure, I'd walk the design in this
order:

1. **One key.** SSO to a gateway that can reach the frontier API and the
   hosted model. Retire personal provider accounts for that team.
2. **A visible default.** Routine coding and evaluation call the hosted
   model by name. The frontier model stays available, and the client
   records which one answered.
3. **A quota with a fallback you chose.** Soft-limit for a cycle, then
   fall back to the hosted model for the workloads that can tolerate it.
   Stop the requests that have to stay on the frontier model.
4. **A serving tier sized to the traffic you moved.** llm-d and vLLM, with
   a measured prefix-cache hit rate and time to first token, before anyone
   copies a GPU count from a slide.
5. **Your own ratio.** Replay a week of requests. Report the mix, the
   tokens, the reruns, and the spend against the frontier price you pay
   today. That figure replaces 40% to 70% in the business case.

Praxis, llm-d, and OpenShell are the open source pieces of the pilot.
EnMaaS is the internal service Red Hat ran on top of them. I'd adopt the
pieces that match the support status of the Red Hat AI release in front of
me, and I'd use the pilot as evidence that developers move to the hosted
model when it is the easy path.

## Related posts

- [What's New in Red Hat OpenShift AI 3.5][rhai35]
- [What's New in Red Hat OpenShift AI 3.6](/posts/openshift-ai-3-6-features/)
- [Will a Shared KV Cache Help Your AI Workload?][kvcache]
- [Designing a Returns Agent with Red Hat AI 3.6][returns]
- [What I'd Let an AI Agent Touch on OpenShift 5][agent-access]

> Want help designing a governed inference gateway on OpenShift?
> Reach out to your Red Hat account team, and start by sending one team's
> IDE traffic through a single key so you can see which model answered.
{: .prompt-tip }

## Further reading

- [EnMaaS: Red Hat's pilot for open source inference][enmaas]
- [Praxis proxy framework](https://github.com/praxis-proxy/praxis)
- [Praxis AI gateway][praxis]
- [llm-d][llmd]
- [OpenShell][openshell]
- [llm-d project page at the CNCF](https://www.cncf.io/projects/llm-d/)

[enmaas]: https://www.redhat.com/en/blog/EnMaaS-Red-Hat-pilot-for-open-source-inference
[praxis]: https://github.com/praxis-proxy/ai
[llmd]: https://github.com/llm-d/llm-d
[openshell]: https://github.com/ai-openshell/openshell
[rhai35]: /posts/openshift-ai-3-5-features/
[kvcache]: /posts/openshift-shared-kv-cache-benchmark/
[returns]: /posts/red-hat-ai-3-6-returns-agent/
[agent-access]: /posts/openshift-5-lightspeed-agent-access/
