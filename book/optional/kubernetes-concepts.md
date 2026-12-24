# Optional — Kubernetes Concepts

> **You are here:** Optional → [Book index].../README.md) → **Optional · Kubernetes Concepts**
>
> **Companion chapter:** [13 — Deployment & DevOps].../13-deployment-devops.md)
>
> **Tier:** 🔵 Optional · **Time:** 8–12 hours · **Prerequisite chapters:** `13`, `14`

## What you will build

Deploy the Task API to a local Kubernetes cluster .kind or k3d): a Deployment, a Service, an Ingress, ConfigMaps and Secrets, health probes, resource requests/limits, and a rolling update you can roll back. You will read cluster state with `kubectl` and understand why a Pod is unhealthy.

By the end you will be able to:

- Explain Pods, Deployments, Services, and Ingress.
- Separate config and secrets from images.
- Set requests, limits, and probes correctly.
- Perform and roll back a rolling update.
- Diagnose CrashLoopBackOff and Pending pods.
- Know when Kubernetes is the wrong tool.

## Why it matters

Kubernetes is the default container orchestrator in many companies. You do not need to be a platform engineer, but you do need to read manifests, understand why a rollout is stuck, and deploy safely. This chapter gives you the working vocabulary without the trap of running a cluster you do not need.

> 🌍 **Real-world analogy:** a shipping port. Pods are containers, Deployments are shipping schedules, Services are dock assignments, and Ingress is the gate that routes trucks.

## New terms

| Term | Meaning |
|---|---|
| **Cluster** | The set of machines Kubernetes manages |
| **Node** | A worker machine in the cluster |
| **Pod** | One or more containers scheduled together |
| **Deployment** | Declarative replica and rollout management |
| **Service** | Stable virtual IP/DNS for pods |
| **Ingress** | HTTP routing from outside the cluster |
| **ConfigMap / Secret** | Config / sensitive config objects |
| **Probe** | Liveness, readiness, startup checks |
| **Request / limit** | Guaranteed / maximum resources |
| **HPA** | Horizontal Pod Autoscaler |
| **StatefulSet** | Workload with stable identity and storage |
| **Namespace** | Logical partition of a cluster |

## Before you start

```bash
# RUN IN: Any shell
kind create cluster --name dev
kubectl get nodes
kubectl cluster-info
```

```bash
# RUN IN: Any shell — build and load an image into kind
docker build -t task-api:dev .
kind load docker-image task-api:dev --name dev
```

> ⚠️ Without Docker and a cluster, every `kubectl` step is `NOT YET RUN`. Do not claim a deployment works until pods are `Running` and the app answers.

## Part A — 🔵 Core objects

### A.1 Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: task-api
spec:
  replicas: 2
  selector:
    matchLabels: { app: task-api }
  template:
    metadata:
      labels: { app: task-api }
    spec:
      containers:
        - name: api
          image: task-api:dev
          ports: [{ containerPort: 8000 }]
          envFrom:
            - configMapRef: { name: task-api-config }
            - secretRef: { name: task-api-secrets }
          readinessProbe:
            httpGet: { path: /readyz, port: 8000 }
            initialDelaySeconds: 5
          livenessProbe:
            httpGet: { path: /healthz, port: 8000 }
            initialDelaySeconds: 15
          resources:
            requests: { cpu: "100m", memory: "128Mi" }
            limits:   { cpu: "500m", memory: "512Mi" }
```

### A.2 Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: task-api
spec:
  selector: { app: task-api }
  ports:
    - port: 80
      targetPort: 8000
```

### A.3 Ingress

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: task-api
spec:
  rules:
    - host: tasks.local
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: task-api
                port: { number: 80 }
```

### A.4 Checkpoint

- [ ] Pods are `Running` and `Ready`.
- [ ] The Service reaches the pods; Ingress routes by host.

## Part B — 🔵 Config and secrets

```yaml
apiVersion: v1
kind: ConfigMap
metadata: { name: task-api-config }
data:
  LOG_LEVEL: info
---
apiVersion: v1
kind: Secret
metadata: { name: task-api-secrets }
type: Opaque
stringData:
  DATABASE_URL: postgresql+asyncpg://app:app@db:5432/app
