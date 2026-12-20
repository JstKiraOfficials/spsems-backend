# .github/workflows/

## Purpose

GitHub Actions workflow definitions for automated quality, security, and container checks on every pull request and every push to `main`. Currently contains the `ci.yml` pipeline; deployment and OpenAPI-schema jobs are added in later phases.

---

## Endpoints

None. This folder contains CI workflow definitions only.

---

## Related screens

None (internal / CI operations only).

---

## Others

### Jobs in `ci.yml`

| Job | Purpose | Blocking condition |
|---|---|---|
| `lint` | `ruff check .` and `black --check .` over the repository | Any lint or formatting violation |
| `types` | `mypy apps config` with the Django/DRF stub plugins | Any type error |
| `test` | `manage.py check`, `makemigrations --check --dry-run`, and `pytest --cov --cov-fail-under=80` against Postgres 17 and Redis 8.2 service containers (mirroring `docker-compose.yml`) | Failing system check, unmigrated model change, test failure, or coverage below 80% |
| `deploy-check` | `manage.py check --deploy --fail-level WARNING` under production settings with CI-only dummy environment values | Any deployment warning or error |
| `security` | `pip-audit` (dependency CVEs), `bandit -r apps config -ll -x "*/tests/*"` (static security), and a full-history gitleaks scan via the pinned Docker image | Any known CVE, medium-or-higher Bandit finding, or detected secret |
| `image` | Docker image build plus Trivy scan (`HIGH,CRITICAL`, `ignore-unfixed`, `exit-code: 1`) | Any fixed HIGH/CRITICAL vulnerability in the built image |

### Required status checks

Branch protection on `main` must require all six jobs — `lint`, `types`, `test`, `deploy-check`, `security`, and `image` — so that no pull request merges with a red gate. Concurrency control cancels superseded runs per ref.

### Pinning policy

Every `uses:` action and every container image referenced by a workflow is pinned to an exact released version or digest; mutable tags such as `latest` or bare majors are forbidden.
