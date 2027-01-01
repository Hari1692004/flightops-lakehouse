"""Command line entry point: flightops <command> [options]."""

import logging
import sys
from importlib import import_module

COMMANDS = {
    "download": "flightops.ingestion.bts",
    "load": "flightops.pipelines.silver",
    "benchmark": "flightops.pipelines.benchmark",
    "compare": "flightops.validation.official",
    "export": "flightops.export",
}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("py4j").setLevel(logging.WARNING)
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(f"Usage: flightops {{{'|'.join(COMMANDS)}}} [options]")
    import_module(COMMANDS[sys.argv[1]]).main(sys.argv[2:])
