---
title: "OpenShift 5 AI with GPU Slices, Agent Sandbox and MCP"
description: >-
  Compare DRA claims and fixed MIG profiles in YAML, threat-model a VM-isolated agent, and enforce a tool allowlist at the MCP gateway on an OpenShift 5 lab.
date: 2026-12-02 07:00:00 -0600
categories: [OpenShift, Security]
tags: [openshift, security, dra, gpu, agent-sandbox, mcp]
permalink: /posts/openshift-5-gpu-dra-mig-agent-sandbox-mcp-gateway/
youtube_short: "0skJqgEKNEk"
youtube_short_at: "2026-12-26T09:00:00-06:00"
---

> Personal site note. These views are my own and do not necessarily represent Red Hat.

Suppose a team wants to run a small inference service and give an agent somewhere to execute code it generates. I’d expect to review three separate controls in that design. The scheduler decides which GPU device the inference pod gets. The sandbox decides where untrusted code executes. The MCP gateway decides which tool calls can cross into another service.

In my November 25 post, I looked at which OpenShift operations I’d give an agent and where I’d require approval. Here I’m following the request through the platform, including what I’d put in the gateway policy and how I’d check that it holds. [November 25 post][previous]

## One GPU slice, two ways to request it

Dynamic Resource Allocation (DRA) gives Kubernetes a claim-based API for allocating devices. NVIDIA Multi-Instance GPU (MIG) partitions compatible hardware into instances with dedicated compute and memory resources. A DRA claim can target a MIG instance. The two paths below ask for the same `1g.10gb` profile on an H100 80 GB example. They use separate lab installations. NVIDIA’s OpenShift GPU Operator workflow uses a `GPUCluster` for DRA or a `ClusterPolicy` for the device plugin and supports one of those resources per cluster. Check the exact Operator, driver, hardware and OpenShift versions before picking a path. [Red Hat’s OpenShift 5 H100 walkthrough][h100] · [NVIDIA’s OpenShift DRA setup][ocp-dra]

### Path A — DRA claim for a MIG slice

Set up the NVIDIA DRA driver and preconfigure MIG on the node for this static example. Confirm that the driver exposes `mig.nvidia.com` and a `ResourceSlice` with the matching profile. The template creates a claim for each pod that references it. Put the template and pod in the same namespace. Substitute an approved CUDA image that works with your driver and OpenShift security policy. [NVIDIA DRA MIG guide][dra-mig]

```yaml
apiVersion: resource.k8s.io/v1
kind: ResourceClaimTemplate
metadata:
  name: h100-small-slice
  namespace: ai-lab
spec:
  spec:
    devices:
      requests:
        - name: h100
          exactly:
            deviceClassName: mig.nvidia.com
            count: 1
            selectors:
              - cel:
                  expression: >-
                    device.attributes['gpu.nvidia.com'].profile == '1g.10gb'
---
apiVersion: v1
kind: Pod
metadata:
  name: dra-slice-check
  namespace: ai-lab
spec:
  restartPolicy: Never
  resourceClaims:
    - name: slice
      resourceClaimTemplateName: h100-small-slice
  containers:
    - name: probe
      image: registry.example.com/ai/cuda-probe:lab
      command: ["nvidia-smi", "-L"]
      resources:
        claims:
          - name: slice
```

Check `oc get deviceclass mig.nvidia.com`, `oc get resourceslices -o yaml`, and `oc -n ai-lab get resourceclaims`. If the pod stays pending, inspect its events and the claim’s allocation status. The profile predicate matches any compatible device advertising that profile. Add a device-model selector based on actual `ResourceSlice` attributes if the workload requires H100 specifically. NVIDIA’s upstream driver also documents dynamic creation and teardown of MIG slices. Its `DynamicMIG` feature gate is alpha and off by default, so verify its availability and support separately. [NVIDIA DRA MIG guide][dra-mig]

### Path B — Preconfigured MIG profile with the NVIDIA device plugin

Merge these fields into the existing GPU Operator `ClusterPolicy` and the selected H100 nodes through their owning configuration. Use `all-1g.10gb` if that named layout exists for your Operator and hardware.

