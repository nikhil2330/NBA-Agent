from __future__ import annotations
import httpx

class ToolClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            timeout=httpx.Timeout(10.0, connect=3.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )

    def _get(self, path: str, params=None):
        r = self._client.get(f"{self.base_url}{path}", params=params)
        r.raise_for_status()
        return r.json()

    def close(self):
        try:
            self._client.close()
        except Exception:
            pass

    def scoreboard(self, date: str):
        return self._get("/tools/scoreboard", {"date": date})

    def games_resolve_matchup(self, date: str, matchup: str):
        return self._get("/tools/games/resolve_matchup", {"date": date, "matchup": matchup})

    def boxscore_traditional(self, game_id: str):
        return self._get(f"/tools/games/{game_id}/boxscore")

    def player_resolve(self, name: str, limit: int = 5):
        return self._get("/tools/players/resolve", {"name": name, "limit": limit})