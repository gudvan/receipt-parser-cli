# receipt-parser-cli

Reads a JSON dump of transaction receipts and prints gas used and log counts
per transaction. Useful when an indexer export or a webhook payload needs a
quick look before it lands in a database.

## Quick start

python -m receipt_parser.cli receipts.json --failed-only

Sample input:

```json
{
  "receipts": [
    {"transactionHash": "0x9f2c", "status": 1, "gasUsed": "0x5208", "logs": []},
    {"transactionHash": "0x4b71", "status": "0x0", "gasUsed": 41230, "logs": [{"address": "0xaa"}]}
  ]
}
```

Output:

```
HASH    STATUS  GAS     LOGS
0x9f2c  ok      21000   0
0x4b71  failed  41230   1
```

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `path` | required | JSON file holding a list or an object with `receipts`/`results`/`data` |
| `--failed-only` | off | keep only reverted receipts (`status != 1`) |
| `--json` | off | emit `{"receipts": [...], "totals": {...}}` instead of a table |
| `--summary` | off | print a totals line after the table |

## Input handling

- `gasUsed`/`gas_used` accepts decimal ints, decimal strings, or `0x` hex.
- `status` defaults to `1` when the key is absent.
- `transactionHash` is lowercased; missing hashes render as `(no hash)`.
- `logs` must be a list; `null` counts as zero entries.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | rows printed |
| 1 | filter matched nothing |
| 2 | unreadable file, bad JSON, or malformed receipt |

## Tests

python -m unittest discover -s tests