```

> ⚠️ Base64 is not encryption. Use a real secret manager or sealed secrets; restrict RBAC on `get secrets`.

### B.1 Checkpoint

- [ ] The app reads config from the ConfigMap and secrets from the Secret.
- [ ] No secret is baked into the image.

## Part C — 🔵 Probes and resources

| Probe | Question | Wrong answer causes |
|---|---|---|
| Startup | Has it started? | Killed before ready |
| Readiness | Can it take traffic? | 503s / no traffic |
| Liveness | Is it deadlocked? | Restart loop |

- Readiness should check dependencies critical for serving, not every dependency .avoid cascading outages).
- A liveness probe that fails under load causes restart storms. Keep it cheap.
- Requests drive scheduling; limits cap usage. A CPU limit that is too low causes throttling.

### C.1 Checkpoint

- [ ] Causing the readiness check to fail removes the pod from the Service.
- [ ] A pod with a too-low memory limit shows `OOMKilled`.

## Part D — 🔵 Rollouts and scaling

```bash
# RUN IN: Any shell
kubectl set image deployment/task-api api=task-api:v2
kubectl rollout status deployment/task-api
kubectl rollout history deployment/task-api
kubectl rollout undo deployment/task-api
kubectl scale deployment/task-api --replicas=4
kubectl autoscale deployment/task-api --min=2 --max=10 --cpu-percent=70
```

- Rolling updates replace pods gradually; readiness gates traffic.
- Keep `maxUnavailable` low for availability, at the cost of rollout time.
- HPA needs resource requests set correctly; without them it cannot decide.

### D.1 Checkpoint

- [ ] A rollout completes with zero failed requests.
- [ ] `rollout undo` returns to the previous image.

## Part E — 🔵 Diagnosis

```bash
# RUN IN: Any shell
kubectl get pods
kubectl describe pod <pod>
kubectl logs <pod> --previous
kubectl get events --sort-by=.lastTimestamp
kubectl exec -it <pod> -- sh
```

| Symptom | Likely cause |
|---|---|
| `CrashLoopBackOff` | App exits; check logs and config |
| `ImagePullBackOff` | Wrong image/tag or registry auth |
| `Pending` | No node fits requests/limits |
| `OOMKilled` | Memory limit too low or leak |
| `0/1 Ready` | Readiness probe failing |
| `503` | No ready endpoints |

### E.1 Checkpoint

- [ ] You diagnosed one intentional misconfiguration from logs and events.

## When to use / when not to

**Use Kubernetes when:** many services, a platform team, autoscaling needs, or a company standard.

**Avoid it when:** one small service, a small team, or a PaaS/PaaS-like host already meets the need. Complexity is a cost.

## Production considerations

- Never run stateful databases here without a strong reason; prefer managed databases.
- Set PodDisruptionBudgets and resource requests.
- Use namespaces, RBAC, and network policies.
- Pin image digests, not `latest`.
- Keep manifests in Git; deliver with Helm/Kustomize.
- Monitor cluster and workload metrics.

## Security notes

- Run as non-root; read-only root filesystem where possible.
- RBAC least privilege; no cluster-admin for apps.
- Network policies to restrict pod-to-pod traffic.
- Secrets: external secret managers, encrypted etcd, tight RBAC.
- Scan images; set `securityContext`.
- Do not expose the API server publicly.

## Common errors

**1. Pods never Ready** — readiness path wrong or dependency down. `describe` + logs.
**2. CrashLoopBackOff** — bad config or missing secret. Check `logs --previous`.
**3. Rollout stuck** — new pods fail readiness. `rollout undo`; fix the probe.
**4. Pending pods** — requests exceed node capacity. Lower requests or add nodes.
**5. Secret leaked in image** — env baked at build. Use Secret/manager.
**6. HPA does nothing** — no CPU requests set. Add requests.

## Practice

### Exercise 1 — Deploy .30 min)
**Problem:** Deploy the API with 2 replicas and a Service. Acceptance: pods Running; Service reaches them.
<details><summary>Hint 1</summary> Deployment + Service with matching selectors.</details>
<details><summary>Hint 2</summary> Load the image into kind first.</details>
<details><summary>Full solution</summary> Apply A.1–A.2; `kubectl get pods,svc`; port-forward to test. Expected: 2 Running pods. Common wrong turn: selector mismatch between Deployment and Service.
</details>

### Exercise 2 — Probes .25 min)
**Problem:** Make readiness depend on `/readyz`. Acceptance: breaking readiness removes the pod from endpoints.
<details><summary>Hint 1</summary> Add a readinessProbe.</details>
<details><summary>Hint 2</summary> Return 503 from `/readyz` to test.</details>
<details><summary>Full solution</summary> Add the probe; temporarily fail it; `kubectl get endpoints`. Expected: the pod leaves endpoints. Common wrong turn: using liveness for dependency checks, causing restarts.
</details>

### Exercise 3 — Rollout and undo .25 min)
**Problem:** Roll out v2 and undo. Acceptance: history shows both revisions.
<details><summary>Hint 1</summary> `kubectl set image`.</details>
<details><summary>Hint 2</summary> `rollout undo`.</details>
<details><summary>Full solution</summary> Build v2, load, set image, watch status, then undo. Expected: revision history and a clean rollback. Common wrong turn: `latest` tag so no new rollout happens.
</details>

### Exercise 4 — Resources .25 min)
**Problem:** Set requests and prove a too-low memory limit yields `OOMKilled`. Acceptance: event recorded.
<details><summary>Hint 1</summary> Set a tiny memory limit.</details>
<details><summary>Hint 2</summary> Allocate more than the limit.</details>
<details><summary>Full solution</summary> Lower the limit; trigger allocation; `kubectl describe`. Expected: `OOMKilled`. Common wrong turn: no limits, so the pod starves neighbors instead.
</details>

### Exercise 5 — Diagnose .20 min)
**Problem:** Diagnose a `CrashLoopBackOff` from logs and events. Acceptance: a written root cause.
<details><summary>Hint 1</summary> `logs --previous`.</details>
<details><summary>Hint 2</summary> Check missing config.</details>
<details><summary>Full solution</summary> Remove a required env var; observe the crash; read the previous log. Expected: a missing-setting root cause. Common wrong turn: reading only current logs, which may be empty.
</details>

## Active recall

1. Pod vs Deployment?
2. Service vs Ingress?
3. Why not bake config into images?
4. Why is base64 not encryption?
5. Liveness vs readiness?
6. What do requests and limits do?
7. What happens at a CPU limit?
8. How does a rolling update work?
9. How do you roll back?
10. What does HPA need to scale?
11. What causes Pending?
12. What causes CrashLoopBackOff?
13. When is Kubernetes overkill?
14. Why prefer managed databases?
15. What is RBAC for?
16. What is a NetworkPolicy?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Cluster | Machines Kubernetes manages |
| 2 | Node | Worker machine |
| 3 | Pod | Smallest schedulable unit |
| 4 | Deployment | Replica and rollout manager |
| 5 | Service | Stable network endpoint |
| 6 | Ingress | External HTTP routing |
| 7 | ConfigMap | Non-secret config |
| 8 | Secret | Sensitive config object |
| 9 | Readiness probe | Can it take traffic |
| 10 | Liveness probe | Is it deadlocked |
| 11 | Request | Guaranteed resources |
| 12 | Limit | Maximum resources |
| 13 | HPA | Horizontal Pod Autoscaler |
| 14 | StatefulSet | Stable identity workload |
| 15 | Rollout | Gradual pod replacement |
| 16 | Rollback | Return to previous revision |
| 17 | Pending | No node fits |
| 18 | OOMKilled | Exceeded memory limit |
| 19 | RBAC | Access control |
| 20 | NetworkPolicy | Pod traffic rules |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Deploy and reach the service. |
| 3 | Add probes and test readiness. |
| 7 | Roll out and undo. |
| 14 | Diagnose an OOMKilled pod. |
| 30 | Add HPA and observe scaling. |
| 60 | Review when not to use Kubernetes. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [Kubernetes Docs].https://kubernetes.io/docs/home/) | Concepts and API | Medium |
| [kind].https://kind.sigs.k8s.io/) | Local clusters | Easy |
| [kubectl Cheat Sheet].https://kubernetes.io/docs/reference/kubectl/cheatsheet/) | Commands | Easy |

## Quick reference

| Need | Command |
|---|---|
| Pods | `kubectl get pods` |
| Detail | `kubectl describe pod <p>` |
| Logs | `kubectl logs <p> [--previous]` |
| Apply | `kubectl apply -f x.yaml` |
| Rollout | `kubectl rollout status deploy/x` |
| Undo | `kubectl rollout undo deploy/x` |
| Scale | `kubectl scale deploy/x --replicas=N` |
| Events | `kubectl get events --sort-by=.lastTimestamp` |

## Next

Return to the [book index].../README.md), or continue to [Microservices build].microservices-build.md).
