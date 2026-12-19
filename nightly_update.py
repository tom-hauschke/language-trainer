import argparse
import json
from pathlib import Path

from language_trainer.importer import run_nightly


def main():
    parser = argparse.ArgumentParser(description="Add source-checked vocabulary entries")
    parser.add_argument("--data", type=Path, default=Path("data/vocabulary.json"))
    parser.add_argument("--entries", type=int, default=10)
    args = parser.parse_args()
    result = run_nightly(args.data, entries_per_run=args.entries)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
