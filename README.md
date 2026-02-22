# Distributed Microservices Demo App

This project is a distributed microservices demo application built to
explore:

-   Microservices architecture
-   Docker-based service orchestration
-   Prometheus metrics
-   Grafana dashboards
-   Distributed tracing with Jaeger (OpenTelemetry)

------------------------------------------------------------------------

## Architecture Overview

Services:

-   **Gateway** (entry point)
-   **Orders Service**
-   **Payments Service**
-   **Inventory Service**
-   **Prometheus**
-   **Grafana**
-   **Jaeger (Tracing)**

Flow:

Client → Gateway → Orders → (Inventory + Payments)

Each service runs in its own container and communicates over HTTP using
Docker DNS.

------------------------------------------------------------------------

## Tech Stack

-   Python 3.11
-   FastAPI
-   SQLAlchemy (SQLite per service)
-   httpx (async calls)
-   Prometheus (metrics)
-   Grafana (dashboards)
-   OpenTelemetry SDK
-   Jaeger (trace backend)
-   Docker Compose

------------------------------------------------------------------------

## Observability Features

### Metrics (Prometheus)

Each service exposes:

-   http_requests_total
-   http_request_duration_seconds
-   Error rate metrics

Prometheus scrapes all services every 5 seconds.

------------------------------------------------------------------------

### Dashboards (Grafana)

Includes:

-   Request rate per service
-   Error rate per service
-   95th percentile latency
-   Per-endpoint traffic
-   Service latency comparison

------------------------------------------------------------------------

### Distributed Tracing (Jaeger)

Traces show:

Gateway\
└── Orders\
├── Inventory\
└── Payments

Each span includes business attributes such as:

-   order.id
-   product.id
-   quantity
-   payment.status
-   inventory.remaining

------------------------------------------------------------------------

## Running the System

From the `demo_app/apps` directory:

``` bash
docker compose down -v
docker compose build --no-cache
docker compose up
```

------------------------------------------------------------------------

## Service Ports

  Service      Port
  ------------ -------
  Gateway      8000
  Orders       8001
  Payments     8002
  Inventory    8003
  Prometheus   9090
  Grafana      3000
  Jaeger UI    16686

------------------------------------------------------------------------

## Seeding Inventory

``` bash
curl -X POST http://localhost:8003/seed   -H "Content-Type: application/json"   -d '{"name":"Widget","stock":10}'
```

------------------------------------------------------------------------

## Creating an Order

``` bash
curl -X POST http://localhost:8000/create-order   -H "Content-Type: application/json"   -d '{"product_id":1,"quantity":2,"amount":100}'
```

------------------------------------------------------------------------

## Viewing Metrics

Prometheus:

http://localhost:9090

Grafana:

http://localhost:3000

------------------------------------------------------------------------

## Viewing Traces

Jaeger UI:

http://localhost:16686

Select the `gateway` service and click "Find Traces".

------------------------------------------------------------------------

## What This Demo Demonstrates

-   Synchronous microservice communication
-   Failure propagation
-   Latency visibility
-   Cross-service distributed tracing
-   Service-level metrics aggregation
-   Business-context span enrichment

------------------------------------------------------------------------

## Next Possible Extensions

-   Add retry logic with exponential backoff
-   Introduce Redis and async event processing
-   Replace SQLite with Postgres per service
-   Add horizontal scaling
-   Add load testing (k6)
-   Implement circuit breaker pattern
-   Add structured logging with correlation IDs

------------------------------------------------------------------------

## Purpose

This project is designed as a hands-on observability lab to understand
how distributed systems behave under load, failure, and latency
conditions.

It serves as a foundation for experimenting with production-grade
monitoring and tracing patterns.


