# Release & Dependency Management

## semantic-release

Releases are fully automated via the `Release` GitHub Actions workflow
(`.github/workflows/release.yml`) on push to `main` and on `workflow_dispatch`.

- Tool: `python-semantic-release` (config in `pyproject.toml` `[tool.semantic_release]`).
- Version sources: `cron_scanner/__init__.py:__version__` and `setup.py:version`.
- Tag format: `v{version}`; `allow_zero_version = false`.
- The workflow builds sdist + wheel, runs `semantic-release version --push --vcs-release`,
  and force-moves a `latest` tag to the newest version tag.
- Commits are SSH-signed using the `SSH_SIGNING_KEY` secret.
- The GitHub token comes from the environment: `[tool.semantic_release.remote]
  token = { env = "GH_TOKEN", default_env = "GITHUB_TOKEN" }` (the workflow sets both
  to the `GH_TOKEN` PAT secret). Never write a bare string there: semantic-release uses
  a plain string as the token itself, which made release creation fail with 401
  (v1.3.1 to v1.4.0 were tagged but got no GitHub release).

### Commit message convention (required for releases)

Use **Conventional Commits** so semantic-release can derive versions and changelog
sections:

- `feat: ...` / `feat(scope): ...` → minor release
- `fix: ...` → patch release
- `feat!:` / `BREAKING CHANGE:` → major release
- `chore:`, `docs:`, `refactor:`, `test:`, `ci:`, `build:`, `perf:`, `style:`,
  `revert:` → no release (chore/chore(deps) appear under "Chores")
- `deps(scope): ...` is used by Dependabot (see below).

Do **not** manually edit `__version__` in `cron_scanner/__init__.py` or `version` in
`setup.py` - semantic-release manages both.

## Windows executables

`.github/workflows/build_windows.yml` runs when a GitHub release is published (the
release that semantic-release creates, because it uses the `GH_TOKEN` PAT) and on
`workflow_dispatch`:

- Builds `cron-scanner.exe` (`cron_scanner_cli.spec`) and `cron-scanner-gui.exe`
  (`cron_scanner_gui.spec`) with PyInstaller on `windows-latest`, Python 3.12.
- Smoke-tests both executables against `sample_crontab_windows.txt`.
- Uploads them as the `cron-scanner-windows-executables` artifact (7 days) and attaches
  `cron-scanner_windows.zip` (both exes + the sample crontab) to the release.

## Tests

`.github/workflows/tests.yml` runs `pytest` under `xvfb-run` on pushes and pull requests
to `main`, for Python 3.11, 3.12 and 3.13.

## Dependabot

`.github/dependabot.yml` configures two ecosystems:

- **pip** (weekly, `lockfile-only`): groups production minor/patch updates together;
  commit prefix `deps` with scope.
- **github-actions** (weekly): groups all action updates; up to 5 open PRs.

Dependabot PR titles follow `deps(scope): ...` and land in the "Chores" changelog
section on the next release.
