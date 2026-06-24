"""
datastore.py
============
The persistence layer. It knows nothing about business rules -- it only reads
and writes lists of plain dictionaries to JSON files inside a data directory.

One file per collection:
    data/users.json
    data/customers.json
    data/meals.json
    data/orders.json
    data/bills.json
    data/offers.json
    data/notifications.json

Writes are atomic-ish: we write to a temporary file first and then replace the
real file, so a crash mid-write can never corrupt your data.
"""

from __future__ import annotations

import json
import os
import tempfile


class DataStore:
    COLLECTIONS = [
        "users", "customers", "meals", "orders",
        "bills", "offers", "notifications",
    ]

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)

    # ------------------------------------------------------------------ #
    def _path(self, name: str) -> str:
        return os.path.join(self.data_dir, f"{name}.json")

    def load(self, name: str) -> list[dict]:
        """Return the list of dicts stored in <name>.json (empty list if none)."""
        path = self._path(name)
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            # Corrupt / unreadable file -> behave as empty rather than crash.
            return []

    def save(self, name: str, records: list[dict]) -> None:
        """Persist <records> to <name>.json atomically."""
        path = self._path(name)
        # Write to a temp file in the same directory, then atomically replace.
        fd, tmp = tempfile.mkstemp(dir=self.data_dir, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(records, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        except Exception:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    def exists(self, name: str) -> bool:
        return os.path.exists(self._path(name))
