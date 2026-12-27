# Project-Init

**Universal generator of project structures for Linux** — backend, frontend
and fullstack projects from extensible templates.

`project-init` is an interactive CLI that walks you through project type,
technology, framework, architecture, name and options, then generates a
complete, working project. It is also fully scriptable for CI or dotfiles.

```text
╭──────────────────────────────────────────────╮
│                 PROJECT-INIT                 │
│       Project Structure Generator            │
╰──────────────────────────────────────────────╯

? What do you want to create?

  ❯ Backend
    Frontend
    Fullstack
```

## Features

- **Interactive wizard** with arrow-key menus (category → template → name →
  options → confirmation with a project summary)
- **Non-interactive mode** for scripts: `project-init --template express-mvc --name my-api`
- **7 built-in templates** (see [Template catalog](#template-catalog))
- **Registry-based discovery**: add a template by dropping a directory with a
  `template.yaml` — no Python code changes
- **Template engine** with `{{ variable }}` placeholders, binary-safe copying
  and per-file opt-out
- **Optional features**: Git repository, `.env`, README, tests, Docker,
  dependency installation
- **Dependency detection**: required tools (`node`, `npm`, `java`, `mvn`,
  `git`…) are checked before any command runs
- **Safe by design**: no `shell=True`, no path traversal, no silent
  overwriting, validated inputs

## Requirements

- Linux (or any POSIX system)
- Python 3.12+

Per-template tools are only needed for the templates that use them
(e.g. `node`/`npm` for Express and React, `java`/`mvn` for Spring Boot).

## Installation

Install from the repository (recommended inside a virtual environment):

```bash
pip install .
```

Or with pipx (isolated global install, no sudo):

```bash
pipx install .
```

Or for development:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

After installation, `project-init` is available as a command.

## Usage

### Interactive

```bash
project-init
```

Choose a category, a template, a project name, a destination, toggle the
options, confirm the summary, and the project is generated.

### Non-interactive

```bash
project-init --template express-mvc --name my-api --destination ~/Projects
```

All wizard steps are available as flags:

| Flag | Meaning |
| ---- | ------- |
| `--template, -t` | Template name (requires `--name`) |
| `--type` | Filter templates by category in interactive mode |
| `--name, -n` | Project name |
| `--destination, -d` | Destination directory (default: current directory) |
| `--author` | Author name (`{{ author }}` variable) |
| `--git / --no-git` | Initialize a Git repository |
| `--env / --no-env` | Create `.env` from each `.env.example` (including fullstack components) |
| `--tests / --no-tests` | Include (or strip) tests |
| `--docker / --no-docker` | Add Docker support |
| `--install / --no-install` | Install dependencies after generation |
| `--force` | Overwrite an existing destination directory |
| `--templates-dir` | Use an external templates directory |
| `--verbose` | Show executed commands |
| `--debug` | Show full tracebacks |
| `--list, -l` | List available templates |
| `--version, -v` | Show the version |

### Listing templates

```bash
project-init --list
```

## Examples

Generate an Express API with Git, `.env` and dependencies installed:

```bash
project-init --template express-mvc --name my-api --git --env --install
```

Generate a fullstack app and install both sides:

```bash
project-init --template express-react --name my-app --install
```

Generate a Spring Boot API into a specific directory:

```bash
project-init --template springboot-layered --name api-gateway --destination ~/Projects
```

## Template catalog

| Category | Template | Stack |
| -------- | -------- | ----- |
| Backend | `express-mvc` | Node.js / Express, MVC layout (controllers, services, routes, middlewares, models, config) |
| Backend | `fastapi-layered` | Python / FastAPI, layered (api, services, repositories, models, schemas, core) |
| Backend | `springboot-layered` | Java 17 / Spring Boot / Maven, layered (controller, service, repository, model, config) |
| Frontend | `react` | React 18 / Vite (components, pages, services, hooks, layouts, assets) |
| Frontend | `vanilla` | Plain HTML / CSS / JavaScript |
| Fullstack | `express-react` | Express MVC backend + React frontend |
| Fullstack | `fastapi-react` | FastAPI layered backend + React frontend |

Fullstack templates generate the backend into `backend/`, the frontend into
`frontend/`, plus a root `README.md`, `.gitignore` and optional
`docker-compose.yml`.

## Architecture

```text
CLI (Typer + Rich + questionary)
 ↓
Project Configuration (models)
 ↓
Registry  →  Template  →  Template Engine  →  Generator
 ↓
Filesystem / CommandRunner / Git services
 ↓
Generated project
```

The CLI never knows framework details. Everything a template needs is
declared in its own `template.yaml`; the registry discovers templates by
scanning the templates directory, and the generator applies the metadata.

Repository layout:

```text
src/project_init/
├── cli/        Typer app, interactive menu, question prompts
├── core/       registry (discovery), template engine, generator
├── models/     dataclasses: Template, ProjectConfig, GenerationOptions
├── services/   filesystem, command runner, git
├── utils/      validation, path resolution
└── templates/  the shipped templates (data, not code)

tests/          pytest suite
```

## Adding a template

Templates are pure data. To add one (say, Django):

```text
templates/backend/django/
├── template.yaml
├── manage.py
├── ...
```

`template.yaml` fields:

```yaml
name: django                # unique id, used by --template
display_name: Django        # shown in menus
category: backend           # backend | frontend | fullstack
language: python
framework: django
architecture: layered
description: Django REST API with a layered layout.
requires: [python, pip]     # tools checked before generation
env_file: .env.example      # copied to .env when the user asks
install:                    # commands run with --install
  - [python, -m, pip, install, -r, requirements.txt]
components: []              # for fullstack: sub-template names
no_render: [*.min.js]       # files copied verbatim (glob patterns)
```

For a **fullstack** template, declare the components instead of shipping
files; the generator assembles them into `backend/` and `frontend/`:

```yaml
name: django-react
category: fullstack
components: [django, react]
```

Optional `docker/` fragment: if the template ships a `docker/` directory, its
contents are applied at the project root only when the user enables Docker.

Template files support these variables (see `ProjectConfig.context()`):

```text
{{ project_name }}  {{ description }}  {{ author }}  {{ package_name }}  {{ package_dir }}
```

Rules:

- Only well-formed `{{ identifier }}` placeholders are replaced; other
  brace syntax (JSX, Vue, CSS) is never touched.
- Unknown variables raise an error — typos fail loudly.
- Binary files are detected and copied verbatim.

### External templates

Templates can live outside the package — useful for teams or custom
scaffolds:

```bash
project-init --templates-dir ~/.config/project-init/templates
export PROJECT_INIT_TEMPLATES_DIR=~/.config/project-init/templates
```

External templates are discovered the same way as bundled ones.

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Tests

```bash
pytest
```

The suite covers the CLI (including the interactive wizard), registry,
template engine, generator, filesystem, validation and command runner
(117 tests), using only `tmp_path` fixtures.

### Linting

```bash
ruff check src tests
```

## Security model

- Commands are executed as argument lists (`subprocess.run([...])`), never
  with `shell=True`; user input can never reach a shell.
- Project names are validated with a strict regex; paths are resolved and
  checked against the destination.
- Existing directories are never overwritten without `--force`, and
  generation refuses to touch anything outside the destination.

## Error handling

Errors are presented without Python tracebacks in normal use:

```text
✖ Unable to create project.

Reason:
Directory already exists:

/home/user/Projects/my-api
```

Use `--debug` to get full tracebacks.

## Contributing

Contributions are welcome: new templates, bug fixes, tests, docs. Please:

1. Open an issue to discuss significant changes.
2. Keep the architecture boundaries (CLI / models / core / services / utils).
3. Add tests for new behavior (`pytest`).
4. Run `ruff check src tests` before submitting.

## License

MIT — see [LICENSE](LICENSE).