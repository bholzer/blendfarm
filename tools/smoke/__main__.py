"""Run with python -m tools.smoke; subcommands make all AWS writes explicit."""

import argparse
from pathlib import Path

from .collect import collect
from .common import PROFILES
from .inventory import inventory
from .observe import observe
from .prepare import prepare
from .run import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Bounded one-frame Blendfarm M01 smoke workflow")
    commands = parser.add_subparsers(dest="command", required=True)
    preparer = commands.add_parser(
        "prepare", help="Upload tiny fixture and create coordination; no compute"
    )
    preparer.add_argument("--outputs", type=Path, required=True)
    preparer.add_argument("--scene", type=Path, required=True)
    preparer.add_argument("--profile", choices=PROFILES, required=True)
    preparer.add_argument("--blender-version", required=True)
    preparer.add_argument("--region", default="us-east-2", choices=["us-east-2"])
    preparer.add_argument("--work-dir", type=Path, required=True)
    for name, help_text in (
        ("run", "Submit one prepared task; billable; never resubmit an ambiguous attempt"),
        ("collect", "Read and verify artifact, coordination winner, and bounded logs"),
        ("inventory", "Read network and active jobs; report retained resources before teardown"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--work-dir", type=Path, required=True)
    observer = commands.add_parser(
        "observe", help="Read-only cold-start evidence; never submits, stops, or certifies a gate"
    )
    observer.add_argument("--work-dir", type=Path, required=True)
    observer.add_argument(
        "--max-seconds",
        type=int,
        required=True,
        help="Hard observation deadline, 1..1800 seconds, including time awaiting run",
    )
    args = parser.parse_args()
    {
        "prepare": prepare,
        "run": run,
        "collect": collect,
        "inventory": inventory,
        "observe": observe,
    }[args.command](args)


if __name__ == "__main__":
    main()