```yaml
# ClusterPolicy fragment
spec:
  mig:
    strategy: mixed
---
# Node label fragment
metadata:
  labels:
    nvidia.com/mig.config: all-1g.10gb
```

MIG Manager applies the layout. It can terminate GPU pods during reconfiguration, so schedule the change around running workloads. Wait for `nvidia.com/mig.config.state=success` and check node allocatable resources for `nvidia.com/mig-1g.10gb` before deploying the pod. [NVIDIA GPU Operator MIG guide][gpu-mig]

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: plugin-slice-check
  namespace: ai-lab
spec:
  restartPolicy: Never
  containers:
    - name: probe
      image: registry.example.com/ai/cuda-probe:lab
      command: ["nvidia-smi", "-L"]
      resources:
        limits:
          nvidia.com/mig-1g.10gb: 1
```

On either path, read the pod logs to confirm the assigned MIG profile. I’d use the device-plugin path if the fleet already standardizes on fixed profiles and the workloads use extended-resource limits. I’d evaluate DRA where teams need claim lifecycle and richer device selection. I’d benchmark throughput and tail latency on the same slice size before attributing any difference to the allocation path.

## Threat-model the VM-isolated agent

Assume the agent can be tricked by text in a ticket or tool result and can execute arbitrary code in its own sandbox. The assets I want to protect are other tenants’ workloads, cluster credentials, private data, and the availability of shared services. Red Hat build of Agent Sandbox is Technology Preview. VM isolation comes from selecting a supported Kata runtime class in the sandbox pod specification. Check the actual runtime and platform compatibility when provisioning. [Agent Sandbox compatibility][sandbox] · [Sandbox router configuration][router]

| Boundary | What can go wrong | Control and lab check |
| --- | --- | --- |
| Guest to host or other tenants | Untrusted code reaches sensitive host interfaces or devices. | Require the approved Kata runtime through admission. Restrict privilege, host mounts and device access. Confirm the admitted sandbox uses Kata and inventory its mounts and devices. |
| Guest to cluster API and network | Code uses a mounted token or opens an outbound connection carrying private data. | Disable service-account token automount for sandboxes that don’t need it. Default-deny egress and allow the destinations the job requires. Confirm a sandbox can reach the approved MCP gateway and can’t reach a controlled test endpoint outside the allowlist. Verify enforcement on the chosen Kata networking path. |
| Caller to sandbox router | A caller is routed into another tenant’s session. | Require authentication and authorize the requested sandbox against its owner. Test with two lab identities and confirm that each can reach only its own session. |
| Session to next session | A retained volume or reused warm sandbox carries data into a later job. | Scope storage to the job or tenant and define cleanup and reuse rules. Write a harmless marker in one session and check that a different tenant’s fresh session can’t read it. |
| Agent to shared capacity | A job exhausts sandbox slots or floods a backend. | Cap concurrency, runtime and resources. Rate-limit at the gateway and confirm that hitting the limit leaves capacity for another tenant. |

Keeping GPU-backed model serving in a separate workload is where I’d start. Then the sandbox needs an authenticated route to inference, and its template can leave GPU devices out. A Kata boundary contains execution. A tool response still crosses back into the agent as untrusted data.

## Configure the MCP gateway to deny by default

Here’s a lab policy for **Red Hat Connectivity Link 1.4**, using its Technology Preview MCP gateway. The public `mcp` listener authenticates clients. The internal `mcps` listener enforces tool authorization. This example assumes the public authentication policy, a Gateway named `agent-mcp`, and a backend registered as `tools/diagnostics` are already in place. Give the authorized Keycloak client identity a `read-status` client role under `resource_access["tools/diagnostics"].roles`. Use the deployed issuer and configure the expected token audience in your authentication setup. Treat the MCP gateway and the OpenShift MCP server as components with their own support status and authorization settings. [Connectivity Link installation][rhcl] · [MCP authentication][authn] · [MCP authorization][authz]

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: sandbox-tool-allowlist
  namespace: mcp-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: agent-mcp
    sectionName: mcps
  rules:
    authentication:
      agent-issuer:
        jwt:
          issuerUrl: https://sso.example.com/realms/agents
    authorization:
      status-reader:
        patternMatching:
          patterns:
            - predicate: >-
                'x-mcp-servername' in request.headers &&
                request.headers['x-mcp-servername'] == 'tools/diagnostics' &&
                'x-mcp-toolname' in request.headers &&
                request.headers['x-mcp-toolname'] == 'get_status' &&
                has(auth.identity.resource_access) &&
                'tools/diagnostics' in auth.identity.resource_access &&
                has(auth.identity.resource_access['tools/diagnostics'].roles) &&
                'read-status' in auth.identity.resource_access['tools/diagnostics'].roles
```

