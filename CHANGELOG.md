# Changelog

All notable changes to Project-Init are documented here. This project follows
[Conventional Commits](https://www.conventionalcommits.org/) and keeps `main`
deployable at all times.

## Unreleased

### Fixed
- `--templates-dir` is now honoured when generating fullstack templates.
- `--list` renders at a fixed width so long template names are never wrapped.
- A failed generation removes the partial target directory instead of leaving
  broken files on disk.
- Malformed sequence fields in `template.yaml` (`requires`, `components`,
  `no_render`, `install`) are rejected with an explicit `TemplateMetadataError`.
- `express-mvc` uses `node --test`, so `npm test` succeeds with `--no-tests`.
- `--type` filters the interactive wizard without prompting for the category
  again.
- The interactive project name prompt reuses `validate_project_name` and
  re-prompts on short, too-long or reserved names.
- `--env` creates `.env` inside fullstack component directories in addition to
  the project root.
- `test_help` strips ANSI styles so it passes when CI forces terminal colors.

### Changed
- Project URLs in `pyproject.toml` and generated READMEs point to
  `Polar00Bear/Project-init`.
- Fullstack component lookup happens once during dependency installation.
- Direct dependencies now carry upper bounds (`typer<1.0`, `rich<16.0`,
  `questionary<3.0`, `PyYAML<7.0`) and minimum versions are tested in CI.
- Removed unused helpers and constants across services, models, and the
  template engine, and unified the duplicated `CATEGORY_LABELS` mapping.
- GitHub Actions now use Node 24-based major versions (`checkout@v7`,
  `setup-python@v7`, `setup-node@v7`, `setup-java@v6`, `upload-artifact@v7`).

### Tests
- Added regression tests for the fixes above and mocked-questionary coverage
  for the interactive wizard (117 tests total).
- Added a CI job running the suite against the minimum supported dependency
  versions.

## 0.1.0

- Initial release: 7 bundled templates (backend, frontend, fullstack), CLI
  wizard and non-interactive flags, template engine, registry, optional Git /
  `.env` / tests / Docker / dependency installation, and GitHub Actions CI.
