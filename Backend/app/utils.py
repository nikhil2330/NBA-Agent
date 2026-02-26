from __future__ import annotations

import re
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from .data import PLAYER_ALIASES, WEEKDAYS, MONTHS

ALIAS_VALUE_SET = set(v.lower() for v in PLAYER_ALIASES.values())


def rank_player(p, query, qcount):
    score = 0
    full = p["full_name"].lower()

    if full == query:
        score += 100
    if qcount == 1:
        if p["first_name"].lower() == query:
            score += 30
        if p["last_name"].lower() == query:
            score += 20
        if full in ALIAS_VALUE_SET:
            score += 15
    if p.get("is_active"):
        score += 10
    if full.startswith(query):
        score += 5

    return score


def call_with_retries(fn, retries=1, sleep=0.25):
    last = None
    for i in range(retries + 1):
        try:
            return fn()
        except Exception as e:
            last = e
            if i < retries:
                time.sleep(sleep * (i + 1))
    raise last

def parse_date_phrase(text: str, now: Optional[datetime] = None) -> str:
    if not text:
        raise ValueError("Empty date string")

    text = text.strip().lower()
    now = now or datetime.now()

    try:
        dt = datetime.strptime(text, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        pass

    if text == "today":
        return now.strftime("%Y-%m-%d")
    if text == "yesterday":
        return (now - timedelta(days=1)).strftime("%Y-%m-%d")
    if text == "tomorrow":
        return (now + timedelta(days=1)).strftime("%Y-%m-%d")

    match = re.match(r"(\d+)\s+days?\s+ago", text)
    if match:
        days = int(match.group(1))
        return (now - timedelta(days=days)).strftime("%Y-%m-%d")

    match = re.match(r"(\d+)\s+weeks?\s+ago", text)
    if match:
        weeks = int(match.group(1))
        return (now - timedelta(weeks=weeks)).strftime("%Y-%m-%d")

    match = re.match(r"last\s+(\w+)", text)
    if match and match.group(1) in WEEKDAYS:
        target = WEEKDAYS[match.group(1)]
        delta = (now.weekday() - target) % 7
        delta = delta if delta != 0 else 7
        return (now - timedelta(days=delta)).strftime("%Y-%m-%d")

    if text in WEEKDAYS:
        target = WEEKDAYS[text]
        delta = (now.weekday() - target) % 7
        return (now - timedelta(days=delta)).strftime("%Y-%m-%d")

    match = re.search(r"\b(\d{1,2})(st|nd|rd|th)?\b", text)
    if match and not any(m in text for m in MONTHS):
        day = int(match.group(1))
        year = now.year
        month = now.month

        try:
            candidate = datetime(year, month, day)
        except ValueError:
            raise ValueError("Invalid day-of-month")

        if candidate > now:
            month -= 1
            if month == 0:
                month = 12
                year -= 1
            candidate = datetime(year, month, day)

        return candidate.strftime("%Y-%m-%d")

    match = re.match(r"(\w+)\s+(\d{1,2})", text)
    if match and match.group(1) in MONTHS:
        month = MONTHS[match.group(1)]
        day = int(match.group(2))
        year = now.year

        candidate = datetime(year, month, day)
        if candidate > now + timedelta(days=3):
            candidate = datetime(year - 1, month, day)

        return candidate.strftime("%Y-%m-%d")

    match = re.match(r"(\d{1,2})/(\d{1,2})$", text)
    if match:
        month = int(match.group(1))
        day = int(match.group(2))
        year = now.year

        candidate = datetime(year, month, day)
        if candidate > now + timedelta(days=3):
            candidate = datetime(year - 1, month, day)

        return candidate.strftime("%Y-%m-%d")

    raise ValueError(f"Could not parse date phrase: {text}")


def parse_matchup(matchup: str) -> Tuple[Optional[str], Optional[str]]:
    if not matchup:
        return (None, None)

    s = matchup.strip().lower()
    s = re.sub(r"\s+", " ", s)

    parts = re.split(r"\s*(?:vs|v|versus|@|at|-)\s*", s)
    cleaned = [p.strip() for p in parts if p and p.strip()]

    if len(cleaned) >= 2:
        return (cleaned[0], cleaned[1])

    return (None, None)


def index_result_sets(data: dict) -> dict:
    root = data or {}
    result_sets = root.get("resultSets")
    if result_sets is None and isinstance(root.get("data"), dict):
        result_sets = root["data"].get("resultSets")

    out = {}
    for rs in result_sets or []:
        name = rs.get("name")
        if not name:
            continue
        out[name] = {
            "headers": rs.get("headers", []),
            "rows": rs.get("rowSet", []),
        }
    return out


_V3_BOXSCORE_KEYS = (
    "boxScoreTraditional",
    "boxScoreFourFactors",
    "boxScoreMisc",
    "boxScoreAdvanced",
)

def _scoreboard_v3_tables(root: dict) -> dict:
    sb = root.get("scoreboard") or {}
    games = sb.get("games") or []

    headers = [
        "GAME_ID",
        "HOME_TEAM_ID",
        "VISITOR_TEAM_ID",
        "HOME_TEAM_TRICODE",
        "VISITOR_TEAM_TRICODE",
        "HOME_SCORE",
        "VISITOR_SCORE",
        "GAME_STATUS_TEXT",
        "GAME_DATE",
    ]

    rows = []
    for g in games:
        home = g.get("homeTeam") or {}
        away = g.get("awayTeam") or {}
        rows.append(
            [
                g.get("gameId"),
                home.get("teamId"),
                away.get("teamId"),
                home.get("teamTricode"),
                away.get("teamTricode"),
                home.get("score"),
                away.get("score"),
                g.get("gameStatusText"),
                sb.get("gameDate"),
            ]
        )

    return {"GameHeader": {"headers": headers, "rows": rows}}


def _boxscore_v3_tables(root: dict, key: str) -> dict:
    bs = root.get(key) or {}
    home = bs.get("homeTeam") or {}
    away = bs.get("awayTeam") or {}
    game = bs.get("game") or {}

    g_headers = [
        "GAME_ID",
        "HOME_TEAM_ID",
        "VISITOR_TEAM_ID",
        "HOME_TEAM_TRICODE",
        "VISITOR_TEAM_TRICODE",
        "HOME_SCORE",
        "VISITOR_SCORE",
        "GAME_STATUS_TEXT",
        "SOURCE",
    ]

    status_text = (
        game.get("gameStatusText")
        or bs.get("gameStatusText")
        or game.get("gameStatus")
        or bs.get("gameStatus")
        or ""
    )

    g_row = [
        game.get("gameId") or bs.get("gameId"),
        home.get("teamId"),
        away.get("teamId"),
        home.get("teamTricode"),
        away.get("teamTricode"),
        home.get("statistics", {}).get("points") or home.get("score"),
        away.get("statistics", {}).get("points") or away.get("score"),
        status_text,
        key,
    ]

    team_headers = ["TEAM_ID", "TEAM_TRICODE", "PTS", "SOURCE"]
    team_rows = [
        [home.get("teamId"), home.get("teamTricode"), home.get("statistics", {}).get("points") or home.get("score"), key],
        [away.get("teamId"), away.get("teamTricode"), away.get("statistics", {}).get("points") or away.get("score"), key],
    ]

    player_headers = [
        "PLAYER_ID",
        "PLAYER_NAME",
        "TEAM_ID",
        "MIN",
        "PTS",
        "REB",
        "AST",
        "STL",
        "BLK",
        "TO",
        "PLUS_MINUS",
        "COMMENT",
    ]
    player_rows = []

    def add_players(team_obj: dict):
        tid = team_obj.get("teamId")
        for p in team_obj.get("players", []) or []:
            st = p.get("statistics") or {}
            full_name = f"{p.get('firstName','').strip()} {p.get('familyName','').strip()}".strip()
            player_rows.append([
                p.get("personId"),
                full_name or p.get("nameI") or "",
                tid,
                st.get("minutes"),
                st.get("points"),
                st.get("reboundsTotal"),
                st.get("assists"),
                st.get("steals"),
                st.get("blocks"),
                st.get("turnovers"),
                st.get("plusMinusPoints"),
                p.get("comment") or "",
            ])

    add_players(home)
    add_players(away)

    return {
        "GameSummary": {"headers": g_headers, "rows": [g_row]},
        "TeamStats": {"headers": team_headers, "rows": team_rows},
        "PlayerStats": {"headers": player_headers, "rows": player_rows},
    }


def tables_from_response(data: dict) -> dict:
    """
    Single entrypoint:
    - If resultSets exists -> classic tables
    - Else if scoreboard v3 -> GameHeader
    - Else if boxscore v3 (any flavor) -> GameSummary + TeamStats
    """
    if not isinstance(data, dict):
        return {}

    if data.get("resultSets") is not None or (isinstance(data.get("data"), dict) and data["data"].get("resultSets") is not None):
        return index_result_sets(data)

    if "scoreboard" in data:
        return _scoreboard_v3_tables(data)

    for key in _V3_BOXSCORE_KEYS:
        if key in data:
            return _boxscore_v3_tables(data, key)

    return {}


_SEASON_EXPLICIT_RE = re.compile(r"\b(20\d{2})\s*-\s*(\d{2}|\d{4})\b")
_SEASON_YEAR_RE = re.compile(r"\b(20\d{2})\b")

def current_nba_season(now: Optional[datetime] = None) -> str:
    now = now or datetime.now()
    if now.month >= 10:
        y1 = now.year
        y2 = now.year + 1
    else:
        y1 = now.year - 1
        y2 = now.year
    return f"{y1}-{str(y2)[-2:]}"

def shift_season(season: str, delta_years: int) -> str:
    m = re.match(r"^(20\d{2})-(\d{2})$", (season or "").strip())
    if not m:
        return season
    y1 = int(m.group(1)) + delta_years
    y2 = (y1 + 1) % 100
    return f"{y1}-{y2:02d}"

def parse_season_phrase(text: str, now: Optional[datetime] = None) -> Tuple[str, str]:
    """
    Returns (season_str, label)
    season_str like "2025-26"
    """
    now = now or datetime.now()
    s = (text or "").strip().lower()

    m = _SEASON_EXPLICIT_RE.search(s)
    if m:
        y1 = int(m.group(1))
        y2_raw = m.group(2)
        y2 = int(y2_raw) if len(y2_raw) == 4 else (2000 + int(y2_raw))
        return (f"{y1}-{str(y2)[-2:]}", f"{y1}-{str(y2)[-2:]}")

    if "this season" in s or "this year" in s or "this yr" in s:
        season = current_nba_season(now)
        return (season, "this season")

    if "last season" in s or "last year" in s or "previous season" in s or "prev season" in s:
        season = shift_season(current_nba_season(now), -1)
        return (season, "last season")

    m = _SEASON_YEAR_RE.search(s)
    if m:
        y = int(m.group(1))
        return (f"{y-1}-{str(y)[-2:]}", f"{y-1}-{str(y)[-2:]}")

    season = current_nba_season(now)
    return (season, "this season")