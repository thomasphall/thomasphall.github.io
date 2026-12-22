# Post front-matter SEO checklist

Use this when drafting or shipping a post under `_posts/`. Chirpy +
`jekyll-seo-tag` already emit titles, meta descriptions, Open Graph, and
canonicals from front matter.

## Site-level titles

Homepage and paginated indexes share Chirpy’s `layout: home`, so they would
otherwise all title as `site.title`. `_plugins/home-seo-title.rb` rewrites
them after render:

| URL        | Title                                      |
| ---------- | ------------------------------------------ |
| `/`        | `{{ site.title }} \| {{ site.tagline }}`   |
| `/pageN/`  | `Page N \| {{ site.title }}`               |

Set `title` and `tagline` in `_config.yml`. Do not put the topic into
`site.title` — that string is the suffix on every post (`Post | Thomas Hall`).

## Required front matter

- [ ] `title` — clear, query-shaped (what someone would search), not only clever.
      Keep the visible title around **55 characters** so Google does not
      truncate the useful keywords (`Post | Thomas Hall` also consumes SERP
      space).
- [ ] `description` — 1–2 sentences (**150–160 characters**) that answer the
      query; used as the meta description / OG blurb
- [ ] `date` — with timezone offset (site is `America/Chicago`). Must be in
      the past at build time; Jekyll skips future-dated posts, htmlproofer
      then fails on reciprocal links, and GitHub Pages never publishes.
- [ ] `categories` — 1–2 of `OpenShift`, `Virtualization`, `Security`,
      `Homelab`, `Automation`. Do not mint one-off pillars (`Platform`,
      `Bare Metal`, `Networking`, `Supply Chain`, `Migration`); those are tags.
- [ ] `tags` — **2–6** from the reusable set below. Do not mint a one-off tag
      unless you expect more posts on that term (product names that *are* the
      post topic are fine: `lightwell`, `tesla`, `dell-unity`). Virt posts
      always include `openshift-virtualization` and `openshift`. Add `gitops`
      when GitOps is a design recommendation, not only when it is the title.
- [ ] `permalink` — `/posts/<stable-slug>/` (do not change after publish).
      If an already-public URL must move, add a row to
      `_data/legacy-redirects.yaml` instead of editing `permalink`.

Reusable tags in use today: `openshift`, `openshift-virtualization`,
`security`, `storage`, `gitops`, `homelab`, `automation`, `synology`,
`acs`, `acm`, `supply-chain`, `networking`, `csi`, `sno`, `edge`, `secrets`,
`migration`, `vmware`, `bare-metal`, `ansible`, `windows`,
`hosted-control-planes`, `confidential-computing`, `trustee`, `lightwell`,
`pure-storage`, `dell-unity`, `blink`, `tesla`, `vsan`, `karpenter`, `rosa`.

Example:

```yaml
---
title: "External Secrets vs Secrets Store CSI on OpenShift"
description: >-
  How External Secrets Operator and the Secrets Store CSI Driver differ on
  OpenShift: sync into Kubernetes Secrets versus mount at runtime for
  platform teams.
date: 2026-08-03 08:00:00 -0500
categories: [OpenShift, Security]
tags: [openshift, security, secrets, gitops]
permalink: /posts/external-secrets-vs-secrets-store-csi/
---
```

## Strongly recommended

- [ ] Personal-site disclaimer prompt near the top when Red Hat products are discussed
- [ ] 2–3 **inline** links to related posts where the topic already appears
- [ ] `## Related posts` with 2–4 bullets using exact target `title` text and
      `/posts/<slug>/` permalinks (skip only for weakly related posts, e.g.
      the Windows client how-to; two-post clusters such as homelab may use 1)
- [ ] Reciprocal link from at least one hub/peer post in the same cluster
- [ ] Closing H2: `## The solutions architect takeaway` on decision posts, `## Wrap-up` on lab
      runbooks, `## Takeaways` on homelab
- [ ] Official docs under `## Further reading` (not `## References` or
      `### References`)
- [ ] Decision posts: one `Want help…` CTA (`prompt-tip`). Skip Windows and
      homelab. Lab runbooks may skip it.
- [ ] First mention: full product name plus short form, then the short form
      only. `Red Hat Advanced Cluster Security for Kubernetes (RHACS)` →
      `RHACS`. `Red Hat Advanced Cluster Management for Kubernetes (RHACM)` →
      `RHACM`. Do not bounce to `ACS`/`ACM` in the same post unless the
      sentence is a label, CR, SKU (`ACM for Virtualization`), or a post title.
- [ ] Single Node OpenShift (no hyphen) in titles and body.

## Optional

- [ ] Review the generated social card at full size and thumbnail size.
      Every post without `og_image:` or `image:` gets a 1200×630 card during
      the build. Use `social_title:` for a short sharing headline (newlines
      control line breaks), `social_label:` for the topic, and
      `social_subtitle:` for a short supporting line. These do not change
      the article title or permalink. See [social preview cards](social-preview-cards.md).
- [ ] `og_image: /assets/img/og/<slug>.png` — per-post 1200×630 social
      preview (LinkedIn/Twitter). Do **not** use Chirpy’s `image:` for these
      cards; `image:` is rendered as a cover photo at the top of the post.
      This overrides automatic card generation. Non-post pages fall back
      to `assets/img/og/site.png`.
