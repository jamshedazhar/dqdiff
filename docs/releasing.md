# Releasing

dqdiff uses a version tag to publish to PyPI. The version tag is the release record.

## Version

The version lives in two places:

- `pyproject.toml` under `[project].version`
- `src/dqdiff/__init__.py` as `__version__`

Keep them equal. Update `CHANGELOG.md` in the same change.

## Release flow

1. Bump the version and update the changelog in a pull request.
2. Merge the pull request into `main`.
3. The `auto-tag` workflow reads the package version. If `v<version>` does not exist, it creates an annotated tag and dispatches `release.yml`. An existing tag is reused, so a push with the same version does not publish twice.
4. `release.yml` checks out the tag, verifies that the tag matches the package version, builds the wheel and sdist, runs `twine check`, and publishes through PyPI trusted publishing.
5. PyPI creates digital attestations for the uploaded files as part of trusted publishing.

The tag push from `auto-tag` is made with the repository `GITHUB_TOKEN`, so it does not trigger another workflow by itself. The workflow dispatches `release.yml` explicitly.

## PyPI setup

The repository uses a PyPI trusted publisher. No API token is stored in the repository.

Create a pending publisher on PyPI with these values:

| Field | Value |
|---|---|
| PyPI project | `dqdiff` |
| Owner | `jamshedazhar` |
| Repository | `dqdiff` |
| Workflow | `release.yml` |
| Environment | `pypi` |

The GitHub repository needs an environment named `pypi`. Add required reviewers there if you want a manual approval before each upload.

After the first publish, the pending publisher becomes a normal publisher on the project.

## Documentation site

The `docs` workflow builds the Zensical site on every pull request and main push. To publish it with GitHub Pages, enable Pages with GitHub Actions as the source, then set the repository variable `ENABLE_PAGES` to `true`. The deploy job stays skipped until both are in place.

## Manual tag

A manually pushed `v<version>` tag also triggers `release.yml`. Use this only when the auto-tag workflow is unavailable. The tag must match `pyproject.toml` and `src/dqdiff/__init__.py`.

```bash
git tag -a v0.1.0 -m v0.1.0
git push origin v0.1.0
```

## Rollback

PyPI does not allow a published version to be overwritten or reused. If a release has a defect, yank it on PyPI and publish a patch version. Yanking hides the release from new installs while keeping it available for existing lock files.

A bad build that never reached PyPI can be fixed and re-tagged only if the tag was not published. Once the workflow has uploaded the files, the version is spent.

## Main branch

Open changes through a pull request.

Required checks:

- `package`
- `ubuntu-latest / Python 3.12`
- `windows-latest / Python 3.12`
- `ubuntu-latest / Python 3.13`
