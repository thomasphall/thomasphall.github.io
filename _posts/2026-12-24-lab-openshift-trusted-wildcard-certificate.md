---
title: "Your Lab Cluster Is Private. Its Certificate Doesn't Have to Be Self-Signed"
description: >-
  Give the routes on a LAN-only single-node OpenShift cluster a publicly
  trusted wildcard certificate with cert-manager and a DNS-01 challenge,
  without exposing the cluster to the internet.
categories: [Homelab, OpenShift]
tags: [homelab, openshift, single-node-openshift, tls, cert-manager, dns]
date: 2026-12-24 00:00:00 -0600
permalink: /posts/lab-openshift-trusted-wildcard-certificate/
short: false
social_title: |-
  Private cluster,
  trusted certificate
social_label: Homelab
social_subtitle: Single-node OpenShift · cert-manager · DNS-01
---

> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. This is a personal home lab, not
> a reference architecture. I have stripped hostnames, addresses, accounts, and
> anything that maps my house. The domain `lab.example.com` stands in for mine.
{: .prompt-info }

The install finished. The node was Ready, every cluster operator was available, and the console loaded. It also greeted me with a certificate warning, because a fresh OpenShift cluster serves its routes with a certificate signed by its own ingress CA.

I wanted the browser to verify the console's identity every time I connected. Using `curl -k` would skip the very check I needed to test.

My cluster is a single-node OpenShift install on a small server (6 cores / 12 threads, 32 GB RAM). It is reachable only on the home network and over the VPN. I wanted a certificate that browsers trust anyway, renewed without me, and **no inbound connection from the internet**.

## Why DNS-01, not HTTP-01

