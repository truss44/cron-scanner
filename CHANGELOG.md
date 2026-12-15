# CHANGELOG

<!-- version list -->

## v1.4.1 (2026-12-15)

### Bug Fixes

- **release**: Read the GitHub token from the environment
  ([#14](https://github.com/truss44/cron-scanner/pull/14),
  [`2028f8a`](https://github.com/truss44/cron-scanner/commit/2028f8a6a2a05a0012289696b5a5ae847dfa5d07))


## v1.4.0 (2026-12-15)

### Bug Fixes

- **parser**: Keep the full command for @macro lines with a username
  ([#13](https://github.com/truss44/cron-scanner/pull/13),
  [`b7fc06a`](https://github.com/truss44/cron-scanner/commit/b7fc06abbb16f48bc46c8d6d2048a5e7d9f14de5))

### Continuous Integration

- Build Windows executables and attach them to releases
  ([#13](https://github.com/truss44/cron-scanner/pull/13),
  [`b7fc06a`](https://github.com/truss44/cron-scanner/commit/b7fc06abbb16f48bc46c8d6d2048a5e7d9f14de5))

### Documentation

- Document the desktop GUI, Windows builds and tests, with screenshots
  ([#13](https://github.com/truss44/cron-scanner/pull/13),
  [`b7fc06a`](https://github.com/truss44/cron-scanner/commit/b7fc06abbb16f48bc46c8d6d2048a5e7d9f14de5))

### Features

- **gui**: Add a read-only desktop GUI with a placeholder logo
  ([#13](https://github.com/truss44/cron-scanner/pull/13),
  [`b7fc06a`](https://github.com/truss44/cron-scanner/commit/b7fc06abbb16f48bc46c8d6d2048a5e7d9f14de5))

### Refactoring

- **scanner**: Share default output path helper between CLI and GUI
  ([#13](https://github.com/truss44/cron-scanner/pull/13),
  [`b7fc06a`](https://github.com/truss44/cron-scanner/commit/b7fc06abbb16f48bc46c8d6d2048a5e7d9f14de5))

### Testing

- Add pytest suite for parser, CLI, formatters and GUI
  ([#13](https://github.com/truss44/cron-scanner/pull/13),
  [`b7fc06a`](https://github.com/truss44/cron-scanner/commit/b7fc06abbb16f48bc46c8d6d2048a5e7d9f14de5))


## v1.3.2 (2026-12-15)

### Bug Fixes

- Improve runner environment handling ([#12](https://github.com/truss44/cron-scanner/pull/12),
  [`77c3d0a`](https://github.com/truss44/cron-scanner/commit/77c3d0aa17f1672460ae75edde5051764a8027fb))


## v1.3.1 (2026-12-12)

### Bug Fixes

- **style**: Remove em and en dashes across the codebase
  ([`c11a170`](https://github.com/truss44/cron-scanner/commit/c11a17093cb034dbd40567c82ce690f028bf182b))

### Chores

- **deps**: Bump actions/setup-python in the github-actions group
  ([`38d2493`](https://github.com/truss44/cron-scanner/commit/38d2493ce3244ed69f996ae8bfcbc8f03a172792))

- **deps**: Group dependabot updates into fewer pull requests
  ([`eb7b2d7`](https://github.com/truss44/cron-scanner/commit/eb7b2d70a0630458c47f4fb6f70e51d94d1e5118))

### Documentation

- Add agent documentation for architecture, commands, parsing, formatters, and releases
  ([`d78264b`](https://github.com/truss44/cron-scanner/commit/d78264b625cbc4a9385a47c352146cb62356705b))


## v1.3.0 (2026-07-06)

### Chores

- **deps**: Bump actions/checkout in the github-actions group
  ([`93a4ac6`](https://github.com/truss44/cron-scanner/commit/93a4ac645a5354ede30f953bd4172303a5467456))

### Features

- Upgrade pandas to 3.0 and reportlab to 5.0
  ([`29c4759`](https://github.com/truss44/cron-scanner/commit/29c47593c610967984ec1a20f2178d3cbd9b555a))


## v1.2.0 (2026-04-12)

### Features

- Add SSH commit signing to release workflow
  ([`80e48df`](https://github.com/truss44/cron-scanner/commit/80e48dfa1cb7608aab1ff9e1b1e4a580ecf35c6e))


## v1.1.1 (2026-04-12)

### Bug Fixes

- Use GH_TOKEN PAT for release to bypass branch protection
  ([`311bc3e`](https://github.com/truss44/cron-scanner/commit/311bc3e8ea21e714b1d3b9cef6d161b2aa4cbc75))

### Chores

- **deps**: Bump actions/checkout in the github-actions group
  ([`ee570bb`](https://github.com/truss44/cron-scanner/commit/ee570bba6c3f29fa82f8ba01c69c91a1ada48c88))


## v1.1.0 (2025-09-20)

### Chores

- Add dependabot configuration for pip and github actions dependencies
  ([`a745685`](https://github.com/truss44/cron-scanner/commit/a74568566d8b3dc95ba3ffa14af689b729b9cc34))

- **deps**: Bump the github-actions group with 2 updates
  ([`672c9e7`](https://github.com/truss44/cron-scanner/commit/672c9e7200b0db1c350b8650124e88ac261ae93e))

### Features

- Bump minimum Python version to 3.9 and update package dependencies
  ([`668a9cd`](https://github.com/truss44/cron-scanner/commit/668a9cd0b9d4b8ffb3ac72f2a69ff4907181602f))


## v1.0.2 (2025-09-20)

### Bug Fixes

- Upgrade python-dateutil, croniter and cron-descriptor package versions
  ([`dfe1b0e`](https://github.com/truss44/cron-scanner/commit/dfe1b0e374dc4bf4afeb2ec284bdcf6089af495b))

### Chores

- Add MIT license file
  ([`15e4389`](https://github.com/truss44/cron-scanner/commit/15e43898a4bcbf1cdbc1b3ddceb77929cb0bb267))

### Continuous Integration

- **release**: Maintain moving 'latest' tag after releases
  ([`7232426`](https://github.com/truss44/cron-scanner/commit/7232426a4030eb5157fbef1877641aee961a8368))

- **release**: Use GITHUB_TOKEN for semantic-release
  ([`99a8af9`](https://github.com/truss44/cron-scanner/commit/99a8af96b63b1ff1a0d11d8c0e90218b32d7b6e8))


## v1.0.1 (2025-09-17)

### Bug Fixes

- Add missing GitHub permissions and tokens for semantic-release workflow
  ([`2976052`](https://github.com/truss44/cron-scanner/commit/2976052a7cbdcc4d8d567e9c491f2d22d956501c))

### Chores

- **config**: Restore pyproject.toml for semantic-release
  ([`e2e9d7e`](https://github.com/truss44/cron-scanner/commit/e2e9d7eeefeb9f9f4724250e2e64feef22622087))


## v1.0.0 (2025-09-17)

- Initial Release
