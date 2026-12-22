---
title: "What's New in Red Hat OpenShift AI 3.6"
description: >-
  Plan an OpenShift AI 3.6 upgrade from 3.5. Check AI Hub settings, MCP
  support, gateway policies, inference routing, and evaluation results.
date: 2026-12-10 08:00:00 -0600
last_modified_at: 2026-12-22 13:00:00 -0600
categories: [OpenShift]
tags: [openshift, ai-inference, mcp, security]
permalink: /posts/openshift-ai-3-6-features/
social_label: OpenShift AI 3.6
social_title: |-
  What to test
  before upgrading
social_subtitle: AI Hub, agent tools, and inference routing
---

> I work at Red Hat. This is my personal perspective.
{: .prompt-info }

Red Hat OpenShift AI Self-Managed 3.6 [reached general availability on
December 16, 2026][lifecycle]. If you're running 3.5, the first thing I'd
check is whether AI Hub will still be enabled after the upgrade. A write
during the move to the v3 API can leave the operator treating a managed
component as removed.

I updated this guide on December 22 using the [3.6 release notes][notes].
As in [my 3.5 guide][rhai35], I'd test the upgrade on a cluster that
already serves a model and runs an agent workflow. That gives me a
working baseline for permissions, latency, and evaluation results.

## Check the upgrade path from 3.5

Red Hat [lists OpenShift 4.20, 4.21, 4.22, and 5.0 for 3.6][lifecycle].
If you're running 3.5 on 4.19, plan the OpenShift upgrade first. Also
check your support window. Maintenance for 3.6 ends September 17, 2027.
The 3.5 EUS window runs through February 28, 2028. I'd compare those
dates with the next maintenance window before changing [channels][channels].

1. **Run the required readiness check.** In the authenticated CLI container
   described in the [release notes][notes], run
   `/opt/rhai-cli/bin/rhai-cli lint --target-version 3.6.0`. Resolve any
   findings about the Workload Variant Autoscaler, Training Operator, or
   stored v1 resources. Repeat the check until it exits with code 0.
2. **Record the current component settings.** Save the `DataScienceCluster`
   configuration. Check the model registry, dashboard, and Feature Store
   management states. A write by the 3.5 operator during conversion can
   drop these settings, and restoring the conversion webhook won't bring
   them back.
3. **Rehearse the documented workaround.** For the affected 3.5-to-3.6
   upgrade, Red Hat directs administrators to scale the OpenShift AI
   Operator deployment to zero replicas before approving the upgrade in
   Operator Lifecycle Manager. Follow the AI Hub known issue in the
   [release notes][notes] for your build. After the 3.6 operator starts,
   compare the v3 settings with your saved configuration. Check
   `spec.components.aiHub.managementState` first.

## Separate the agent controls by support level

Jennifer Vargas's December 8 article is the clearest map of what 3.6 adds
around agents. I used it for a returns desk in
[Designing a Returns Agent with Red Hat AI 3.6][returns]. The platform
question is which of those controls you can depend on.

| Control | Support in 3.6 | What I'd test |
| --- | --- | --- |
| MCP Lifecycle Operator | Generally available | Deploy a server and verify its endpoint and network policy. |
| MCP gateway integration | Registering a server through `MCPServer.spec.gateway` is Technology Preview. The gateway requires a separate Red Hat Connectivity Link installation. | Confirm the server stays registered after an edit. |
| Gen AI Studio | The playground, prompt management, inline RAG, and MCP servers configured through a config map are generally available. MCP Registry discovery, guardrails, and tracing in Studio remain Technology Preview. | Reproduce a prompt with a fixed set of tools. |
| OpenShell | Technology Preview | Use synthetic cases to test which files and services the agent can reach. |
| AI Gateway API translation | Technology Preview | Check streaming and model aliases with a lab client. |
| Multi-cluster Models-as-a-Service | Technology Preview | Test subscriptions and routing across two clusters. |

[3.6 release notes][notes] · [Supported configurations][support] ·
[Vargas on agents and AI 3.6][vargas] ·
[Multi-cluster Models-as-a-Service preview][multicluster]

