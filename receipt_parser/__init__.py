"""Receipt parsing utilities exposed as a small CLI."""

from .core import (
    ReceiptError,
    aggregate,
    filter_receipts,
    load_receipts,
    normalize_receipt,
)

__all__ = [
    "ReceiptError",
    "aggregate",
    "filter_receipts",
    "load_receipts",
    "normalize_receipt",
]

__version__ = "0.1.0"
