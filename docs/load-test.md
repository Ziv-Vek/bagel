# Load test

The CPU and memory requests, memory limits and autoscaling settings in [`bagel-argo-configs/bagel/values-*.yaml`](https://github.com/Ziv-Vek/bagel-argo-configs/tree/main/bagel) come from these measurements, not guesses. This page shows how they were taken, the raw results, and how each value follows from them.

## Results in short

| | API (`/api/menu`) | web (`/`) |
|---|---|---|
| One pod's sustainable rate (last step that passed) | **1000 requests/s** (p95 3.7 ms) | **4000 requests/s** (p95 9.7 ms), a lower bound: k6 ran out first |
| CPU at that rate | about 765m | about 365m |
| Where it breaks | About 1380 requests/s at 1 core: one Python process. Past that, requests queue and p95 jumps to about 230 ms | Not reached. At 5800 requests/s nginx used 550m |
| Memory | 37–38 Mi, 47 Mi while saturated | 4–5 Mi |
| Normal use (1000 requests/min = 17/s for 15 min) | 23m CPU, p95 2.1 ms, no errors | 4m CPU, 3 Mi, p95 0.9 ms, no errors |

1000 requests a minute, the "normal usage" the values are sized for, is about 2% of what one API pod can serve. So replica counts come from availability, not capacity, and the HPA is a safety net for spikes far above the assumption.

## Setup

| What | How | Why |
|---|---|---|
| Load generator | [k6](https://k6.io) 2.4.0 ([`loadtest/k6.js`](../loadtest/k6.js)) as a Kubernetes Job ([`loadtest/job.yaml`](../loadtest/job.yaml)) in the `dev` namespace | It measures the pods, not the home connection, the ALB or Cloudflare. |
| Target | The app's Service (`http://bagel-api:8080/api/menu`, `http://bagel-web:8080/`) | Same reason: nothing between k6 and the pods but kube-proxy. |
| Load model | `constant-arrival-rate`: k6 starts N requests a second whatever the response time | A fixed number of looping users would slow down along with the server and hide the saturation. Here a slow server shows up as latency and as "dropped iterations" (requests k6 couldn't start on time). |
| Steps | Each rate runs 45 s, then a 15 s pause; each step is judged on its own | One run finds the breaking point. |
| Pass criteria per step | p95 under 200 ms (API) or 100 ms (web), under 1% errors, under 1% dropped iterations | Drops are the earliest sign the target can't keep up. |
| Cluster | `bagel-dev` at the time: 3 × `t3.medium` Spot (2 vCPU, 4 GiB), EKS 1.37, `unlimited` CPU credits | `unlimited` means the nodes never throttle during a test; a long run adds a few cents. |
| App | Image `sha-c668577`, one replica each, HPA off, no CPU limit | One pod's capacity is what the values need. |
| API process | FastAPI on one uvicorn process; `/api/menu` returns the menu from memory | One Python process uses at most one core (the GIL), so one pod tops out near 1000m. |
| web process | nginx serving static files, `worker_processes auto` (2 on these nodes), access log off | |
| Placement | k6 kept off the app's nodes (pod anti-affinity). Checked: k6 on `ip-10-10-33-103`, API on `ip-10-10-27-226`, web on `ip-10-10-53-54` | k6 mustn't compete for the CPU it measures. |
| CPU and memory | `kubectl top` of the app and k6 every 10 s ([`loadtest/run.sh`](../loadtest/run.sh)), read at each step's plateau | metrics-server averages over about 15 s, so the first sample in a step is low. |
| Network policy | The namespaces admit pods labelled `role: loadtest` on 8080 (dev and staging only) | The default-deny policy would block k6 otherwise. |

## Run it

From the repo root, with the dev cluster in `KUBECONFIG`:

```sh
# Ramp: each rate for 45 s
loadtest/run.sh dev api-steps api TARGET=http://bagel-api:8080/api/menu RATES=200,500,1000,1500,2000,2500,3000 STEP=45s P95_MS=200
loadtest/run.sh dev web-steps web TARGET=http://bagel-web:8080/ RATES=1000,2000,3000,4000,5000,6000 STEP=45s P95_MS=100

# Steady: 1000 requests/min for 15 min, both at once (light k6 pods, so both fit in dev's quota)
K6_CPU=100m K6_MEMORY=256Mi loadtest/run.sh dev api-steady api MODE=steady RATE=17 DURATION=15m TARGET=http://bagel-api:8080/api/menu P95_MS=200
K6_CPU=100m K6_MEMORY=256Mi loadtest/run.sh dev web-steady web MODE=steady RATE=17 DURATION=15m TARGET=http://bagel-web:8080/ P95_MS=100
```

Each run writes `loadtest/results/<job>.log` (k6's result per step) and `<job>.top.txt` (the samples). The files from the runs below are committed.

## Results

### API ramp (`api-steps`)

| Target (req/s) | Achieved | p50 | p95 | p99 | Errors | Dropped | Step | API CPU | API memory | k6 CPU |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 198.3 | 1.6 ms | 2.2 ms | 7.1 ms | 0 | 76 (0.8%) | pass | ~205m | 38 Mi | ~145m |
| 500 | 500 | 1.3 ms | 1.7 ms | 3.2 ms | 0 | 0 | pass | ~380m | 38 Mi | ~283m |
| **1000** | **1000** | 1.5 ms | **3.7 ms** | 9.4 ms | 0 | 0 | **pass** | **~765m** | 38 Mi | ~443m |
| 1500 | 1382.6 | 212 ms | 234 ms | 249 ms | 0 | 5,285 | fail | ~1015m | 47 Mi | ~543m |
| 2000 | 1360.4 | 216 ms | 242 ms | 271 ms | 0 | 28,782 | fail | ~1007m | 47 Mi | ~504m |
| 2500 | 1366.3 | 216 ms | 250 ms | 271 ms | 0 | 51,017 | fail | ~1000m | 47 Mi | ~500m |
| 3000 | 1378.1 | 215 ms | 242 ms | 266 ms | 0 | 72,988 | fail | ~1008m | 47 Mi | ~503m |

- **The ceiling is one core.** From 1500 requests/s up, the API pins at ~1000m and serves ~1370 requests/s whatever it's offered. One uvicorn process can't use a second core; more throughput means more pods, which is what the HPA adds.
- **Saturation shows as waiting, not errors.** k6 keeps at most 300 requests in flight (it logged reaching that cap); 300 ÷ 1370 per second ≈ 0.22 s, which is the ~215 ms median (Little's law). Each request didn't get slower; it waited its turn. Nothing failed, but with more clients waiting, they'd start hitting timeouts.
- An earlier run, 50 → 1000 requests/s in 8 steps, passed every step (1000 requests/s: p95 6.1 ms). It had no CPU samples, so it only confirms the numbers above ([`api-steps-first-run.log`](../loadtest/results/api-steps-first-run.log)).

### web ramp (`web-steps`)

| Target (req/s) | Achieved | p50 | p95 | p99 | Errors | Dropped | Step | nginx CPU | nginx memory | k6 CPU |
|---|---|---|---|---|---|---|---|---|---|---|
| 1000 | 983.7 | 0.5 ms | 0.8 ms | 2.5 ms | 0 | 733 (1.6%) | fail (k6 starting) | ~97m | 4 Mi | ~485m |
| 2000 | 1999.8 | 0.5 ms | 0.8 ms | 2.6 ms | 0 | 6 | pass | ~185m | 4 Mi | ~590m |
| 3000 | 2995.5 | 0.5 ms | 1.9 ms | 8.1 ms | 0 | 205 | pass | ~275m | 4 Mi | ~1050m |
| **4000** | **3985.4** | 0.6 ms | **9.7 ms** | 27.4 ms | 0 | 655 | **pass** | **~365m** | 4 Mi | ~1200m |
| 5000 | 4946.6 | 0.6 ms | 23.1 ms | 56.9 ms | 0 | 2,318 (1.03%) | fail (k6) | ~467m | 4 Mi | ~1330m |
| 6000 | 5834.1 | 0.8 ms | 25.8 ms | 64.3 ms | 0 | 7,466 | fail (k6) | ~549m | 5 Mi | ~1390m |

- **k6 ran out before nginx did.** From 5000 requests/s, k6 used ~1.4 of its node's 2 cores and logged that it had reached its cap of 300 virtual users, so it couldn't start requests on time, while nginx sat at ~550m with no errors. The rising p95 is most likely k6's own scheduling on a busy CPU (it times requests from its side). So 4000 requests/s is a lower bound for one nginx pod, and its real limit wasn't found.
- **The first step's drops are k6 starting up**, not nginx: k6 logged its 300-user cap in the first seconds, while its virtual users opened their first connections; p95 for the step was 0.8 ms, and the next, higher step dropped 6. The API's first step shows the same (76 drops, under the limit). There was no separate warm-up step.

### Steady: 1000 requests a minute for 15 minutes (`api-steady`, `web-steady`)

| | Requests | p50 | p95 | p99 | Errors | Dropped | CPU: median (range) | Memory |
|---|---|---|---|---|---|---|---|---|
| API | 15,300 | 1.9 ms | 2.1 ms | 2.5 ms | 0 | 1 | 23m (17–24m) | 44–45 Mi |
| web | 15,300 | 0.8 ms | 0.9 ms | 1.4 ms | 0 | 1 | 4m (1–4m) | 3 Mi |

- The API pod's memory stayed where the saturated steps had left it: Python keeps memory it has freed. A fresh pod idles at 35 Mi.
- An earlier steady run gave the same picture (API p95 2.8 ms, web 0.9 ms, no errors; [`*-steady-unsampled.log`](../loadtest/results/)). Its CPU samples were lost when the machine collecting them ran low on memory.

## From measurements to values

The values are in [`bagel-argo-configs/bagel/values-*.yaml`](https://github.com/Ziv-Vek/bagel-argo-configs/tree/main/bagel), with this math next to each one.

| Value | Rule | API | web |
|---|---|---|---|
| CPU request | Steady usage + 25% | 23m → **30m** | 4m → 5m, which is inside the samples' 1–4m noise, so **10m**, the smallest request we set |
| Memory request = limit | Peak × 1.5 | 47 Mi → **72 Mi** | 5 Mi → 8 Mi, raised to **32 Mi**: nginx starts one worker per node CPU, so its memory follows the node size, not the load |
| HPA scale-out point (CPU per pod) | The CPU a pod uses at 70% of its sustainable rate | 700 requests/s: between 500 (380m) and 1000 (765m) → **540m** | 2800 requests/s: between 2000 (185m) and 3000 (275m) → **260m** |
| Minimum replicas | Availability | **2**: one pod can go (a node, a zone, a rollout) and the service stays up | **2** |
| Maximum replicas | Expected peak ÷ (sustainable rate × 0.7) | Assume a peak of 10× normal, 170 requests/s: 170 ÷ 700 = 0.24, so **1 pod would do**. The maximum is a ceiling for traffic far beyond the assumption: **6 in production**, where six API pods at 540m use ~3.2 cores, about what its two nodes can give, and **3 in staging** (its quota; it shares the dev cluster) | The same as the API |

**Requests are sized for normal traffic, so the HPA targets an absolute CPU value**, `autoscaling.targetCPUAverageValue` (chart `bagel-0.2.0`), rather than a percentage of the request. 540m is 1800% of a 30m request: valid, but it reads like a mistake, and changing the request later would silently move the scale-out point. "Scale out when a pod averages 540m" says what it means.

**What this means in visitors.** One first visit to the site makes 8 requests: 6 to nginx (the page, CSS, JS, font, image and icon, about 27 KB) and 2 to the API (`/api/menu`, `/api/version`). In production, Cloudflare serves the static files and caches the page for a minute, so the origin mostly sees the 2 API calls. At 700 API requests/s per pod, that's ~350 visits a second per API pod. Two pods, with the busiest second at 10× the hour's average, still cover ~250,000 visits an hour without scaling. "1000 requests a minute" is about 125 first visits a minute.

## What this doesn't show

- **1000 requests a minute is an assumption**, not measured traffic. The values are only as right as that guess; the HPA covers the gap.
- **The pods only.** k6 called the Services inside the cluster: no ALB, no TLS, no Cloudflare. In production, Cloudflare's cache absorbs most of the web traffic before it reaches nginx; the API is never cached.
- **`/api/menu` reads from memory.** An endpoint with a database (an order, a payment) would be far slower per request and would need its own test.
- **nginx's real limit is unknown**: above 4000 requests/s, k6 was the limit.
- **Granularity:** metrics-server averages CPU over ~15 s; read the CPU figures as ±10%. Each test ran once, on one pod.
- **Spot `t3` nodes** (dev's nodes at the time) in `unlimited` mode: no throttling during the tests, a few cents of surplus credits.
