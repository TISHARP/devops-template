# Example application: development and build

The example is a small command-line Python application using only the standard
library. It accepts an optional name, normalizes whitespace, and prints a
greeting. It demonstrates the reusable project contract.

## Prerequisites

- Python 3.12 with the venv module and pip available
- GNU Make
- A Unix-like shell (Linux, macOS, or WSL)

From the repository root, create and activate an isolated development
environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
make setup
```

`make setup` checks that Python 3.12 is running in a virtual environment,
installs the requirements, and runs pip's dependency consistency check.
No third-party packages are required at this stage.

## Run from source

```bash
python -m example
python -m example "Trevor Sharp"
```

Expected output:

```text
Hello, World!
Hello, Trevor Sharp!
```

## Build and run the packaged application

```bash
make build
python dist/app.pyz "Trevor Sharp"
```

Expected output:

```text
Hello, Trevor Sharp!
```

The build command produces `dist/app.pyz`, a Python zipapp that requires
Python to execute. The build is configured in `devops/project.json`, not
hardcoded in the generic orchestrator.

## Validate the template

```bash
make validate
make template-test
```

The complete quality pipeline is not ready in PR #5: formatting, linting,
application tests, coverage, and the formal smoke gate are introduced later.
A failure from `make quality` at an unimplemented mandatory gate is expected.

Do not commit the virtual environment, Python caches, or generated `dist/`
artifacts.
