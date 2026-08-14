"""Parse transaction receipts from JSON dumps.

Receipts arrive from many sources (node exports, webhook payloads, indexer
snapshots), so the parser accepts both camelCase and snake_case keys and
treats hex quantities such as "0x5208" the same as plain integers.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

STATUS_OK = 1
HEX_PREFIX = "0x"


class ReceiptError(ValueError):
    """Raised when a receipt payload cannot be understood."""


def _as_int(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise ReceiptError(f"{field} must be numeric, got a boolean")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        try:
            return int(text, 16) if text.startswith(HEX_PREFIX) else int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f"{field} is not numeric: {value!r}") from exc
    raise ReceiptError(f"{field} must be an integer or numeric string")


def normalize_receipt(raw: Any, index: int | None = None) -> dict[str, Any]:
    """Return a flat dict with hash, status, gas and log count."""
    label = f"receipt {index}" if index is not None else "receipt"
    if not isinstance(raw, dict):
        raise ReceiptError(f"{label} is not an object")

    gas_used = _as_int(raw.get("gasUsed", raw.get("gas_used", 0)), f"{label} gasUsed")
    if gas_used < 0:
        raise ReceiptError(f"{label} gasUsed must not be negative")

    status = _as_int(raw.get("status", STATUS_OK), f"{label} status")

    logs = raw.get("logs")
    if logs is None:
        logs = []
    if not isinstance(logs, list):
        raise ReceiptError(f"{label} logs must be a list")

    tx_hash = raw.get("transactionHash", raw.get("transaction_hash", ""))
    if not isinstance(tx_hash, str):
        raise ReceiptError(f"{label} transactionHash must be a string")

    return {
        "transaction_hash": tx_hash.strip().lower(),
        "status": status,
        "gas_used": gas_used,
        "log_count": len(logs),
        "failed": status != STATUS_OK,
    }


def unwrap(payload: Any) -> list[Any]:
    """Accept a bare list or an object carrying a receipts/results/data key."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("receipts", "results", "data"):
            value = payload.get(key)
            if isinstance(value, list):
                return value
    raise ReceiptError("payload must be a list of receipts or contain one")


def load_receipts(path: str | Path) -> list[dict[str, Any]]:
    """Read and normalize every receipt stored in a JSON file."""
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ReceiptError(f"no such file: {source}") from exc
    except json.JSONDecodeError as exc:
        raise ReceiptError(f"{source} is not valid JSON: {exc.msg}") from exc
    return [normalize_receipt(item, index) for index, item in enumerate(unwrap(payload))]


def filter_receipts(
    receipts: Iterable[dict[str, Any]], failed_only: bool = False
) -> list[dict[str, Any]]:
    """Keep reverted receipts when failed_only is set."""
    if not failed_only:
        return list(receipts)
    return [item for item in receipts if item["failed"]]


def aggregate(receipts: Iterable[dict[str, Any]]) -> dict[str, int]:
    """Sum gas, logs and failures over the selected receipts."""
    items = list(receipts)
    return {
        "receipts": len(items),
        "failed": sum(1 for item in items if item["failed"]),
        "gas_used": sum(item["gas_used"] for item in items),
        "logs": sum(item["log_count"] for item in items),
    }
