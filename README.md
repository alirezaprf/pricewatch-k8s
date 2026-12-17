# Pricewatch on Kubernetes

**Peyk** accepts price alert subscriptions. **Bepa** runs every three minutes as a Kubernetes CronJob, compares each quote with the previous observation in PostgreSQL and emits an alert for every matching subscription.

<p>
  <img src="docs/icons/python.svg" width="19" height="19" alt=""> Python &nbsp;&nbsp;
  <img src="docs/icons/flask.svg" width="19" height="19" alt=""> Flask &nbsp;&nbsp;
  <img src="docs/icons/postgresql.svg" width="19" height="19" alt=""> PostgreSQL &nbsp;&nbsp;
  <img src="docs/icons/docker.svg" width="19" height="19" alt=""> Docker &nbsp;&nbsp;
  <img src="docs/icons/kubernetes.svg" width="19" height="19" alt=""> Kubernetes
</p>

[Design notes](docs/design.md) · [Kubernetes walkthrough](docs/design.md#run-on-kind) · [Automated checks](https://github.com/alirezaprf/pricewatch-k8s/actions/workflows/checks.yml)

## One alert in three polls

Subscribe to a **25%** move in the fictional symbol `DEMO`. Its price rises from 100 to 125, then returns to 100. Only the rise triggers an alert. The drop is 25 units divided by **125**, a 20% move.

| Poll | Price | Previous price | Absolute change | Worker output |
| --- | ---: | ---: | ---: | --- |
| 1 | 100 | — | — | Establish baseline |
| 2 | 125 | 100 | 25% | `ALERT DEMO change=25.00%` |
| 3 | 100 | 125 | 20% | Record price only |

```mermaid
flowchart LR
    A["Subscriber"] -->|POST /sub| P["Peyk · Flask"]
    P -->|Save threshold| D[("PostgreSQL")]
    A -->|POST /history| P
    T["CronJob"] -->|Every 3 min| B["Bepa · worker"]
    F["Demo quotes"] --> B
    B <-->|Prices and alerts| D
    B -->|Threshold met| L["Alert log"]
    classDef store fill:#e8f0fd,stroke:#6382ad,color:#1a3e68
    classDef output fill:#e3f6ee,stroke:#278579,color:#11473e
    class D store
    class L output
```

## Reproduce the result

Use Docker Compose from the repository root. Start with a fresh project volume for the exact sequence above. Generate a local database password once and keep it available for subsequent starts of that volume.

**Bash**

```bash
export PW_DB_PASSWORD="$(openssl rand -hex 24)"
```

**PowerShell**

```powershell
$env:PW_DB_PASSWORD = [guid]::NewGuid().ToString("N")
```

Start the API and PostgreSQL. The following commands work in Bash. In Windows PowerShell, use `curl.exe` for the HTTP calls.

```sh
docker compose up --build --wait
curl -sS -d "email=demo@example.invalid&coin=DEMO&pchange=25" http://127.0.0.1:8080/sub
docker compose run --rm worker
docker compose run --rm worker
docker compose run --rm worker
curl -sS -d "coin=DEMO" http://127.0.0.1:8080/history
```

Compose runs one poll per worker invocation. [Kubernetes](k8s/cronjob.yml) runs the same code on a schedule. The history endpoint returns an ordered JSON array with timestamps and decimal prices encoded as strings. Stop with `docker compose down`. The PostgreSQL volume persists.

**Demo boundary.** Prices are synthetic by default. Alerts go to worker logs without subscriber addresses. No messages leave the app. Use fictional addresses since the database stores subscriptions. The API has no authentication and is intended for local use.

## Implementation and tests

| Component | What to inspect |
| --- | --- |
| [Peyk](app/peyk.py) | Form validation, subscription updates, history and readiness |
| [Bepa](app/bepa.py) | Baseline handling, percentage calculation and notification sink |
| [Storage](app/db.py) | Parameterized queries, ordered reads and per-symbol subscription upserts |
| [Compose check](tests/compose.sh) | Subscribe twice, poll three times and verify exactly one alert |
| [Cluster check](tests/kind.sh) | Run two Jobs from the CronJob template and check PostgreSQL through the service |

For unit tests, use a Python 3.11 virtual environment.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Project history

I built this project for the **Cloud Computing course at Amirkabir University of Technology**.

The original cloud computing project dates to **June 26–28, 2023**. The first three commits reconstruct selected files from ZIP metadata, grouped by the original modification day. Service credentials and private deployment configuration were excluded before import.

The December 2026 edition keeps the two Python programs, subscription and history routes, PostgreSQL tables and three-minute schedule. It adds a repeatable local feed, a log sink, input checks, database fixes, a shared image and automated tests. The original external price service is outside this repository.

[MIT license](LICENSE) · [Icon credits](docs/icons/README.md)