One lab test is easy to miss. The 3.6 dashboard can drop `spec.gateway`
when it saves an MCP server, even if you only change its name. Red Hat's
[workaround][notes] is to edit gateway-registered servers with `oc`
through the `mcp.x-k8s.io/v1beta1` API. I'd verify the registration
afterward and make sure the order service still rejects a request for
another customer's order.

## Register providers on the gateway that already enforces policy

Routing inference requests to external providers through Models-as-a-Service
(MaaS) is generally available. Managing those registrations and provider
settings in the dashboard is a Technology Preview. I'd use the same
subscription to test one approved model and one model the caller can't use.
If the subscription applies output guardrails, I'd also check that the
client handles a rejected streaming request. OpenShift AI 3.6 requires
non-streaming requests with those checks enabled. [MaaS release notes][notes]

The AI Gateway translation preview is a different surface. It is how a
client keeps one API shape while the platform talks to more than one
provider. I would keep production clients on the MaaS gateway, where the
quota and the guardrail already apply. A translation lab that bypasses
that gateway has not inherited those controls. That split is the same one
I want in front of a self-hosted open-weight model. The internal EnMaaS
pilot showed the savings when the hosted model is the easy path. The
gateway that enforces the quota is what makes the number real. See
[Cut Token Spend with a Governed Inference Gateway][enmaas].

Two other [MaaS features are in Technology Preview][notes]. A
`MaaSModelRef` can omit `spec.tenantRef` when the route's gateway
identifies the tenant. Embedding models can use the same quota path,
with rate limits counted on input tokens.

## Prove prefix-cache routing before you read the dashboard

The announcement says 3.6 brings batch inference and prefill-decode
disaggregation to general availability through llm-d. Prefill-decode
disaggregation is described for OpenShift with NVIDIA GPUs over
InfiniBand. Intelligent inference scheduling, already generally available
on OpenShift, extends to Amazon EKS in this release. I would schedule
batch work onto spare capacity only after interactive latency still meets
its target on the same deployment. [Press release][press]

I would test the gateway before collecting latency numbers. The
[3.6 known issues][notes] describe a startup ordering problem that can
leave Connectivity Link running without its authentication and rate
limiting controllers. Check for `MissingDependency`, then confirm that
a request without credentials fails and a test client hits its quota.

For routing, replay a prompt with a long shared prefix and check which
replica handles the next request. Compare the endpoint picker's decision
with cache use and time to first token. A successful HTTP response alone
can't tell you whether the scheduler reused the prefix. I use the replay
in [Will a Shared KV Cache Help Your AI Workload?][kvcache].

The [Early Access notes][ea-chapter] described a tokenizer issue
(`RHOAIENG-96447`) that could make every replica score the same. I'd
keep the replay as a regression test and check the installed build's
known issues before applying any tokenizer override.

## Trace one request and rerun one evaluation

The observability write-up describes the 3.6 monitoring, tracing, and
logging stack as generally available, built on the OpenShift cluster
observability operator: Prometheus, Loki, Tempo, and Perses. vLLM, the
llm-d scheduler, MaaS, and KServe emit OpenTelemetry signals, so one
request can be followed from the gateway to the first token. Twelve new
llm-d panels cover queue depth, key-value (KV) cache use, errors, time to
first token, and the split between prefill and decode, per pod and per
model. Agent traces include tool calls. MLflow gains an Agent
observability view aimed at production-sized trace volumes. Correlating an
alert to the engine log with Korrel8r is a Technology Preview in that
write-up. [Inference observability in 3.6][observability]

I'd send a single request and find its trace, the corresponding change
in request counts, and the engine log entry before turning on more
alerts. That also gives the on-call team a known example to follow.

The evaluation gallery is how I would stop re-assembling tests for every
model change. The 3.6 write-up describes curated collections for
knowledge and reasoning, document understanding, instruction following,
tool use, trustworthiness, and multimodal tasks, plus a custom collection
whose benchmark list and pass criteria stay fixed across runs. The
announcement also lists scheduled adversarial red-team testing in the
evaluation hub as general availability. The [3.6 known issues][notes]
also flag a certificate problem between EvalHub and MLflow after a 3.5
upgrade. If job submission fails with a certificate error, check the
trusted CA bundle referenced by `spec.mlflow.tls.caBundle`.
[Evaluation gallery][gallery]

