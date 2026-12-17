# docs/runbooks/

## Purpose

Operational and production-readiness runbooks for `spsems-backend`. Each runbook provides step-by-step procedures for a specific operational concern: Supabase project setup, region latency benchmarking, deployment, query and connection budget configuration, load test reporting, restore drills, and incident response. These documents are written for the platform engineering team and are not client-facing.

---

## Endpoints

None. Runbooks are operational documentation only. They reference `/healthz` and `/readyz` (added in Phase 08) as health-check targets during deployment and restore procedures.

---

## Related screens

None (operations and platform administration only).

---

## Others

### Upcoming runbooks

| File | Phase | Description |
|------|-------|-------------|
| `supabase-setup.md` | Phase 14 | Supabase project creation, pooler config, and DB role provisioning |
| `region-latency.md` | Phase 14 | Region selection and latency measurement procedure |
| `deployment.md` | Phase 32 | Step-by-step production deployment procedure |
| `query-budgets.md` | Phase 71 | Index strategy and slow-query budget enforcement |
| `connection-budget.md` | Phase 73 | Supabase pooler connection budget and load test report |
| `restore-drill.md` | Phase 75 | Database restore drill and exit rehearsal procedure |
| `incident-response.md` | Phase 76 | Incident response and documentation freeze runbook |

Runbook files are added in their respective phases. This README is updated when each file is introduced.