The authorization rule is unconditional on that listener and grants only the specified server and tool with the right role. This example covers call enforcement. If the client’s tool catalog should also hide unauthorized capabilities, configure Connectivity Link’s signed capability filtering separately. Keep the upstream MCP server private, restrict direct access from sandbox workloads, and enforce the backend’s own identity and permissions. Authorization at the gateway applies to traffic that goes through it. [MCP authorization][authz] · [Signed capability filtering][catalog]

For content inspection, OpenShift AI Self-Managed 3.5 documents a separate Technology Preview integration. Reference the `MCPGatewayExtension` by name and namespace in `NemoGuardrails.spec.template.pod.mcpGateway` and load the rail configuration through `spec.nemoConfigs`. Follow the guide for Service Mesh and the BBR plugin prerequisites. Configure rails for sensitive data and untrusted content, then test representative requests and responses as well as streaming behavior and a guardrail outage. The allowlist above only evaluates identity and tool selection. [OpenShift AI guardrails configuration][rails]

I’d call this ready for a lab demo when the same client can make an allowed call, gets denied for a different tool or missing role, and can’t reach the upstream directly. Check the `AuthPolicy` reports `Enforced=True`, then verify the behavior with real requests. Include expired and wrong-audience tokens, an untrusted tool response with a synthetic sensitive-data marker, and a gateway policy change that revokes the permitted call. Log caller identity, tool, decision and a correlation ID so the denial is traceable without storing raw prompts or tool output by default.

## Related posts

- [What I'd Let an AI Agent Touch on OpenShift 5](/posts/openshift-5-lightspeed-agent-access/)
- [OpenShift 5.0: The Platform Features That Matter](/posts/openshift-5-features-that-matter/)

## Further reading

[NVIDIA DRA MIG guide][dra-mig] · [Agent Sandbox compatibility][sandbox] · [Connectivity Link authorization][authz] · [OpenShift AI guardrails configuration][rails]

[previous]: /posts/openshift-5-lightspeed-agent-access/
[h100]: https://developers.redhat.com/articles/2026/11/13/day-life-nvidia-h100-red-hat-openshift-5
[ocp-dra]: https://docs.nvidia.com/datacenter/cloud-native/openshift/latest/dra-gpu-ocp.html
[dra-mig]: https://dra-driver-nvidia-gpu.sigs.k8s.io/docs/guides/gpu-allocation/mig/
[gpu-mig]: https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html
[sandbox]: https://docs.redhat.com/en/documentation/openshift_sandboxed_containers/1.13/html/deploying_red_hat_build_of_agent_sandbox/discover-agent-sandbox_agent-sandbox
[router]: https://docs.redhat.com/en/documentation/openshift_sandboxed_containers/1.13/html/deploying_red_hat_build_of_agent_sandbox/configure-agent-sandbox-overview_agent-sandbox
[rhcl]: https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html/install_the_mcp_gateway/mcp-gateway-install
[authn]: https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html/register_mcp_servers_and_create_policies/mcp-gateway-authentication
[authz]: https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html/register_mcp_servers_and_create_policies/mcp-gateway-authorization
[catalog]: https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html-single/register_mcp_servers_and_create_policies/index
[rails]: https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/enabling_ai_safety_with_guardrails/enabling-ai-safety-with-nemo-guardrails_nemo-guardrails
