# How Pricewatch evaluates a subscription

[Back to Pricewatch](../README.md)

A user subscribes once and can change the threshold by submitting the same address and symbol again. PostgreSQL holds the state between worker runs. Each Job can exit after one polling pass.

## One poll

```mermaid
sequenceDiagram
    participant U as Client
    participant P as Peyk
    participant D as PostgreSQL
    participant B as Bepa
    U->>P: POST /sub with DEMO and 25
    P->>D: Upsert email and symbol
    P-->>U: 200 with threshold
    Note over B,D: Previous observation is 100
    B->>B: Read quote 125
    B->>D: Find latest price by ID
    D-->>B: 100
    B->>D: Insert price 125
    B->>D: Find thresholds at or below 25
    D-->>B: Matching subscribers
    B->>B: Emit one log entry per match
    U->>P: POST /history
    P->>D: Read observations by ID
    P-->>U: Ordered JSON prices
```

Bepa computes `abs(new − previous) × 100 / previous` using decimal arithmetic. It compares the result before formatting it for display. A threshold of 25 includes exactly 25%. A missing baseline or a nonpositive previous quote skips comparison. A new zero, negative or nonfinite quote fails the poll before insertion.

## Storage and service contracts

- `POST /sub` accepts form fields `email`, `coin` and `pchange`. The threshold is an integer from 1 to 10,000. A unique constraint on `(email, coin_name)` turns resubmission into an update. The API uppercases symbols.
- `POST /history` accepts `coin`. The `history` table stores a numeric price and timestamp for each observation. The sequence ID determines read order. The endpoint returns the full symbol history, so a larger dataset would need pagination.
- `GET /ready` checks the database schema. Kubernetes uses this endpoint before sending requests to the pod.
- Without `COINNEWSURL` the worker alternates 100 and 125 for `DEMO`, using the last stored quote. The original adapter expects a trusted internal `host:port` serving a symbol array at `/api/data/` and a JSON object with `value` at `/api/data/{symbol}`. The demo never needs that service.

## Operational choices

| Decision | Consequence |
| --- | --- |
| One image, two entry points | Gunicorn runs the API. The CronJob invokes `python3 bepa.py` and exits. Both use the same schema code. |
| Three-minute schedule with `Forbid` | The controller skips overlapping scheduled runs. Manual Jobs can still overlap. |
| Separate writes and log output | If a process stops after the price is saved, a notification can be lost. There is no durable delivery guarantee. |
| One PostgreSQL replica and a 1 Gi claim | Data survives pod recreation. There is no database failover or backup controller. |
| Local log sink | The test can count notifications without a mail provider. There is no outbound delivery or address verification. |

## Run on kind

Use Bash with Docker, kind, kubectl and OpenSSL. Run from a fresh checkout. The commands create a disposable cluster named `demo` and use its default namespace. The database password is generated at runtime. The [deployment](../k8s/postgres-deployment.yml) and [worker](../k8s/cronjob.yml) reference the same Secret.

```bash
kind create cluster --name demo
docker build -t pricewatch-k8s:local app
kind load docker-image pricewatch-k8s:local --name demo
kubectl --context kind-demo create secret generic db-access \
  --from-literal=username=pricewatch --from-literal=password="$(openssl rand -hex 24)"
kubectl --context kind-demo apply -f k8s/
kubectl --context kind-demo rollout status deployment/peyk-app --timeout=180s
kubectl --context kind-demo port-forward svc/peyk-service 8080:5000
```

Leave the port forward running. In another terminal, register the subscription and inspect the schedule.

```bash
curl -sS -d "email=demo@example.invalid&coin=DEMO&pchange=25" http://127.0.0.1:8080/sub
kubectl --context kind-demo get cronjob,jobs,pods,pvc
kubectl --context kind-demo logs -l job-name --tail=10
curl -sS -d "coin=DEMO" http://127.0.0.1:8080/history
```

The first scheduled tick can take three minutes. The initial poll establishes the baseline. For a faster deterministic check, use a **separate fresh** `kind-demo` cluster, load the image, then run `bash tests/kind.sh` instead of creating the Secret and applying the manifests manually. The script suspends scheduling, creates Jobs from the template and inspects the results. This checks the Job path independently of wall-clock scheduling.

When done with this disposable cluster, `kind delete cluster --name demo` removes it and its local volume. Use a distinct cluster name if you already have a cluster called `demo`.
