## Summary

Describe the problem and the change in a few sentences.

## Validation

- [ ] `uv run pytest -q`
- [ ] `uv run ruff check .`
- [ ] `uv run ruff format --check .`
- [ ] `uv run ty check`
- [ ] `uv build` and `uvx twine check dist/*` when packaging changes
- [ ] `uv run zensical build` when documentation changes

## Checklist

- [ ] The change has tests for the new behavior.
- [ ] Live-test gaps are stated, not hidden.
- [ ] Connector and dialect changes follow the hash contract.
- [ ] No credentials, account IDs, private hostnames, or customer data are included.
- [ ] Text files use LF.
- [ ] `CHANGELOG.md` and the version are updated for a release.

## Related issue

Link the issue or explain why there is none.
