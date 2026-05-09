# SLO Framework

This lab implements a single-service SLO framework. The same pattern scales to a full platform.

## Service tiers

| Tier | Customer impact | Examples |
|---|---|---|
| **Tier-0** | Customer cannot bank if this fails | Login, payments, card auth |
| **Tier-1** | Customer feels real pain, core banking still works | Statements, transaction history |
| **Tier-2** | Convenience or internal | Reporting dashboards, admin tools |

## SLI catalogue

For every service, regardless of tier, we measure the same four indicators:

- **Latency** — p50, p95, p99 of request duration
- **Error rate** — 5xx responses as % of total
- **Availability** — % of time the service answers health checks successfully
- **Saturation** — CPU, memory, and connection pool utilisation

## SLO targets per tier

| Indicator | Tier-0 | Tier-1 | Tier-2 |
|---|---|---|---|
| p99 latency | < 200ms | < 500ms | < 2s |
| 5xx error rate | < 0.1% | < 1% | < 5% |
| Availability | 99.99% | 99.9% | 99.5% |
| Saturation | < 70% | < 80% | < 85% |

## Error budget

If your SLO is 99.9% over 30 days, your **error budget** is 0.1% × 30 days = **43.2 minutes** of allowed downtime per month.

- Spend the budget freely on velocity (deploys, experiments) when there's headroom
- Slow down and prioritise reliability work when the budget is tight
- A blown budget triggers a release freeze until reliability is restored

## Burn-rate alerts

Instead of alerting on raw latency, we alert on **how fast we're consuming the error budget**. The classic Google SRE multi-window pattern uses two windows:

- **Fast window (5m)** catches sudden spikes
- **Slow window (1h)** confirms it's a sustained issue, not a blip

An alert fires only if **both** windows breach the threshold. This dramatically reduces false positives compared to single-window alerting.

In this lab, the `HighLatencyP99FastBurn` rule fires when p99 is above 200ms over **both** the 5-minute and 1-hour windows. See `prometheus/alert_rules.yml`.