I would save one collection, run it twice against the same model, and
compare the two runs before I add a second model. A collection that
cannot be repeated is a demo.

## Check the cluster settings behind the workload

Supported 3.6 components inherit the cluster TLS security profile. If
a component can't read the profile or the profile is invalid, the
component can restart repeatedly. I'd check the profile and permissions
before treating that restart as a model failure. [TLS changes][notes]

Workbench images now support ARM64 as well as x86_64. I'd check the
[image and accelerator support matrix][support] for the exact notebook
image a team uses before moving a project to ARM nodes.

Confidential model serving is a **Technology Preview** in the
[3.6 release notes][notes]. I'd test attestation and weight decryption
with a disposable model using the approach in
[Confidential AI on OpenShift: TEEs, GPUs, and Trustee][confidential].

## The solutions architect takeaway

I would take 3.6 to a platform review in this order:

1. **Confirm the upgrade path.** Check cluster compatibility, support
   dates, and the readiness scan before scheduling the change.
2. **Compare component settings.** Verify AI Hub, the dashboard, and
   Feature Store after conversion to v3.
3. **Check tool and model permissions.** Keep preview integrations in
   the lab. Confirm the service that owns the record authorizes writes.
4. **Replay a shared prefix.** Check the scheduler's choice and the
   time to first token against the 3.5 baseline.
5. **Trace one request and rerun one evaluation collection.** That pair
   tells you observability and EvalHub survived the upgrade.

> Want help planning an OpenShift AI 3.6 lab?
> Reach out to your Red Hat account team, and prove one traced inference
> request plus one repeated evaluation collection on a non-production
> cluster before you change the production channel.
{: .prompt-tip }

## Related posts

- [What's New in Red Hat OpenShift AI 3.5][rhai35]
- [Designing a Returns Agent with Red Hat AI 3.6][returns]
- [Cut Token Spend with a Governed Inference Gateway][enmaas]
- [Will a Shared KV Cache Help Your AI Workload?][kvcache]
- [Confidential AI on OpenShift: TEEs, GPUs, and Trustee][confidential]

## Further reading

- [Red Hat AI 3.6 press release][press]
- [OpenShift AI 3.6 release notes][notes]
- [OpenShift AI supported configurations][support]
- [OpenShift Operator life cycles][lifecycle]
- [AI agents and Red Hat AI 3.6][vargas]
- [Inference-stack observability in Red Hat AI 3.6][observability]
- [Evaluation gallery in Red Hat AI 3.6][gallery]
- [Multi-cluster Model-as-a-Service preview][multicluster]

[press]: https://www.redhat.com/en/about/press-releases/red-hat-brings-autonomous-ai-agents-under-enterprise-control-red-hat-ai-36
[notes]: https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes
[lifecycle]: https://access.redhat.com/support/policy/updates/openshift_operators
[support]: https://access.redhat.com/kb/rhoai-supported-configs
[channels]: https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/install-understanding_update_channels_2
[ea-chapter]: https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/3.6_early_access_release_notes/release-notes-3-6-ea2_release-notes-3-6-ea2
[vargas]: https://www.redhat.com/en/blog/ai-agents-are-reshaping-enterprise-applications-red-hat-ai-evolving-them
[observability]: https://www.redhat.com/en/blog/full-inference-stack-observability-now-ga-red-hat-ai-36-monitor-llm-inference-latency-and-gpu-utilization-production
[gallery]: https://www.redhat.com/en/blog/evaluation-gallery-curated-repeatable-model-evaluation
[multicluster]: https://www.redhat.com/en/blog/red-hat-ai-36-introduces-ai-service-provider-enhancements-multicluster-model-services
[rhai35]: /posts/openshift-ai-3-5-features/
[returns]: /posts/red-hat-ai-3-6-returns-agent/
[enmaas]: /posts/enmaas-open-source-inference-gateway/
[kvcache]: /posts/openshift-shared-kv-cache-benchmark/
[confidential]: /posts/confidential-ai-openshift-trustee-nras/
