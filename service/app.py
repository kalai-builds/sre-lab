"""
Sample banking-style microservice with Prometheus histogram metrics.
Toggleable CHAOS_MODE injects long-tail latency to demo p99 alerts.
"""
import os
import random
import time
import asyncio
from fastapi import FastAPI, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="payment-service")

SERVICE_NAME = os.getenv("SERVICE_NAME", "payment-service")

# Histogram with bucket layout sized for sub-second SLOs (in seconds).
# These buckets are deliberately chosen to give good resolution at the
# 50ms - 1s range where banking APIs typically operate.
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["service", "endpoint", "method", "status"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0, 10.0),
)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["service", "endpoint", "method", "status"],
)


def is_chaos() -> bool:
    return os.getenv("CHAOS_MODE", "off").lower() == "on"


def normal_latency_seconds() -> float:
    # Healthy service: 50-150ms typical, occasional 200ms outlier
    return max(0.005, random.gauss(0.08, 0.025))


def chaos_latency_seconds() -> float:
    # Inject long-tail latency: 5% of requests get 2-5 seconds
    if random.random() < 0.05:
        return random.uniform(2.0, 5.0)
    return max(0.005, random.gauss(0.08, 0.025))


@app.get("/api/payment")
async def payment():
    start = time.perf_counter()
    delay = chaos_latency_seconds() if is_chaos() else normal_latency_seconds()
    await asyncio.sleep(delay)

    error_rate = 0.05 if is_chaos() else 0.005
    if random.random() < error_rate:
        status = "500"
        body, code = {"error": "internal_error"}, 500
    else:
        status = "200"
        body, code = {"status": "ok", "tx_id": f"tx_{int(time.time() * 1000)}"}, 200

    duration = time.perf_counter() - start
    REQUEST_DURATION.labels(SERVICE_NAME, "/api/payment", "GET", status).observe(duration)
    REQUEST_COUNT.labels(SERVICE_NAME, "/api/payment", "GET", status).inc()

    return Response(
        content=str(body).replace("'", '"'),
        status_code=code,
        media_type="application/json",
    )


@app.get("/health")
async def health():
    return {"status": "healthy", "chaos_mode": is_chaos()}


@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
