---
title: "Moving Beyond RSA on OpenShift 4.22 and 5.0"
description: >-
  How OpenShift 4.22 and 5.0 use hybrid TLS key exchange, where to test ML-KEM, and what platform teams need to plan for RSA certificate and signature migration.
date: 2026-12-03 12:40:00 -0600
categories: [OpenShift, Security]
tags: [openshift, security, networking, migration, supply-chain]
permalink: /posts/openshift-post-quantum-rsa-migration/
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

An OpenShift API server can present an RSA certificate and still negotiate post-quantum key exchange. A local OpenSSL check reproduced that combination: the handshake reported an RSA-PSS signature and the hybrid group `X25519MLKEM768`. Those two lines answer different questions. The signature authenticates the server. The key exchange establishes the secrets that protect the session.

That distinction changes how I would plan the migration. Start with the network paths that carry data with a long confidentiality lifetime. Then work through the certificate authorities, signers, and validators that your clusters and delivery pipelines depend on.

## Why RSA is on the way out

A sufficiently capable quantum computer could break RSA and widely deployed elliptic-curve public-key algorithms. Moving an RSA certificate to ECDSA can make sense for classical cryptography, but both algorithms are in scope for the post-quantum transition. The immediate confidentiality concern is **harvest now, decrypt later**. Someone can record encrypted traffic today and keep it until they have the means to recover the session secrets. Data with a long shelf life gives them more time. [NIST IR 8547](https://csrc.nist.gov/pubs/ir/8547/final)

NIST finalized IR 8547 in October 2026. Its general schedule calls for deprecating quantum-vulnerable public-key algorithms after 2030 and disallowing their use under NIST standards and guidelines after 2035. Some systems have earlier requirements. NIST standardized **ML-KEM** in FIPS 203 for establishing shared secrets, and **ML-DSA** and **SLH-DSA** in FIPS 204 and 205 for digital signatures. [NIST transition schedule, sections 4.1–4.2](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) · [NIST post-quantum standards](https://csrc.nist.gov/News/2024/postquantum-cryptography-fips-approved)

## What OpenShift 4.22 already supports

Red Hat documents hybrid ML-KEM key exchange for supported OpenShift 4.22 core components when their TLS settings permit it. A compatible client and server can negotiate `X25519MLKEM768` over TLS 1.3. That group combines traditional X25519 key agreement with ML-KEM-768. The default `Intermediate` TLS profile also permits TLS 1.2, and even a TLS 1.3 session can negotiate a classical group. Check what the endpoints actually select. For FIPS environments, verify the component, cryptographic module, and negotiated group against your applicable requirements. [OpenShift 4.22 release notes](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/release_notes/ocp-4-22-release-notes) · [OpenShift TLS profiles](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/security_and_compliance/tls-security-profiles) · [Red Hat’s post-quantum update](https://www.redhat.com/en/blog/road-to-quantum-safe-cryptography-red-hat-openshift) · [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html)

## What changes in OpenShift 5.0

OpenShift 5.0 extends hybrid key exchange to all Go-based TLS servers in the platform. Red Hat documents `X25519MLKEM768` as enabled by default in the predefined `Old`, `Intermediate`, and `Modern` TLS profiles. A compatible client can negotiate it over TLS 1.3 without a profile change. Components running in FIPS mode ignore this particular group, so check the actual negotiated group and validated cryptographic module for each FIPS path. [OpenShift 5.0 release notes, Security](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes)

A supported in-place update from 4.22 keeps the cluster on RHCOS 9 initially. A fresh 5.0 install defaults to RHCOS 10.2. The OS distinction matters when a component relies on system cryptographic libraries. If you operate both types of cluster, run the same handshake checks against each and capture the platform version, OS, actual TLS terminator, and negotiated group. Repeat after a separate RHCOS update. [What’s new in OpenShift 5](https://www.redhat.com/en/blog/announcing-red-hat-openshift-5) · [OpenShift 5.0 release notes](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes)

## Find where TLS terminates

For applications, start by finding where TLS terminates. The route name alone tells you very little about the cryptography on the wire.

| Traffic path | What to verify |
| --- | --- |
| API endpoint | Test port 6443 through the load balancer your real clients use. If the load balancer terminates TLS, test the backend connection separately. |
| Edge route | The router terminates client TLS and forwards HTTP to the application. Test the client-facing connection. |
| Re-encrypt route | The router terminates client TLS and opens a separate TLS connection to the backend. Verify both legs independently. |
| Passthrough route | The application terminates TLS. Test the workload’s TLS stack through the route. |

An external gateway or load balancer that terminates TLS adds another connection to the inventory. Service mesh mTLS, workload egress, and direct service-to-service traffic also need their own checks. [OpenShift route termination](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/ingress_and_load_balancing/routes)

## Test the handshake

From a client with OpenSSL 3.5 or newer and hybrid-group support, point this at an API endpoint you operate. Use your cluster CA bundle if the endpoint uses a private CA. For an application route, substitute its hostname and port 443, plus the appropriate trust store. [OpenSSL s_client reference](https://docs.openssl.org/3.5/man1/openssl-s_client/)

```bash
host=api.cluster.example.com

openssl s_client -connect "${host}:6443" -servername "$host" \
  -verify_hostname "$host" -verify_return_error -CAfile ./cluster-ca.pem \
  -tls1_3 -brief </dev/null
```

Look for `Verification: OK` and `Negotiated TLS1.3 group: X25519MLKEM768`. An RSA signature can still appear in the same output. Rerun with `-groups X25519MLKEM768` if you want a test that requires that specific group. Use the normal client configuration as well, since forcing the group proves a capability while the normal connection shows what clients actually negotiate. Repeat from the networks and runtimes you depend on, including CI runners and older automation clients.

## Plan the certificate and signing migration separately

Hybrid TLS protects the key exchange for that connection. Moving authentication and artifact signing beyond RSA means updating every system that issues or verifies the new signatures. Start with API and ingress certificate chains, admission webhooks, operators and mesh identity. Include service-account and identity-provider token signers, and the tools that sign and verify container images or release artifacts. For each, record the issuer, algorithm, relying parties, rotation owner, and rollback path. Red Hat describes platform-wide adoption of ML-DSA as ongoing work. Check support for each component before changing its certificates or signing keys. [Red Hat’s post-quantum update](https://www.redhat.com/en/blog/road-to-quantum-safe-cryptography-red-hat-openshift)

OpenShift 5.0 also introduces the `PKI` custom resource as a Technology Preview for configuring the algorithms, key sizes, and curves of internally generated platform certificates. Operators can reissue certificates when the configuration changes. Treat that capability as a staging exercise for certificate rotation and use the documented algorithm support for the release. Track ML-DSA adoption separately across issuers and verifiers. [OpenShift 5.0 release notes, Security](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes)

## The solutions architect takeaway

I’d start with one cluster and one application that handles long-lived sensitive data. For a 4.22-to-5.0 rollout, capture a baseline before the update and repeat the same tests afterward. Map each TLS connection, test it from the clients that use it, and record the negotiated groups. If you plan to require TLS 1.3, first test older clients and confirm which settings the API server, ingress controller, and kubelet support on your release. In parallel, rehearse a certificate rotation in staging and identify every client that has to trust or validate the replacement. The first exercise tells you which traffic is protected against future decryption. The second tells you what it will take to retire RSA from the trust chain. [OpenShift TLS profiles](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/security_and_compliance/tls-security-profiles)

## Related posts

- [RHCOS 10 on OpenShift 4.22: What Changes](/posts/rhcos-10-openshift/)
- [OpenShift 5 AI with GPU Slices, Agent Sandbox and MCP](/posts/openshift-5-gpu-dra-mig-agent-sandbox-mcp-gateway/)

## Further reading

- [NIST IR 8547 and the transition timeline](https://csrc.nist.gov/pubs/ir/8547/final)
- [OpenShift 5.0 release notes](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes)
- [IETF RFC 10024 on hybrid TLS 1.3 key agreement](https://www.rfc-editor.org/rfc/rfc10024.html)
