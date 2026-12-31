#!/usr/bin/env python3
"""Validate and execute a language-independent DevOps project contract."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "devops/project.json"
REQUIRED = ("setup", "format", "lint", "unit", "integration", "coverage", "build", "smoke")
OPTIONAL = ("typecheck", "e2e", "performance", "artifact_scan")
ORDER = (
    "setup", "format", "lint", "typecheck", "unit", "integration",
    "coverage", "e2e", "performance", "build", "artifact_scan", "smoke",
)
ARTIFACT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
RESERVED_ARTIFACT_NAMES = {
    "manifest.json", "source-sbom.cdx.json", "security-summary.json",
    "trivy.json", "licenses.json", "sast-summary.json",
}


class GateError(Exception):
    """An invalid contract or failed execution gate."""


def safe_name(value):
    """Require an artifact filename rather than a directory or path."""
    if not isinstance(value, str) or not ARTIFACT_NAME.fullmatch(value):
        raise GateError("Artifact must be a single safe filename, not a path")
    if value.lower() in RESERVED_ARTIFACT_NAMES:
        raise GateError("Artifact name conflicts with reserved release metadata")
    return value


def commands(value, label):
    """Validate a nonempty list of command argument arrays."""
    if not isinstance(value, list) or not value:
        raise GateError(f"{label}: expected a nonempty list of command argument arrays")
    for argv in value:
        if (
            not isinstance(argv, list)
            or not argv
            or not all(isinstance(x, str) and x and "\x00" not in x for x in argv)
        ):
            raise GateError(f"{label}: invalid command argument array")
    return value


def unique_keys(pairs):
    """Reject repeated JSON object keys instead of silently overriding them."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise GateError(f"Duplicate configuration key: {key}")
        result[key] = value
    return result


def load_config(path=CONFIG):
    """Validate the complete contract before any project commands run."""
    with Path(path).open(encoding="utf-8") as handle:
        config = json.load(handle, object_pairs_hook=unique_keys)
    if (
        not isinstance(config, dict)
        or type(config.get("schema_version")) is not int
        or config["schema_version"] != 1
    ):
        raise GateError("Unsupported schema_version; expected integer 1")
    if not isinstance(config.get("project_name"), str) or not config["project_name"].strip():
        raise GateError("project_name is required")
    safe_name(config.get("artifact"))
    tasks = config.get("tasks")
    reasons = config.get("optional_gate_reasons")
    if not isinstance(tasks, dict) or set(tasks) != set(ORDER):
        raise GateError(f"tasks must contain exactly: {', '.join(ORDER)}")
    if not isinstance(reasons, dict) or not set(reasons).issubset(OPTIONAL):
        raise GateError("optional_gate_reasons must contain only known optional gates")
    for task in REQUIRED:
        commands(tasks[task], task)
    for task in OPTIONAL:
        if tasks[task] is None:
            if not isinstance(reasons.get(task), str) or not reasons[task].strip():
                raise GateError(f"{task}: a skipped optional gate requires a reason")
        else:
            commands(tasks[task], task)
    return config


def run_commands(argvs, label):
    """Run commands directly, without shell interpolation; stop on failure."""
    for argv in commands(argvs, label):
        print(f"[{label}] executing command", flush=True)
        subprocess.run(argv, cwd=ROOT, check=True, timeout=900)


def run_task(config, task):
    """Execute one configured task or report a justified optional skip."""
    value = config["tasks"][task]
    if value is None:
        print(f"[{task}] skipped: {config['optional_gate_reasons'][task]}")
        return
    run_commands(value, task)
    print(f"[{task}] passed")


def quality(config):
    """Execute all gates in the defined order; fail on the first error."""
    for task in ORDER:
        run_task(config, task)
    print("All configured quality gates passed.")


def main(argv=None):
    """Provide a small CLI shared by local development and CI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("validate", "setup", "quality"):
        sub.add_parser(action)
    run = sub.add_parser("run")
    run.add_argument("task", choices=ORDER)
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        if args.action == "validate":
            print(f"Valid project contract: {config['project_name']}")
        elif args.action == "setup":
            run_task(config, "setup")
        elif args.action == "run":
            run_task(config, args.task)
        elif args.action == "quality":
            quality(config)
    except (GateError, OSError, ValueError, subprocess.SubprocessError) as exc:
        if isinstance(exc, subprocess.CalledProcessError):
            print(f"Gate failed (child process exit code {exc.returncode})", file=sys.stderr)
        elif isinstance(exc, subprocess.TimeoutExpired):
            print("Gate failed: command exceeded its timeout", file=sys.stderr)
        else:
            print(f"Gate failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
