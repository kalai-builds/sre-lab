# SRE Lab — SLO Observability Stack

> A self-contained, runnable SRE observability stack: a banking-style microservice with
> Prometheus histogram metrics, multi-window burn-rate SLO alerts, Grafana SLI dashboards,
> Alertmanager → Slack notifications, and a chaos toggle to demo p99 alerts firing in real time.

Built as a hands-on learning project to internalise the SLI / SLO / error-budget pattern
the way it's actually run inside a Tier-1 bank — same architecture, smaller scale.

---

## What you can do with it

- See p50 / p95 / p99 latency move in real time as load is applied
- Toggle a "chaos mode" that injects long-tail latency to simulate degradation
- Watch a multi-window burn-rate alert fire when the SLO is breached
- Receive the alert in Slack with a runbook link attached
- Read the runbook the alert points to — closing the loop

The whole stack runs in Docker Compose. One command, no cloud account, no costs.

---

## Architecture

```
┌──────────────────┐
│  payment-service │  FastAPI + prometheus_client
│  + chaos toggle  │  exposes /metrics with histogram buckets
└────────┬─────────┘
         │ scrape every 5s
         ▼
┌──────────────────┐         ┌──────────────────┐
│   Prometheus     │────────▶│  Alertmanager    │
│   + alert rules  │  fires  │  → Slack webhook │
└────────┬─────────┘         └──────────────────┘
         │ datasource
         ▼
┌──────────────────┐
│    Grafana       │  auto-provisioned SLI dashboard
│   (dashboards)   │  p50 / p95 / p99 / error rate / SLO gauge
└──────────────────┘
         ▲
         │ traffic
┌──────────────────┐
│       k6         │  load generator
└──────────────────┘
```

---

## Quick start

```bash
git clone https://github.com/yourname/sre-lab.git
cd sre-lab
docker compose up -d
```

Wait ~30 seconds for everything to come up, then open:

| Service | URL | Login |
|---|---|---|
| Grafana dashboard | http://localhost:3000 | admin / admin (or anonymous viewer) |
| Prometheus | http://localhost:9090 | — |
| Alertmanager | http://localhost:9093 | — |
| Service health | http://localhost:8000/health | — |
| Service metrics | http://localhost:8000/metrics | — |

---

## Generate load

In a second terminal, run k6:

```bash
# from the repo root
docker run --rm -i --network sre-lab_default \
  -e TARGET_URL=http://service:8000 \
  grafana/k6 run - < load/k6-script.js
```

Or if you have k6 installed locally:

```bash
k6 run load/k6-script.js
```

Watch the Grafana dashboard fill with data. p99 should sit comfortably below 200ms.

---

## Trigger an SLO breach (the demo moment)

In a third terminal:

```bash
docker compose stop service
CHAOS_MODE=on docker compose up -d service
```

Within 2–3 minutes you will see, in this order:

1. **Grafana**: p99 climbs above 200ms — the panel turns red
2. **Prometheus**: alert moves from `inactive` → `pending` → `firing` (visit http://localhost:9090/alerts)
3. **Alertmanager**: alert appears at http://localhost:9093
4. **Slack**: notification arrives in your configured channel (if webhook is set up — see below)

To restore healthy mode:

```bash
docker compose stop service
docker compose up -d service
```

---

## Wire up Slack (optional)

1. Create an Incoming Webhook in your Slack workspace
2. Copy `.env.example` to `.env` and paste the webhook URL
3. Restart Alertmanager: `docker compose restart alertmanager`

If you skip this, alerts still fire and are visible at http://localhost:9093.

---

## What's in here

```
sre-lab/
├── service/                     FastAPI service with histogram metrics
├── prometheus/                  Scrape config + multi-window burn-rate rules
├── alertmanager/                Slack-routed alert config
├── grafana/                     Auto-provisioned datasource + SLI dashboard
├── load/                        k6 load script
├── runbooks/                    Markdown runbooks the alerts link to
├── docs/                        SLO framework explainer
├── docker-compose.yml           Full stack orchestration
└── README.md
```

---

## Concepts demonstrated

- **Prometheus histograms** with bucket layouts sized for sub-second SLOs
- **`histogram_quantile`** PromQL for p50 / p95 / p99 calculation
- **Multi-window multi-burn-rate alerting** (Google SRE pattern)
- **Tier-based SLO targets** keyed off customer-impact analysis
- **Error budgets** as the operational link between reliability and velocity
- **Runbook linkage** — every alert points at a documented diagnostic flow
- **Auto-provisioning** of Grafana datasources and dashboards via config

See [`docs/SLOs.md`](docs/SLOs.md) for the conceptual framework.

---

## What this would look like in production

| Concern | This lab | Real-bank production |
|---|---|---|
| Metrics storage | Prometheus single-node | Prometheus + Thanos / Cortex / Mimir for long-term retention |
| Service mesh | None | Istio / Linkerd for sidecar-based metrics |
| Alert routing | Alertmanager → Slack | Alertmanager → PagerDuty + ServiceNow + Slack |
| Dashboards | One service, one dashboard | Per-service + tier-rollup + executive views |
| Tracing | None | OpenTelemetry → Tempo / Jaeger for distributed traces |
| Logs | None | Loki / Splunk / Elastic for correlated log search |
| Auth | Anonymous viewer | SSO via OIDC |
| HA | Single Prometheus | Federated Prometheus with HA pairs |

---

## Roadmap

- [ ] Add a second service (`auth-service`) with a dependency call from payment-service
- [ ] Add error-budget burn-down panel
- [ ] Add OpenTelemetry tracing with Tempo
- [ ] Add a Loki sidecar for log correlation
- [ ] Convert to Helm chart for Kubernetes deployment
- [ ] Add a "gameday" script that randomly injects different failure modes

---

## Why I built this

To get hands-on with the SLO / error-budget pattern at the level a senior SRE
operates it inside a regulated bank — instrumentation, multi-window burn-rate
alerts, dashboard auto-provisioning, and the closing-the-loop discipline of
runbook linkage. Same architecture as the real thing, scaled down to a laptop.
