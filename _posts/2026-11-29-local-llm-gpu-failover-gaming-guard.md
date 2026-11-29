---
title: "Local LLM Routing: Prefer the GPU, Fail Over to the Hub, Get Out of the Way for Games"
description: >-
  How my home lab routes text requests to a GPU PC first, falls
  back to an always-on hub, and uses a gaming guard plus a 503 gate so a game never
  waits on a model and a model never waits on a timeout.
date: 2026-11-29 08:02:00 -0600
categories: [Homelab, AI]
tags: [homelab, local-llm, ollama, open-webui, n8n, automation]
permalink: /posts/local-llm-gpu-failover-gaming-guard/
mermaid: true
social_title: |-
  Prefer the GPU,
  yield to the game
social_label: Homelab
social_subtitle: Ollama · Open WebUI · n8n · Gaming guard
---

> Personal site note: The views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. Part 2 of my
> [home lab series](/posts/home-lab-overview/). Model names and speeds are from
> my own notes at the time of writing.
{: .prompt-info }

My desktop has a 16 GB GPU, and I use it for both local models and games.
I also shut the PC down when I am done. The hub stays on, but it takes much
longer to answer a prompt with anything larger than a small model.

So the routing rule is simple to say and took a few tries to get right:

1. For text requests, try the GPU PC first when it is on and no game is running.
2. If the PC is unavailable, use the hub. For image requests, try the hub first.
3. When a game starts, get off the GPU immediately, and make every caller fail
   over without waiting on a timeout.
4. After the game ends and the cooldown expires, resume GPU routing automatically.

## The models

| Host | Small and image prompts | Big or reasoning prompts |
| ---- | ----------------------- | ------------------------ |
| GPU PC (6 cores, 12 threads, 32 GB RAM, 16 GB GPU memory) | `qwen3.5:9b` | `gpt-oss:20b` |
| Always-on hub (10 cores, 16 GB RAM, fallback) | `qwen3.5:9b` | `qwen3.5:9b` |

I measured each model on the PC with an 8K context window and the model fully loaded on the GPU:

| Model | VRAM used | Generation | Cold load |
| ----- | --------- | ---------- | --------- |
| `qwen3.5:9b` | about 8.2 of 16.3 GB | about 119 tokens/s | about 9 s |
| `gpt-oss:20b` | about 14.1 of 16.3 GB | 163 to 168 tokens/s | about 15 s |

Two Ollama settings on the PC matter more than the rest:

- **`OLLAMA_MAX_LOADED_MODELS=1`.** Only one model fits comfortably next to a
  desktop, so switching between the small and big model costs a cold load. I
  would rather pay 9 to 15 seconds now and then than spill to system RAM.
- **`OLLAMA_KV_CACHE_TYPE=q8_0` with flash attention on.** That halves KV cache
  VRAM. Generation speed on both models did not change in my tests, and I
  checked the answers.

`OLLAMA_KEEP_ALIVE=2m` frees VRAM two minutes after the last request, which
matters when the same card is about to run a game.

## Two front doors, one routing policy

Requests come in two ways, and both follow the same order.

**Open WebUI "Auto."** A custom pipe function shows up as a model named Auto. It
classifies the prompt, picks a chain, health-checks each host in order, and
streams from the first one that answers. The reply starts with a line that says
which model and host answered, and whether it was a fallback.

**n8n "ask any model."** A webhook workflow for scripts and other automations.
It is built as a host-chain loop: pick a route, select a host, check it, ask
it, and advance to the next host on failure. The response includes the route,
the host that answered, whether it was a fallback, a list of hosts that failed
and why, and the elapsed seconds.

```mermaid
flowchart TD
  REQ[Request] --> CLS{Small, big,<br/>or image?}
  CLS -- small --> W1[GPU PC qwen3.5:9b]
  CLS -- big --> W2[GPU PC gpt-oss:20b]
  CLS -- image --> M3[Hub qwen3.5:9b]
  W1 -- down or gaming --> M1[Hub qwen3.5:9b]
  W2 -- down or gaming --> M2[Hub qwen3.5:9b]
  M3 -- down --> W3[GPU PC qwen3.5:9b]
```

Images go to the hub first because `gpt-oss` is not used for images and both
`qwen` hosts handle vision.

### Classifying without burning a model call

In Open WebUI, the default classifier uses a few rules. A prompt is "big" if it
has a code fence or indented code, looks like source code, is long (2,500
characters, 400 words, or 4,000 characters of total context), or contains
phrases like "step by step," "stack trace," "refactor," or "design a system."
Everything else is "small." An optional LLM classifier on the hub exists, but
its timeout defaults to zero, which turns it off.

The n8n router does call a classifier model on the hub, but only when the
caller did not name a route. Scripts that already know what they want pass
`model: small`, `model: big`, or a specific host, and skip it.

### Health checks that cost almost nothing

Each candidate gets a short check against `/api/version`, then `/api/tags`.
The PC gets a 1-second budget in Open WebUI and 2 seconds in n8n. Other hosts
get 3 seconds. When the PC is off or running a game, the request moves on after about 1 to 2 seconds.

