# Maintainer scripts

Development and release helper scripts. Install the `scripts` dependency group before running catalog synchronization or availability probes:

```bash
uv sync --no-dev --group scripts
```

## Catalog and documentation scripts

| Script                        | Purpose                                                                              |
| ----------------------------- | ------------------------------------------------------------------------------------ |
| `sync_model_catalog.py`       | Synchronize `models.json` from `/rest/models/config/v2` and `pydoll` (Py 3.11–3.14). |
| `generate_model_docs.py`      | Regenerate or verify generated model catalog tables in `docs/`.                      |
| `probe_model_availability.py` | Run short live availability pings and write `reports/model-smoke-results.json`.      |

```bash
uv run --isolated --python 3.11 --no-dev --group scripts python scripts/sync_model_catalog.py
uv run --isolated --python 3.11 --no-dev --group scripts python scripts/sync_model_catalog.py --check
uv run --no-dev --group scripts python scripts/probe_model_availability.py --workers 1 --apply
uv run --no-dev python scripts/generate_model_docs.py
uv run --no-dev python scripts/generate_model_docs.py --check
```

Sync and probe are live maintenance commands. Both read `PERPLEXITY_SESSION_TOKEN` from `.env` or the environment. Sync requires Python 3.11 through 3.14 for `pydoll-python`. If the local catalog is missing or invalid, restore a known-good copy before syncing: the picker cannot reconstruct historical IDs. After applying probe results, regenerate the documentation. The generator and its `--check` mode run offline.

## CI and release scripts (stdlib-only)

| Script                        | Purpose                                                                 |
| ----------------------------- | ----------------------------------------------------------------------- |
| `classify_ci_paths.py`        | Map changed Git paths to the CI jobs that need to run.                  |
| `rewrite_pypi_readme.py`      | Pin the README logo URL to an immutable commit SHA before `uv build`.   |
| `verify_pypi_uploads.py`      | Check published PyPI files and SHA-256 digests before or after upload.  |
| `verify_release_artifacts.py` | Validate wheel and sdist version metadata and distinct SHA-256 digests. |
| `verify_release_policy.py`    | Verify `pyproject.toml`, `uv.lock`, and dated `CHANGELOG.md` match.     |
