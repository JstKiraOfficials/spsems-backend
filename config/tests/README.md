# config/tests/

## Purpose

Unit tests for the `config/` package, primarily verifying that the split Django settings modules are configured correctly. These tests import settings modules directly and assert values without starting a Django server or touching the database.

---

## Endpoints

None. This folder contains tests only.

---

## Related screens

None.

---

## Others

### Test inventory

| Test module | What it covers |
|---|---|
| `test_settings.py` | Argon2 primary hasher, minimum password length, production security flags |
| `test_celery.py` | Six isolated queues and Celery reliability settings (late acks, time limits, no result backend) |
| `test_import_coverage.py` | Import-smoke tests keeping every settings environment module and `config.urls` import-clean and counted toward the CI coverage floor |

### Running the tests

```bash
pytest config/tests/
```

The test suite uses `config.settings.test` as the Django settings module (set in `pyproject.toml`).
