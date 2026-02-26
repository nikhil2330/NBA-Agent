from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

from app.utils import parse_date_phrase, parse_matchup
from app.llm_gemini_text import gemini_explain
from app.tools import get_scoreboard, get_boxscore, search_player
from app.services import get_game_id
from app.rag import GlossaryRAG

def is_analysis_question(q: str) -> bool:
    s = q.lower()
    return any(k in s for k in ["why", "how come", "explain", "analysis", "analyze", "breakdown", "what happened"])


STAT_MAP = {
    "points": "points",
    "pts": "points",
    "assists": "assists",
    "ast": "assists",
    "rebounds": "reboundsTotal",
    "reb": "reboundsTotal",
    "blocks": "blocks",
    "blk": "blocks",
    "steals": "steals",
    "stl": "steals",
    "turnovers": "turnovers",
    "to": "turnovers",
}


_GLOSSARY = GlossaryRAG()  # uses app/storage/chroma_glossary by default

# common glossary triggers + stat acronyms/symbols
_GLOSSARY_HINTS = [
    "define", "definition", "what is", "what does", "meaning of", "stands for",
    "glossary", "stat glossary",
    "ts%", "true shooting",
    "efg%", "effective field goal",
    "ortg", "offensive rating",
    "drtg", "defensive rating",
    "usg", "usg%", "usage",
    "pace",
    "pie",
    "ast%", "reb%", "blk%", "stl%",
    "%ast", "%reb", "%blk", "%stl",
]

def is_glossary_question(q: str) -> bool:
    s = (q or "").lower()
    return any(h in s for h in _GLOSSARY_HINTS)

def _rows_to_dicts(table: dict) -> list[dict]:
    headers = table.get("headers") or []
    rows = table.get("rows") or []
    out = []
    for r in rows:
        d = {}
        for i, h in enumerate(headers):
            d[h] = r[i] if i < len(r) else None
        out.append(d)
    return out


def _format_glossary_hit(hit_text: str) -> str:
    # hit_text is already markdown like:
    # ## TS%
    # **Definition:** ...
    # **Formula:** ...
    lines = [ln.rstrip() for ln in (hit_text or "").splitlines()]
    lines = [ln for ln in lines if ln.strip()]
    # turn into a simple chat response
    term = ""
    definition = ""
    formula = ""

    for ln in lines:
        if ln.startswith("## "):
            term = ln.replace("## ", "").strip()
        elif ln.lower().startswith("**definition:**"):
            definition = ln.split(":", 1)[1].strip()
        elif ln.lower().startswith("**formula:**"):
            formula = ln.split(":", 1)[1].strip()

    if not term and definition:
        # fallback: return raw
        return hit_text.strip()

    out = []
    if term:
        out.append(f"{term}")
    if definition:
        out.append(definition)
    if formula:
        out.append(f"Formula: {formula}")
    return "\n".join(out).strip()

def _find_player_row(player_rows: list[dict], player_id: int) -> Optional[dict]:
    for row in player_rows:
        if row.get("PLAYER_ID") == player_id:
            return row
    return None


def _table_stat_key(stat_key: str) -> str:
    return {
        "points": "PTS",
        "assists": "AST",
        "reboundsTotal": "REB",
        "steals": "STL",
        "blocks": "BLK",
        "turnovers": "TO",
    }.get(stat_key, "PTS")

def _guess_stat_key(q: str) -> str:
    s = q.lower()
    for k, v in STAT_MAP.items():
        if re.search(rf"\b{k}\b", s):
            return v
    return "points"


def _guess_date_phrase(q: str) -> str:
    s = q.lower()
    if "yesterday" in s:
        return "yesterday"
    m = re.search(r"(\d+)\s+days?\s+ago", s)
    if m:
        return m.group(0)
    if "today" in s:
        return "today"
    return "today"


