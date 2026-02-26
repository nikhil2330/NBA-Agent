from __future__ import annotations
import time
from typing import Any, Dict, Optional

class TTLCache:
    def __init__(self, max_items: int = 256):
        self.max_items = max_items
        self._data: Dict[str, Any] = {}
        self._exp: Dict[str, float] = {}

    def get(self, key: str) -> Optional[Any]:
        exp = self._exp.get(key)
        if exp is None:
            return None
        if time.time() > exp:
            self._data.pop(key, None)
            self._exp.pop(key, None)
            return None
        return self._data.get(key)

    def set(self, key: str, value: Any, ttl_s: int):
        if len(self._data) >= self.max_items:
            k = next(iter(self._data.keys()))
            self._data.pop(k, None)
            self._exp.pop(k, None)
        self._data[key] = value
        self._exp[key] = time.time() + ttl_s