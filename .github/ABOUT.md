# .github/

## Purpose

This folder contains GitHub repository automation and configuration: the pull request template that standardises how every phase is reviewed, the Dependabot configuration that keeps Python, GitHub Actions, and Docker dependencies up to date, and (from Phase 05 onward) CI workflow definitions.

---

## Endpoints

None. This folder contains repository configuration only; it does not define any API endpoints.

---

## Related screens

None (internal / repository operations only).

---

## Others

### Contents

| File / folder | Added in | Description |
|---|---|---|
| `pull_request_template.md` | Phase 00 | Standard PR template: phase title, summary, acceptance checklist, deviations, and API changes |
| `dependabot.yml` | Phase 00 | Weekly dependency update checks for `pip`, `github-actions`, and `docker` |
| `workflows/` | Phase 05 | `ci.yml` pipeline with `lint`, `types`, `test`, `deploy-check`, `security`, and `image` jobs, plus the folder's own `README.md` documenting required status checks and the pinning policy |

All files in this folder are repository-operations tooling and do not affect application runtime behaviour.