def _extract_matchup(q: str) -> Optional[str]:
    s = q.lower()

    if "orlando" in s and "lakers" in s:
        return "Orlando vs Lakers"

    for pat in [
        r"(.+?)\s+vs\s+(.+)",
        r"(.+?)\s+@\s+(.+)",
        r"(.+?)\s+against\s+(.+)",
    ]:
        m = re.search(pat, s)
        if m:
            return f"{m.group(1).strip()} vs {m.group(2).strip()}"

    return None


def _extract_player_name(q: str) -> Optional[str]:
    s = q.lower()

    if "lebron" in s:
        return "LeBron James"
    if "wemby" in s or "wembanyama" in s:
        return "Victor Wembanyama"
    if re.search(r"\bant\b", s) or "anthony edwards" in s:
        return "Anthony Edwards"

    m = re.search(r"did\s+([a-zA-Z.\s]+?)\s+have", q, flags=re.IGNORECASE)
    if m:
        return m.group(1).strip()

    return None


def _normalize_name_for_search(name: str) -> str:
    return " ".join(name.strip().split())


def _find_player_in_boxscore_data(box: dict, player_name: str) -> Optional[Dict[str, Any]]:
    target = player_name.lower()

    b = (box.get("data") or {}).get("boxScoreTraditional") or {}
    for team_key in ["homeTeam", "awayTeam"]:
        team = b.get(team_key) or {}
        for p in team.get("players") or []:
            full = f"{p.get('firstName','')} {p.get('familyName','')}".strip().lower()
            if target in full:
                return p
    return None


def _stat_leader_in_game(box: dict, stat_key: str) -> Optional[Tuple[str, float]]:
    b = (box.get("data") or {}).get("boxScoreTraditional") or {}
    best_name = None
    best_val = None

    for team_key in ["homeTeam", "awayTeam"]:
        team = b.get(team_key) or {}
        for p in team.get("players") or []:
            st = p.get("statistics") or {}
            val = st.get(stat_key)
            if val is None:
                continue
            try:
                v = float(val)
            except Exception:
                continue
            if best_val is None or v > best_val:
                best_val = v
                best_name = f"{p.get('firstName','')} {p.get('familyName','')}".strip()

    if best_name is None:
        return None
    return (best_name, best_val)


def _pretty_stat_label(stat_key: str) -> str:
    return {
        "points": "points",
        "assists": "assists",
        "reboundsTotal": "rebounds",
        "blocks": "blocks",
        "steals": "steals",
        "turnovers": "turnovers",
    }.get(stat_key, stat_key)

def _extract_candidate_term(q: str) -> Optional[str]:
    s = q.strip()
    m = re.search(r"\b([A-Za-z%]{2,10}\%?)\b", s)
    return m.group(1) if m else None