- [ ] `youtube_short:` — quoted 11-character YouTube Short id. The post layout
      renders a 9:16 player (`youtube-nocookie.com/embed`) and a link to
      `https://youtube.com/shorts/<id>` at the end of the article, after the
      last section and before tags and sharing, under the heading “Watch the
      short version”. Optional `youtube_short_at:` is an ISO-8601 timestamp
      with a Central Time offset, for example `"2026-12-19T09:00:00-06:00"`.
      Before that instant the page shows a “Coming …” note and does not embed
      the video. The player mounts in the browser when the timestamp is
      reached, so a scheduled Short does not show YouTube’s private-video
      state.
- [ ] External “Further reading” for official docs (does not replace Related posts).
      When a post overlaps an OpenShift PoC topic, link the matching page on
      [openshift-ssa.github.io/openshift-poc](https://openshift-ssa.github.io/openshift-poc/home/)
      (home plus the specific install/day-2 page—not a generic dump of the
      whole nav).

## URL stability

Published post permalinks are inbound links (LinkedIn, Search Console). Never
rename `/posts/<slug>/` after the first successful deploy. Title changes are
safe; they do not affect the URL.

When an old public path would 404 (slug rename, dropped category archive), add
it to `_data/legacy-redirects.yaml`. `_plugins/legacy-redirects.rb` writes a
stub page at `from` that canonicalizes and meta-refreshes to `to`. GitHub Pages
cannot send HTTP 301, so the stub responds 200.

Keep the house-style category set; do not restore dropped categories on posts
just to preserve `/categories/<old>/` — redirect those archives instead.

## After publish

- [ ] Confirm the live URL matches `permalink`
- [ ] Confirm `og:image` points to the post's intended image. If LinkedIn
      cached an older preview, inspect the article URL in
      [Post Inspector](https://www.linkedin.com/post-inspector/) before
      composing a new LinkedIn post. Existing LinkedIn posts retain their
      original preview.
- [ ] Share with a descriptive LinkedIn blurb (title + one-sentence hook)
- [ ] If Search Console is verified, check Coverage / Performance for the URL
  after a few days

## Topic clusters (for linking)

| Cluster | Hub / peers |
| ------- | ----------- |
| Security / supply chain | Security tools stack (hub), platform supply-chain, RHACS + Virt, RHACS 5.0 RHEL VM scanning, External Secrets, Confidential AI, Lightwell, network policies, Network Observability, OVN-Kubernetes CNI, RHCOS 10 |
| Virtualization | 4.22 features, NVIDIA HGX certification, hardening, networking, hosted vs VCP, MTV offload, VDDK portal / MTV, AI agents for MTV, 32-bit VMs not wave 1, OVE vSAN-like storage, network policies, ACM fleet virt, Network Observability, OVN-Kubernetes CNI, virt-platform-autopilot vs GitOps, OADP backup is not DR, Changed Block Tracking, KubeVirt CNCF graduation, OVE vs Platform Plus, VM metrics replace vROps, vSphere translation guide, Oracle from vSphere, upgrading while VMs stay running, migration advisor rerun, migration rollback, Hyper-V cold migration, Horizon desktops on OpenShift |
| GitOps / ACM fleet | ACM fleet virt, GitOps should manage ACM, ACM 5.0 Argo CD Agent push to pull, virt-platform-autopilot vs GitOps, edge architectures, network policies GitOps split, External Secrets, getting started, OADP backup is not DR, OVE vs Platform Plus |
| ROSA / autoscaling | Karpenter vs machine pools, hosted vs VCP |
| Storage / edge | OVE vSAN-like storage, storage performance (disks/IOPS), ONTAP NFS supplemental groups, Pure NVMe/TCP, Dell Unity iSCSI, edge architectures, hardware vendor RAs, PoC boot tip, server firmware from OpenShift, OADP backup is not DR, Changed Block Tracking |
| PoC / on-prem install | Getting started with an OpenShift PoC, PoC boot tip, server firmware from OpenShift, upgrading while VMs stay running, edge architectures, hardware vendor RAs, hosted vs VCP, GitOps should manage ACM, virt-platform-autopilot vs GitOps, Network Observability, OVN-Kubernetes CNI, RHCOS 10 |
| OpenShift AI | 3.5 features, Confidential AI / Trustee, NVIDIA HGX certification (GPU VM pool vs pod pool), External Secrets (workbench existing Secrets), hosted vs VCP (HCP on virt), hardware vendor RAs (AI factory BOMs), EnMaaS inference gateway, shared KV-cache benchmark, Red Hat AI 3.6 returns agent, OpenShift AI 3.6 features |
| Homelab / automation | Blink Synology archive, Tesla Sentry Synology archive |

## Sharing a post on LinkedIn

For every LinkedIn post promoting an article, append
`?utm_source=linkedin&utm_medium=social&utm_campaign=<post-slug>` to the
article permalink. Use the last path segment as the campaign name. The
article's LinkedIn share button generates this URL automatically. Keep
internal links and the canonical permalink free of campaign parameters.
