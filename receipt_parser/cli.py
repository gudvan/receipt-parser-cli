"""Command line entry point for the receipt parser."""

from __future__ import annotations

import argparse
import json
import sys

from .core import ReceiptError, aggregate, filter_receipts, load_receipts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="receipt",
        description="Print gas used and log counts for transaction receipts.",
    )
    parser.add_argument("path", help="JSON file holding a receipt list")
    parser.add_argument(
        "--failed-only",
        action="store_true",
        help="keep reverted receipts only",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit JSON instead of a table",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="print totals after the rows",
    )
    return parser


def render_table(receipts) -> str:
    lines = ["HASH\tSTATUS\tGAS\tLOGS"]
    for item in receipts:
        status = "failed" if item["failed"] else "ok"
        label = item["transaction_hash"] or "(no hash)"
        lines.append(f"{label}\t{status}\t{item['gas_used']}\t{item['log_count']}")
    return "\n".join(lines)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        receipts = load_receipts(args.path)
    except ReceiptError as exc:
        print(f"receipt: {exc}", file=sys.stderr)
        return 2

    selected = filter_receipts(receipts, failed_only=args.failed_only)
    if not selected:
        print("receipt: nothing matched", file=sys.stderr)
        return 1

    if args.json:
        payload = {"receipts": selected, "totals": aggregate(selected)}
        print(json.dumps(payload, indent=2))
        return 0

    print(render_table(selected))
    if args.summary:
        totals = aggregate(selected)
        print(
            f"totals: {totals['receipts']} receipts, {totals['failed']} failed, "
            f"{totals['gas_used']} gas, {totals['logs']} logs"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