def run_chat_det(message: str, history=None) -> Dict[str, Any]:

    if is_glossary_question(message):
        try:
            term = _extract_candidate_term(message)
            if not term:
                return {"answer": "I couldn’t extract a candidate term from your message."}
            hits = _GLOSSARY.query(term, k=3)
        except Exception:
            hits = []

        if hits:
            best = _format_glossary_hit(hits[0]["text"])

            if hits[0].get("distance", 0.0) > 0.55:
                return {"answer": best,
                        "kind": "glossary",
                        "citations": [
                            {"label": "NBA Glossary", "href": "http://localhost:8000/kb/glossary"}
                        ],}

            return {"answer": best,
                    "kind": "glossary",
                    "citations": [
                        {"label": "NBA Glossary", "href": "http://localhost:8000/kb/glossary"}
                    ],}
        
        return {"answer": "I couldn’t find that term in the NBA glossary. Try the exact stat name (e.g., TS%, ORTG, eFG%)."}
    stat_key = _guess_stat_key(message)
    date_phrase = _guess_date_phrase(message)
    resolved_date = parse_date_phrase(date_phrase)  

    player_name = _extract_player_name(message)
    matchup = _extract_matchup(message)

    sb = get_scoreboard(resolved_date)
    gh = (sb.get("tables") or {}).get("GameHeader") or {}
    rows = gh.get("rows") or []

    if not rows:
        return {"answer": f"No NBA games found on {resolved_date}."}

    if matchup:
        game_ids = get_game_id(resolved_date, *parse_matchup(matchup))
        if not game_ids:
            return {"answer": f"I couldn’t find that matchup on {resolved_date}. Try wording like 'Lakers vs Magic'."}
    else:
        game_ids = [r[0] for r in rows]  

    wants_analysis = is_analysis_question(message)

    if player_name:
        player_name = _normalize_name_for_search(player_name)

        resolved = search_player(player_name)
        candidates = resolved.get("results", [])[:5]
        best = candidates[0] if candidates else None
        if not best:
            return {"answer": f"I couldn’t resolve '{player_name}' to a player."}

        player_id = best["id"]
        resolved_full_name = best["full_name"]

        pretty = _pretty_stat_label(stat_key)
        table_col = _table_stat_key(stat_key)

        for gid in game_ids:
            try:
                box = get_boxscore(gid)
            except Exception:
                continue  

            tables = box.get("tables") or {}
            ps = tables.get("PlayerStats")
            if not ps:
                continue

            player_rows = _rows_to_dicts(ps)
            row = _find_player_row(player_rows, player_id)
            if not row:
                continue

            mins = (row.get("MIN") or "").strip()
            comment = (row.get("COMMENT") or "").lower()
            if mins == "" and comment.startswith("dnp"):
                continue

            val = row.get(table_col)
            if val is None:
                return {"answer": f"I found {resolved_full_name} on {resolved_date}, but that stat wasn’t available."}

            base_answer = f"{resolved_full_name} had {val} {pretty} on {resolved_date}."

            if wants_analysis:
                line = {
                    "min": row.get("MIN"),
                    "pts": row.get("PTS"),
                    "reb": row.get("REB"),
                    "ast": row.get("AST"),
                    "stl": row.get("STL"),
                    "blk": row.get("BLK"),
                    "to": row.get("TO"),
                    "+/-": row.get("PLUS_MINUS"),
                }

                prompt = f"""
    You are an NBA analyst. Keep it short (3-6 sentences), casual, and specific.
    User asked: "{message}"

    Facts (boxscore):
    Player: {resolved_full_name}
    Date: {resolved_date}
    Stat line: {line}

    Explain likely basketball reasons behind this outcome. No disclaimers. No tool mentions.
    """.strip()

                try:
                    analysis = gemini_explain(prompt)
                except Exception:
                    analysis = ""

                if analysis:
                    return {"answer": base_answer + "\n\n" + analysis}

            return {"answer": base_answer}

        return {"answer": f"I didn’t find {resolved_full_name} in any boxscore on {resolved_date} (maybe no game that day)."}

    if "most" in message.lower():
        box = get_boxscore(game_ids[0])
        leader = _stat_leader_in_game(box, stat_key)
        if leader:
            pretty = _pretty_stat_label(stat_key)
            base_answer = f"{leader[0]} had the most {pretty} with {int(leader[1])} on {resolved_date}."

            if wants_analysis:
                prompt = f"""
You are an NBA analyst. Keep it short (3-6 sentences).
User asked: "{message}"

Fact:
Leader: {leader[0]}
Stat: {pretty} = {int(leader[1])}
Date: {resolved_date}

Explain briefly what that suggests about the game (pace, role, playmaking, etc.). No disclaimers.
""".strip()
                analysis = gemini_explain(prompt)
                if analysis:
                    return {"answer": base_answer + "\n\n" + analysis}

            return {"answer": base_answer}

        return {"answer": f"I couldn’t determine the stat leader for {resolved_date}."}

    return {"answer": "Ask like: 'How many points did LeBron have yesterday?' or 'Why did Wemby only score 12 today?'"}