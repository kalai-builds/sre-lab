# Runbook: High Latency on payment-service

**Alert:** `HighLatencyP99FastBurn`
**Tier:** 0 (critical)
**SLO:** p99 latency < 200ms over 5m and 1h windows

## Symptoms

- p99 latency above 200ms sustained for 2+ minutes
- Customer-facing payment requests slow or timing out
- Possible knock-on effects: checkout abandonment, retry storms upstream

## Probable causes

1. **Downstream dependency degradation** — auth-service, database, or third-party gateway slowed
2. **Resource saturation** — pod CPU or memory pressure, connection pool exhaustion
3. **Recent deployment** — slow code path introduced in the last release
4. **Database query plan regression** — a slow query running on a hot path
5. **Network or AZ-level event** — packet loss, DNS issues

## Diagnose

### 1. Check current p99 trend

```promql
histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{service="payment-service"}[5m])))
```

### 2. Check error rate alongside latency

```promql
sum(rate(http_requests_total{service="payment-service",status=~"5.."}[5m]))
/
sum(rate(http_requests_total{service="payment-service"}[5m]))
```

### 3. Recent deploys

- Check the last 3 deployment timestamps in the deploy log
- Correlate against the start of the latency degradation
- If correlation is tight → suspect deploy and prepare rollback

### 4. Resource saturation

- Pod CPU and memory utilisation in the last 15 min
- Connection pool active vs max
- Garbage collection pause times if Java service

## Remediate

| Likely cause | Action | Risk |
|---|---|---|
| Recent deploy | Roll back to previous version | Low |
| Pod saturation | Scale up replicas | Low |
| Connection pool | Bounce affected pods | Low |
| Downstream issue | Check dependency dashboards; engage their on-call | Low |
| Database query | Engage DBA on-call | Medium |

## Escalation

- After **15 minutes** without resolution → escalate to platform tech lead
- After **30 minutes** or if customer impact widens → declare Sev-1 and engage incident management

## Post-incident

- Capture timeline in the postmortem template
- Update this runbook with any new diagnostic steps that helped
- Add regression test if a code path was at fault
