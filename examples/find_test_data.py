"""Locate a local synthetic catalog. Read metadata only, never run a discovered project."""
import argparse
import json
import os
from pathlib import Path
import sys


def find_root(explicit=None):
    override = explicit or os.environ.get("SUPERPY_TEST_DATA")
    if override:
        candidates = [Path(override).expanduser()]
    else:
        here = Path.cwd()
        candidates = [here, *(base / "superpy-test-data" for base in (here, *here.parents)),
                      Path(__file__).resolve().parent.parent.parent / "superpy-test-data",
                      Path(__file__).resolve().parent.parent.parent.parent / "superpy-test-data"]
    for root in candidates:
        path = root / "catalog.json"
        if root.name != "superpy-test-data" and not override and not (root / "replay.py").is_file():
            continue
        if path.is_file():
            doc = json.loads(path.read_text(encoding="utf-8"))
            if (doc.get("library") == "superpy-test-data" and doc.get("source") == "synthetic"
                    and doc.get("schema") == 1 and doc.get("boundary") == "normalized"
                    and isinstance(doc.get("version"), str) and isinstance(doc.get("cases"), list)
                    and all(isinstance(row, dict) and isinstance(row.get("id"), str)
                            and isinstance(row.get("title"), str) and row.get("market") in ("TW", "US", "FUT")
                            and isinstance(row.get("tags"), list) for row in doc["cases"])):
                return root.resolve(), doc
    return None, None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root")
    cli.add_argument("--market", type=str.upper, choices=["US", "TW", "FUT"])
    cli.add_argument("--tag")
    args = cli.parse_args()
    try:
        root, data = find_root(args.root)
    except (OSError, ValueError, AttributeError) as exc:
        cli.error(f"Cannot read local catalog: {exc}")
    if root is None:
        sys.exit("No compatible catalog. Check --root or use the built-in examples. "
                 "https://github.com/pypysuper-og/superpy-test-data/releases/latest")
    print(root / "catalog.json")
    print(data["version"], data["source"], data["boundary"])
    matches = [row for row in data["cases"] if (not args.market or row["market"] == args.market)
               and (not args.tag or args.tag in row["tags"])]
    if not matches:
        sys.exit("No matching offline cases.")
    for row in matches:
        print(row["id"], row["title"])
