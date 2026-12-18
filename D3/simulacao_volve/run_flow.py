"""Run the public black-oil deck with the OPM Flow defaults."""
import argparse
from pathlib import Path

from opm.simulators import BlackOilSimulator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    args = parser.parse_args()
    result = BlackOilSimulator(str(args.deck.resolve())).run()
    print("Flow return status", result, flush=True)
    raise SystemExit(result)


if __name__ == "__main__":
    main()
