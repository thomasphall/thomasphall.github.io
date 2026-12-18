---
title: "Will a Shared KV Cache Help Your AI Workload?"
description: "Benchmark local and shared KV prefix caching for AI inference on OpenShift with cold and warm requests, cross-replica traffic, and p95 time to first token."
categories: [OpenShift, AI]
tags: [openshift, ai-inference, vllm, kv-cache, performance]
date: 2026-12-04 00:00:00 -0600
permalink: /posts/openshift-shared-kv-cache-benchmark/
youtube_short: "-L6TfueXgE8"
youtube_short_at: "2026-12-24T09:00:00-06:00"
social_title: |-
  Will a shared KV cache
  help your AI workload?
social_label: OpenShift AI
social_subtitle: Prefix reuse · Cross-replica tests · p95 TTFT
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

A support assistant sends the same long runbook with every question. The first question lands on one GPU replica, and the next lands on another. Both replicas can answer, but the second may have to process the same runbook from scratch. Before I add a shared cache, I want to know how often that happens and whether it matters to the person waiting for an answer.

On December 1, 2026, Red Hat announced OpenShift certification for Tensormesh Platform, a distributed key-value (KV) cache for AI inference. That gives teams a concrete option to evaluate. I'd make the decision with a replay of the traffic my service actually sees. [Red Hat’s certification announcement](https://www.redhat.com/en/blog/optimizing-enterprise-ai-inference-tensormesh-platform-achieves-red-hat-openshift-certification)

## Find the part of the prompt you can reuse

During prefill, the model processes the input and builds attention keys and values. A compatible cached prefix lets the inference engine skip recomputing that part of the prompt. vLLM’s automatic prefix caching reuses identical leading token sequences. It saves work during prefill and leaves the work of generating new output tokens in place. Measure time to first token (TTFT) and generation speed separately. [vLLM automatic prefix caching](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/)

Look at the prompt after your app applies its chat template, tool definitions, and retrieved context. Two requests can contain the same runbook and still share little cacheable prefix if a timestamp or user-specific instruction appears near the front. Build a sanitized replay that preserves input lengths, stable prefixes, changing suffixes, and the time between related requests. Include short and unique prompts at roughly their real proportions. A synthetic runbook with a perfectly repeated prefix is useful for checking that the cache works.

## Compare reuse on one replica and across replicas

Use at least two replicas on separate nodes. Keep the model, tokenizer, runtime version, GPU allocation, replica count, output limits, and request arrival pattern fixed. Compare the local prefix cache alone with local plus shared caching, using the same routing policy for the main replay. If replica affinity is an option, try it as a separate baseline and check whether it concentrates the load.

| Run | How to set it up | What it tells you |
| --- | --- | --- |
| Cold prefix | Bring the model to readiness and send requests with fresh prefixes in both configurations. | Whether the shared-cache configuration adds latency on misses. |
| Warm, same replica | Prime replica A with a prefix, then send it a new question with the same prefix. | How much reuse you can already get from the local cache. |
| Warm, different replica | Prime A, then send the same prefix with a fresh question to B. Confirm which replica served each request and use a prefix B has never seen. | Whether cross-node reuse works and improves TTFT. |
| Production-like replay | Use the normal service endpoint and replay the same mix at typical and peak arrival rates. | Whether the gain survives real routing, cache eviction, and queueing. |

Use fresh prefix sets or clear the relevant caches between trials. For the cold-prefix run, warm the model with unrelated prompts so model startup and kernel warm-up don't dominate the measurement. For the cross-replica run, wait until the primed prefix is available in the shared tier before probing B. The production-like replay should preserve the real gap between requests, including requests that arrive before the cache can serve them. Repeat each configuration and record any differences across runs. [vLLM benchmark CLI](https://docs.vllm.ai/en/stable/benchmarking/cli/)

## Decide from the mixed workload

Measure **client-observed p95 TTFT** from the start of the request to the first streamed output token. Break it out by prompt length and workload, and report the overall p95 from the actual mixed replay. Include request counts, failures and timeouts, inter-token latency, and completed requests per second. Use the runtime’s cache metrics to check how many prompt tokens were reused and, where your integration exposes it, which tier served them. That helps explain whether a faster result came from cache reuse or a change in queueing. [vLLM production metrics](https://docs.vllm.ai/en/stable/usage/metrics/)

Before the test, set a target tied to the service’s latency objective. For example, if the assistant regularly misses its first-token target during peak traffic, ask whether the shared cache gets it back under that target without slowing unique prompts or increasing errors. Then take the shared tier out of service in the lab and measure what callers see. Include the extra storage and network capacity in the decision.

If reuse pays off mostly when requests land back on the same replica, I'd test affinity and keep an eye on uneven load. If matching requests routinely land on different replicas and cross-node reuse moves the mixed-workload p95 enough to meet the service target, I'd pilot shared caching on that workload first.

## Related posts

- [Cut Token Spend with a Governed Inference Gateway](/posts/enmaas-open-source-inference-gateway/)
- [OpenShift 5 AI with GPU Slices, Agent Sandbox and MCP](/posts/openshift-5-gpu-dra-mig-agent-sandbox-mcp-gateway/)
- [Enterprise AI Guide](/enterprise-ai/)