A host that passes the health check can still fail mid-request. The Auto pipe
waits up to 45 seconds for the first token, then retries the same request on
the next healthy host in the chain.

## The gaming guard

The guard is a PowerShell script that runs in my user session on the PC. It
polls every 8 seconds and uses negligible CPU. It decides "a game is running"
in three ways:

1. A process is running from a known game library folder (Steam, Xbox, Epic,
   GOG, and the other launchers I use), excluding the launchers themselves.
2. Something is in exclusive fullscreen Direct3D.
3. A process that is not a browser, overlay, launcher, or Ollama is using more
   than 40% of the GPU 3D engine.

When it sees a game, it:

1. Asks Ollama to unload every loaded model (`keep_alive: 0`), so VRAM is freed
   right away.
2. Stops the boot-time Ollama task and the Ollama processes, so nothing can
   reload a model mid-game.
3. Pauses the Immich machine-learning service with a flag file and stops its
   process (more on that in part 3).
4. Publishes `gaming: true` in a small status JSON, both as a file and from a
   tiny local HTTP status endpoint.

After the game exits, the guard waits 45 seconds before restarting Ollama and
Immich ML. That keeps the services paused while I switch games. A stale pause flag is cleared whenever
the guard is idle. I can simulate a game starting and stopping to test failover.

## The gate: fail fast with a 503

Stopping Ollama on the PC is not enough on its own. A caller that tries to
connect to a stopped service waits for a timeout, and a caller that reaches a
busy PC at the wrong moment might still send work to the GPU.

So on the hub, everything reaches the PC through a small local gate instead of
going straight to the PC's address. The gate:

- Polls the guard's status every 2 seconds, with a short HTTP timeout and an
  SSH fallback that reads the status file.
- Forwards requests to the PC's Ollama only when the PC is not gaming.
- Returns **HTTP 503 immediately** while a game is running, during the
  cooldown after a game, or when a Home Assistant override switch is on.
- Serves its own status JSON for Home Assistant, which is how the gaming state
  shows up on the lab dashboard.

The 503 is the point. Both routers treat it as "host down" and move to the hub
right away.

The gate also solves a problem for n8n. On the hub, `launchd` starts n8n as a
Node process, and the host’s local network privacy settings blocked that process
from opening LAN connections. A forward that listens on localhost sidesteps that,
and the gate took over that job.

### Home Assistant Assist gets its own failover proxy

Home Assistant's local Assist talks to one Ollama URL. For that, a small proxy
on the hub forwards each HTTP request to the PC through the gate, and if no
valid HTTP response comes back, retries the same request on the hub's Ollama.

The detail that matters: the proxy waits up to 120 seconds for response
headers before failing over. A PC that is up but loading a model can take a
while to send headers, and failing over in the middle of a model load just
means two machines doing the same work.

## Path A vs Path B

**Path A: health checks in each client.** Every router checks the PC itself and
moves on when it does not answer. Simple, no extra component, and it handles
"PC off" perfectly.

**Path B: a central gate that knows about gaming.** One component on the hub
knows the PC's real state and answers 503 when the GPU is spoken for.

I run both. Client-side health checks handle the off and crashed cases. The
gate handles the case client checks cannot see: the PC is up, Ollama might even
answer, but I do not want anything on the GPU right now. If you only have one
GPU and you also play games on it, you want Path B.

## Did it work?

From my notes, with a forced "fake game":

- Ollama stopped within one guard check.
- n8n `model: windows` answered through the hub fallback in about 10 seconds.
- The Open WebUI Auto health check on the PC failed in about 2 seconds and
  moved on.
- After I turned off forced gaming mode and the 45-second cooldown elapsed,
  Ollama and Immich ML restarted. The PC passed its health check again.

## One bug worth knowing about

Open WebUI put a hidden tool call in the chat history with its arguments as the
JSON string `"{}"`. Ollama requires tool call arguments to be an object, and
returned HTTP 400 ("Value looks like object, but can't find closing '}'
symbol"). The fix in the Auto pipe was to convert history tool calls to
Ollama's form (name plus object arguments) before sending. The n8n router only
forwards prompt and system text, so it never hit this.

## SA takeaway

A failover design is only as good as its slowest failure. "Off" is easy: the
health check fails fast. "Busy with something more important" is the hard case,
because the node still looks alive. Give that state an explicit signal and make
the router honor it. On a cluster that is a readiness gate or a taint. At home
it is a 503 from a small gate whenever a game is running.

Next: [part 3, Immich with GPU machine learning and a storage watch](/posts/immich-gpu-ml-failover-storage-watch/).

## Related posts

- [Home lab series overview](/posts/home-lab-overview/)
- [Part 1: Always-on hub, NAS, and a GPU PC](/posts/home-lab-always-on-gpu-on-demand/)
- [What I'd Let an AI Agent Touch on OpenShift 5](/posts/openshift-5-lightspeed-agent-access/)
