"""Commands for the terminal.

``python -m intel_lab refresh online_retail_ii`` imports a dataset, runs every analysis and
writes the result files. ``python -m intel_lab export`` only writes the files.
``python -m intel_lab context`` updates the official statistics on Bangladesh.
"""

import argparse
import time

from intel_lab.context import card_payments
from intel_lab.core.config import get_settings
from intel_lab.core.logging import configure_logging
from intel_lab.db.session import new_session
from intel_lab.exports.files import export_all
from intel_lab.jobs.kinds import refresh_runs
from intel_lab.jobs.queue import count_unfinished, enqueue
from intel_lab.worker import run_once


def refresh(dataset_key: str) -> None:
    """Queue every standard run for a dataset and wait for the last. A worker may help."""
    with new_session() as session, session.begin():
        run_ids = [
            enqueue(session, kind, dataset_key, params.model_dump(mode="json")).id
            for kind, params in refresh_runs(dataset_key)
        ]
    while count_unfinished(run_ids):
        time.sleep(run_once())


def export() -> None:
    """Write the result files."""
    with new_session() as session:
        for path in export_all(session):
            print(f"Wrote {path}")


def main() -> None:
    """Read the command and carry it out."""
    parser = argparse.ArgumentParser(prog="intel_lab", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("refresh").add_argument("dataset")
    commands.add_parser("export")
    commands.add_parser("context")
    arguments = parser.parse_args()
    configure_logging(get_settings().log_level)
    if arguments.command == "context":
        print(f"Saved {len(card_payments.update().months)} months")
        return
    if arguments.command == "refresh":
        refresh(arguments.dataset)
    export()


if __name__ == "__main__":
    main()
