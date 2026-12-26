# Portfolio Retrieval Lab

An evaluated progression from deterministic retrieval to bounded agentic
retrieval, with measured quality, latency, cost, and reliability tradeoffs.

The baseline assistant serves single-turn, cited portfolio answers through
Streamlit and FastAPI, with PostgreSQL/pgvector for retrieval. It runs as native
development processes or as separate containers. See [`VISION.md`](VISION.md) for the project charter
and [`PLAN.md`](PLAN.md) for the staged delivery plan. The current architecture
is described in [`DESIGN.md`](DESIGN.md), with consequential decisions indexed
in [`docs/adr/`](docs/adr/README.md).

## Local development

Install Python 3.12 and [`uv`](https://docs.astral.sh/uv/), then synchronize the
locked environment:

```sh
uv sync --locked
```

Configuration has safe local defaults. Copy `.env.example` to `.env` and set
`OPENAI_API_KEY` there or in the process environment to serve answers.
Both the API and the indexing command use this credential.

Start the local PostgreSQL/pgvector dependency and apply all migrations before
starting native application processes:

```sh
docker compose up -d --wait db
uv run alembic upgrade head
```

[Build and activate the reviewed portfolio index](data/portfolio/README.md#build-verify-and-activate-a-retrieval-index)
against the same database. Then start the API in one terminal.

```sh
uv run uvicorn portfolio_rag.composition.asgi:app --host 127.0.0.1 --port 8000
```

Start the UI in another terminal:

```sh
uv run streamlit run src/portfolio_rag/ui/app.py \
  --server.address 127.0.0.1 \
  --server.port 8501
```

Open <http://127.0.0.1:8501> and ask how an accepted relationship change in
Characters becomes durable. Expand a citation to see the retrieved Markdown
excerpt, corpus version, and line range. Asking for the standalone Characters
launch date exercises abstention. API liveness and database readiness are
available at `/health/live` and `/health/ready`. Streamlit exposes its process
health at `/_stcore/health`.

The local API defaults to reviewer access. Set
`PORTFOLIO_RAG_API_LOCAL_ROLE=operator` for diagnostics access or
`PORTFOLIO_RAG_API_LOCAL_ROLE=both` for chat and diagnostics access. The
setting works in native runs and Compose when authentication is disabled.
Check the effective permissions at `GET /v1/auth/capabilities`.

To trace native runs, start Phoenix alongside the database and set
`PORTFOLIO_RAG_TRACE_ENDPOINT=http://127.0.0.1:6006/v1/traces` in the local
`.env` or in both process environments before starting the API and Streamlit.

```sh
docker compose up -d --wait db phoenix
```

Open Phoenix at <http://127.0.0.1:6006> and select the `default` project.
The [containerized observability setup](#containerized-observability) adds
Prometheus collection and a Grafana dashboard.

Run the complete local check suite with:

```sh
./scripts/quality.sh
```

The command synchronizes the locked environment, checks formatting and linting
with Ruff, checks types with mypy, and runs the pytest suite.

## Containerized runtime

Install Docker with the Compose plugin, then build and start the UI, API, and
database. The one-shot migration container must complete before the API starts:

```sh
docker compose up --build --wait
```

Open <http://127.0.0.1:8501>. Compose passes `OPENAI_API_KEY` to the API
container. Build and activate the index using the native command against the
published PostgreSQL port. The UI container reaches the API at its Compose
service address. On ECS, the two containers communicate over the task-local
network. The API is also exposed locally at <http://127.0.0.1:8000> for health and
boundary checks. PostgreSQL is exposed at `127.0.0.1:5432` for native tools.
All published ports bind only to the loopback interface. If a default port is
occupied, set `PORTFOLIO_RAG_DATABASE_PORT`, `PORTFOLIO_RAG_API_PORT`, or
`PORTFOLIO_RAG_UI_PORT` for the Compose command.

### Containerized observability

The `observability` profile starts Phoenix, Prometheus, and Grafana alongside the
application. Compose reuses local copies of `arizephoenix/phoenix:20.1.0`,
`dhi.io/prometheus:3.11`, and `dhi.io/grafana:13-debian13-dev`. If either
`dhi.io` image is missing, authenticate with `docker login dhi.io` before pulling.

```sh
PORTFOLIO_RAG_COMPOSE_TRACE_ENDPOINT=http://phoenix:6006/v1/traces \
  docker compose --profile observability up -d --build --wait
```

- Open [Phoenix](http://127.0.0.1:6006) and use the API `request_completed` log's
  `trace_id` to find the trace in the `default` project. The spans share a
  correlation ID for standard UI requests.
- Open the [Portfolio RAG dashboard](http://127.0.0.1:3000/d/portfolio-rag) for
  request rate, HTTP error share, p50 and p95 latency, and provider timeouts.
  Grafana allows anonymous viewing on its loopback port for this local setup.
- Check [Prometheus targets](http://127.0.0.1:9090/targets) for the API scrape.
  After a baseline scrape and a message request, try
  `sum by (status_class) (increase(portfolio_rag_message_requests_total[5m]))`
  and `increase(portfolio_rag_provider_timeouts_total[5m])`.

All three services bind their published ports to loopback. Set
`PORTFOLIO_RAG_PHOENIX_PORT`, `PORTFOLIO_RAG_PROMETHEUS_PORT`, or
`PORTFOLIO_RAG_GRAFANA_PORT` to change the corresponding host port. Use the
chosen Phoenix host port for native exporter URLs. Compose services use
internal service addresses. Named volumes preserve local telemetry across
container restarts. Phoenix and Prometheus retain seven days of data.

Run `uv run pytest tests/ui/test_message_flow.py` for a credential-free check
of a cited answer, controlled failures, trace correlation, and metrics. The
test substitutes the model provider and captures spans in memory. Shut down the
profile with `docker compose --profile observability down`.

### Database migrations and container checks

Alembic migrations live in the repository-root `alembic/` directory. Common
migration operations are:

```sh
uv run alembic current
uv run alembic revision -m "describe the schema change"
uv run alembic upgrade head
uv run alembic downgrade -1
```

Review generated revisions before applying them. Application startup never
changes schema. Run the PostgreSQL integration tests against a separate,
disposable database because they write identity records and activate a fixture
index. With the Compose defaults, create the test database once and migrate it.

```sh
docker compose up -d --wait db
docker compose exec -T db createdb -U portfolio_rag portfolio_rag_test
PORTFOLIO_RAG_API_DATABASE_URL=postgresql+asyncpg://portfolio_rag:portfolio_rag@127.0.0.1:5432/portfolio_rag_test \
  uv run alembic upgrade head
PORTFOLIO_RAG_TEST_DATABASE_URL=postgresql+asyncpg://portfolio_rag:portfolio_rag@127.0.0.1:5432/portfolio_rag_test \
  uv run pytest -m integration
```

Set `PORTFOLIO_RAG_TEST_DATABASE_URL` in the checkout's `.env` to reuse it
across invocations. A nonblank value there takes precedence over the same
shell variable. If both are blank or absent, the database tests skip.

Stop the runtime within its configured grace period with:

```sh
docker compose down --timeout 10
```

To build, start, health-check, exercise the UI container's typed API client,
verify both application processes run as non-root users, and stop the runtime,
run:

```sh
uv run python scripts/container_smoke.py
```

Pull requests run the same checks in GitHub Actions. Repository automation,
dependency maintenance, and the AWS OIDC trust boundary are documented
in [`docs/github-operations.md`](docs/github-operations.md).

## AWS deployment

The Terraform-managed Phase 0 AWS deployment is under
[`terraform/`](terraform/). Its runbook documents state bootstrap, immutable
image publishing, the controlled migration task, staged initial deployment,
Google-federated Cognito setup, `reviewers` group authorization, sign-out,
smoke testing, rollback, cost and recovery assumptions, and every explicit
apply/destroy approval gate. Production authenticates at the load balancer and
authorizes again in FastAPI; local development explicitly leaves authentication
disabled. The terminal-first
[`production lifecycle runbook`](docs/production-lifecycle-runbook.md) records
manual reconstruction, activation, smoke testing, rollback, suspension, and
full teardown commands for use without an active coding-agent session.

Operational diagnosis, alarms, failure drills, backup and secret-rotation
checks, final smoke verification, and accepted availability risks are in the
[`operational readiness runbook`](docs/operational-readiness-runbook.md).

Run local Terraform formatting and validation checks with:

```sh
./scripts/terraform_quality.sh
```

No Terraform apply is part of the repository quality suite or permitted without
explicit approval.

## License

This project is available under the [MIT License](LICENSE).
