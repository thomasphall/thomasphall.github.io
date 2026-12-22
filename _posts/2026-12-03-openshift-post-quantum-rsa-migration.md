---
title: "Moving Beyond RSA on OpenShift 4.22 and 5.0"
description: >-
  Test hybrid TLS key exchange on OpenShift 4.22 and 5.0, interpret the negotiated group in OpenSSL, and plan the migration away from RSA certificates and signatures.
date: 2026-12-03 12:40:00 -0600
categories: [OpenShift, Security]
tags: [openshift, security, networking, migration, supply-chain]
permalink: /posts/openshift-post-quantum-rsa-migration/
youtube_short: "a_akg0wyCEk"
youtube_short_at: "2026-12-25T09:00:00-06:00"
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.
{: .prompt-info }

An OpenShift API server can present a certificate with an RSA public key and negotiate hybrid post-quantum key exchange in the same TLS 1.3 handshake. In a local test between an OpenSSL client and server, the client reported an RSA-PSS handshake signature and the hybrid group `X25519MLKEM768`. The signature proved that the server held the private key for its certificate. The group identified how the two endpoints established the shared secret used to derive session keys. [TLS 1.3 server authentication](https://www.rfc-editor.org/rfc/rfc9846.html#section-4.5.2) · [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html)

That distinction changes how I would plan the migration. Start with the paths carrying data that must stay confidential for years. Then work through the certificate authorities, signers, and validators that your clusters and delivery pipelines depend on.

## Why RSA is on the way out

A sufficiently capable quantum computer could break RSA and widely deployed elliptic-curve public-key algorithms. Switching a TLS server from RSA to ECDSA still leaves its handshake signature vulnerable. The immediate confidentiality concern is **harvest now, decrypt later**. Someone could record a TLS session that relies on classical elliptic-curve key exchange today and recover its secrets years later. The risk is greatest for data that will still be sensitive then. [NIST IR 8547](https://csrc.nist.gov/pubs/ir/8547/final)

NIST finalized IR 8547 in October 2026. Its general schedule calls for deprecating quantum-vulnerable public-key algorithms after 2030 and disallowing their use under NIST standards and guidelines after 2035. U.S. federal agencies face earlier deadlines for high-value assets and high-impact systems covered by Executive Order 14412. They must migrate key establishment by December 31, 2030, and digital signatures by December 31, 2031. [NIST transition schedule, section 4](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf#page=20) · [Executive Order 14412, section 4](https://www.whitehouse.gov/wp-content/uploads/2026/06/eo-14412.pdf#page=2)

FIPS 203 standardizes **ML-KEM** for establishing shared secrets. FIPS 204 and 205 standardize two digital signature schemes, **ML-DSA** and **SLH-DSA**, respectively. [NIST post-quantum standards](https://csrc.nist.gov/News/2024/postquantum-cryptography-fips-approved)

## What OpenShift 4.22 already supports

Red Hat documents hybrid ML-KEM key exchange for supported OpenShift 4.22 core components when their TLS settings permit it. A compatible client and server can negotiate `X25519MLKEM768` over TLS 1.3. That group combines traditional X25519 key agreement with ML-KEM-768. The default `Intermediate` TLS profile also permits TLS 1.2, and even a TLS 1.3 session can negotiate a classical group. Check what the endpoints actually select. For FIPS environments, verify the component, cryptographic module, and negotiated group against your applicable requirements. [OpenShift 4.22 release notes](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/release_notes/ocp-4-22-release-notes#about-pqc-compliance_release-notes) · [OpenShift TLS profiles](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/security_and_compliance/tls-security-profiles) · [Red Hat’s post-quantum update](https://www.redhat.com/en/blog/road-to-quantum-safe-cryptography-red-hat-openshift) · [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html)

## What changes in OpenShift 5.0

OpenShift 5.0 extends hybrid key exchange to all Go-based TLS servers in the platform. Red Hat documents `X25519MLKEM768` as enabled by default in the predefined `Old`, `Intermediate`, and `Modern` TLS profiles. A compatible client can negotiate it over TLS 1.3 without a profile change. Components running in FIPS mode ignore this particular group, so check the actual negotiated group and validated cryptographic module for each FIPS path. [OpenShift 5.0 release notes, Security](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes#ocp-release-notes-security_release-notes)

If your 4.22 cluster runs Red Hat Enterprise Linux CoreOS (RHCOS) 9, an in-place update to OpenShift 5.0 keeps it on RHCOS 9. A fresh 5.0 installation defaults to RHCOS 10.2. The OS distinction matters when a component relies on system cryptographic libraries. If you operate both types of cluster, run the same handshake checks against each. Record the OpenShift version, node OS, component that terminates TLS, and negotiated group. Repeat after a separate RHCOS update. [What’s new in OpenShift 5](https://www.redhat.com/en/blog/announcing-red-hat-openshift-5) · [OpenShift 5.0 release notes](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes)

## Find where TLS terminates

For an application route, check `spec.tls.termination` to see which component negotiates TLS with the client.

| Traffic path | What to verify |
| --- | --- |
| API endpoint | Test the API hostname on port 6443. In Red Hat’s user-provisioned topology, the Layer 4 load balancer passes TCP through to the API server, so this tests the API server’s handshake. |
| Edge route | The router terminates client TLS and forwards HTTP to the application. Test the client-facing connection. |
| Re-encrypt route | The router terminates client TLS and opens a separate TLS connection to the backend. Verify both legs independently. |
| Passthrough route | The application terminates TLS. Test the workload’s TLS stack through the route. |

If an external gateway terminates client TLS, test its public endpoint and check whether it opens a second TLS connection upstream. Service mesh mutual TLS (mTLS), workload egress, and direct service-to-service traffic also need their own checks. [API load-balancing requirements](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html-single/installing_on_any_platform/index#installation-load-balancing-user-infra_installing-platform-agnostic) · [OpenShift route termination](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/ingress_and_load_balancing/routes)

## Test the handshake

From a client with OpenSSL 3.5 or newer and hybrid-group support, test an API endpoint you operate. Set `host` to the API hostname and replace `./cluster-ca.pem` with the CA bundle that validates its serving certificate. If your OpenSSL installation already trusts the issuer, omit `-CAfile ./cluster-ca.pem`. For an application route, use its hostname, port 443, and the appropriate trust store. [OpenSSL s_client reference](https://docs.openssl.org/3.5/man1/openssl-s_client/)

```bash
host=api.cluster.example.com

openssl s_client -connect "${host}:6443" -servername "$host" \
  -verify_hostname "$host" -verify_return_error -CAfile ./cluster-ca.pem \
  -brief </dev/null
```

In the local test, OpenSSL 3.5.9 reported these four results.

```text
Protocol version: TLSv1.3
Signature type: rsa_pss_rsae_sha256
Verification: OK
Negotiated TLS1.3 group: X25519MLKEM768
```

`Verification: OK` means the certificate passed the trust and hostname checks above. Read the group separately. If you see `Peer Temp Key: X25519`, that connection used classical key exchange. To test whether an endpoint can negotiate the hybrid group, rerun the command with `-tls1_3 -groups X25519MLKEM768`. A successful handshake with those options proves the endpoint supports that combination.

The first command shows what this OpenSSL client negotiates with its usual protocol and group settings. To establish what your applications use, check connections made by their own TLS runtimes and configurations, including those on CI runners and older automation clients.

## Plan the certificate and signing migration separately

Moving authentication and artifact signing beyond RSA requires support throughout each signing and verification chain. Start with API and ingress certificate chains, admission webhooks, operators, and service mesh identities. Include signers for service account and identity provider tokens, along with the tools that sign and verify container images or release artifacts. For each, record the issuer, algorithm, relying parties, rotation owner, and rollback path. Red Hat describes platform-wide adoption of ML-DSA as ongoing work. Check support for each component before changing its certificates or signing keys. [Red Hat’s post-quantum update](https://www.redhat.com/en/blog/road-to-quantum-safe-cryptography-red-hat-openshift)

OpenShift 5.0 also introduces the `PKI` custom resource as a Technology Preview for configuring the algorithms, key sizes, and curves of internally generated platform certificates. The 5.0 API offers two key algorithms, RSA and ECDSA. When you change the configuration, participating operators automatically reissue certificates that no longer meet the new settings. Use the preview to rehearse rotation in a test cluster. [OpenShift 5.0 release notes, Security](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes#ocp-release-notes-security_release-notes) · [OpenShift 5.0 PKI API definition](https://github.com/openshift/api/blob/7a9ff1ebb38fe6f6ff2d244b81b4c428a7949dc0/config/v1alpha1/types_pki.go#L171-L182)

## The solutions architect takeaway

I’d start with one cluster and one application that handles long-lived sensitive data. For a 4.22-to-5.0 rollout, capture a baseline before the update and repeat the same tests afterward. Map each TLS connection, test it from the clients that use it, and record the negotiated groups. If you plan to require TLS 1.3, first test older clients and confirm which settings the API server, ingress controller, and kubelet support on your release. In parallel, rehearse a certificate rotation in staging and identify every client that has to trust or validate the replacement. The handshake checks show which connections negotiated hybrid key exchange during the test. The rotation exercise tells you which issuers and clients still depend on RSA. [OpenShift TLS profiles](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/security_and_compliance/tls-security-profiles)

## Related posts

- [RHCOS 10 on OpenShift 4.22: What Changes](/posts/rhcos-10-openshift/)
- [OpenShift 5 AI with GPU Slices, Agent Sandbox and MCP](/posts/openshift-5-gpu-dra-mig-agent-sandbox-mcp-gateway/)

## Further reading

- [NIST IR 8547 and the transition timeline](https://csrc.nist.gov/pubs/ir/8547/final)
- [OpenShift 5.0 release notes](https://docs.redhat.com/en/documentation/openshift_container_platform/5.0/html/release_notes/ocp-5-0-release-notes)
- [IETF RFC 10024 on hybrid TLS 1.3 key agreement](https://www.rfc-editor.org/rfc/rfc10024.html)