I wanted one certificate for `*.apps.sno.lab.example.com`. Let's Encrypt [can't issue a wildcard certificate through HTTP-01](https://letsencrypt.org/docs/challenge-types/). With DNS-01, cert-manager publishes a TXT record in public DNS. Let's Encrypt checks that record, and my cluster stays reachable only over the LAN and VPN.

## DNS first, or the certificate won't help

This is the failure that cost me the most time, and it had nothing to do with certificates.

My public DNS zone already had a wildcard `*.example.com` record pointing at the always-on hub. Until I added specific records for the cluster, a browser using public DNS (including secure DNS) resolved `console-openshift-console.apps.sno.lab.example.com` to the hub, not the cluster. The hub's reverse proxy had no certificate for that name, and the browser showed `ERR_SSL_PROTOCOL_ERROR`. It looks like a TLS problem. It is a DNS problem.

The local DNS resolver on the LAN had the right answers, so the same URL worked from one client and failed from another. **Check DNS from more than one resolver before you debug TLS.**

```bash
dig +short console-openshift-console.apps.sno.lab.example.com @<local-resolver>
dig +short console-openshift-console.apps.sno.lab.example.com @1.1.1.1
```

In my lab, both resolvers should return the cluster's ingress address. If you use split DNS, the public answer can differ. Check which resolver the browser actually uses and make sure it points LAN and VPN clients to the router. For DNS-01, the public lookup that matters is the challenge TXT record.

There was a second DNS wrinkle during install. The Assisted Installer checks that `*.apps` resolves, and the public wildcard satisfied the lookup with the wrong address. I made the local resolver authoritative for the cluster's subdomain (`local=/sno.lab.example.com/`) so the check saw the cluster.

## Install cert-manager and issue the wildcard certificate

Replace the example names and domain with your own.

### 1. Apply the Namespace, OperatorGroup, and Subscription

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: cert-manager-operator
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: cert-manager-operator
  namespace: cert-manager-operator
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: openshift-cert-manager-operator
  namespace: cert-manager-operator
spec:
  channel: stable-v1
  installPlanApproval: Manual
  name: openshift-cert-manager-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace
```

This example uses `installPlanApproval: Manual`, so [review and approve the InstallPlan](https://olm.operatorframework.io/docs/concepts/crds/subscription/). Wait for the Operator and cert-manager components to be ready.

### 2. Create the DNS token Secret outside Git

For the [Cloudflare example](https://cert-manager.io/docs/configuration/acme/dns01/cloudflare/), grant the token `Zone - DNS - Edit` and `Zone - Zone - Read` permissions for the target zone.

```bash
oc create secret generic dns-api-token-secret -n cert-manager \
  --from-literal=api-token="$(cat /path/to/token-file)"
```

### 3. Apply the ClusterIssuer and Certificate

```yaml
# ClusterIssuer: ACME production, DNS-01, limited to one zone
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: admin@example.com
    privateKeySecretRef:
      name: letsencrypt-prod-account-key
    solvers:
      - dns01:
          # Use the solver block for your DNS provider
          # (Cloudflare, Route 53, and others are supported).
          cloudflare:
            apiTokenSecretRef:
              name: dns-api-token-secret
              key: api-token
        selector:
          dnsZones:
            - example.com
---
# Certificate: the wildcard for the apps domain, stored in openshift-ingress
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: apps-wildcard-tls
  namespace: openshift-ingress
spec:
  secretName: apps-wildcard-tls
  issuerRef:
    name: letsencrypt-prod
    kind: ClusterIssuer
  dnsNames:
    - "*.apps.sno.lab.example.com"
```

Wait for the Certificate to become ready before changing ingress.

```bash
oc wait certificate/apps-wildcard-tls -n openshift-ingress --for=condition=Ready --timeout=10m
```

If the wait times out, inspect the `Order` and `Challenge` resources in `openshift-ingress` before continuing. Check the token's permissions and confirm the solver selector matches the domain.

### 4. Update the default IngressController

Once the Certificate is ready, configure the default IngressController to use the new Secret. Then verify the route from a client.

```yaml
apiVersion: operator.openshift.io/v1
kind: IngressController
metadata:
  name: default
  namespace: openshift-ingress-operator
spec:
  defaultCertificate:
    name: apps-wildcard-tls
```

## Verify like a client, not like an admin

`curl -k` proves nothing here. Drop the `-k`.

```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://console-openshift-console.apps.sno.lab.example.com
openssl s_client -connect console-openshift-console.apps.sno.lab.example.com:443 \
  -servername console-openshift-console.apps.sno.lab.example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

In my lab, the console and the OAuth route both returned HTTP 200 with a Let's Encrypt issuer and no `-k`. The OAuth route is passthrough, and the OAuth server picks up the router default certificate on its own. All cluster operators stayed available after the router rolled out, and the node did not reboot.

Memory is worth checking on a 32 GB single node. The cert-manager pods used roughly 66 MiB (controller), 105 MiB (cainjector) and 33 MiB (webhook), plus about 123 MiB for the operator's controller manager. That's cheap.

## Failure modes to plan for

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `ERR_SSL_PROTOCOL_ERROR` on one client, fine on another | Public DNS sends the name to a different host | Check which resolver the client uses and correct the route address there |
| Certificate stuck not Ready | DNS-01 challenge failing | Inspect `Challenge`/`Order`; check token scope and `dnsZones` selector |
| The browser warns again when the certificate expires. | Renewal never tested | Watch the Certificate's renewal time; alert before expiry |
| `oc login` still warns | API server certificate is separate | The `*.apps` wildcard does not cover `api.<cluster>`; trust the cluster CA or configure a named API certificate separately |
| Trusted certificate, but the route is now public | Someone exposed the apps domain | A trusted certificate doesn't publish anything. Keep the cluster off tunnels and port forwards unless you mean to |

One more thing from the same morning: my node load average went above 200, the API server restarted on liveness checks, and some operator pods crash looped. It looked alarming while I was waiting on the certificate, but cert-manager wasn't the cause. OpenShift Virtualization was being reinstalled at the same time, and boot image imports on a 6-core node are heavy. **On a small single node, do one heavy day-2 change at a time**, or you will debug the wrong component.

## Trust the cluster CA or use a public wildcard certificate?

**Path A: trust the cluster's own ingress CA on every client.** No external dependency, works fully offline, and it's the right answer for a disconnected site. The cost is distributing the CA to every laptop, phone, and script, and repeating that whenever the CA rotates.

**Path B: a publicly trusted wildcard via DNS-01.** Browsers that trust the issuing CA can verify the routes. Automatic renewal depends on the DNS API token and outbound access to the DNS provider and ACME server. Certificate transparency logs expose the wildcard name on this certificate. They don't enumerate every route it covers.

For a home lab or a connected edge site where people and phones come and go, I pick Path B. For a truly disconnected site, Path A is the only honest option. Either way, keep the cluster private; the certificate choice doesn't change who can reach it.

## Solutions architect takeaway

1. **Separate reachability from trust.** A private cluster can still present a publicly trusted certificate. Don't open inbound ports just to satisfy a certificate challenge.
2. **Debug DNS before TLS.** A certificate error that only some clients see is often a name resolving to the wrong place.
3. **Keep the DNS token scoped and out of Git.** It can rewrite records for your zone, which is more power than a certificate needs.
4. **The API is a different certificate.** Tell users that `oc login` may still need the cluster CA even after the console is trusted.

## Related posts

- [My Home Lab: One Always-On Hub and a GPU That Is Allowed to Sleep](/posts/home-lab-overview/)
- [How to Get Started with an OpenShift PoC](/posts/getting-started-openshift-poc/)
- [OpenShift Edge Architectures: Form Factor, Then Fleet](/posts/openshift-edge-architectures/)
