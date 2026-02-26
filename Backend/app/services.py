from __future__ import annotations

from .tools import get_scoreboard, search_player, search_team


def get_game_id(dateq: str, team1q: str | None = None, team2q: str | None = None, sb: dict | None = None):
    sb = sb or get_scoreboard(dateq)

    game_header = (sb.get("tables") or {}).get("GameHeader")
    if not game_header:
        return []

    headers = game_header.get("headers", [])
    rows = game_header.get("rows", [])
    if not headers or not rows:
        return []

    def idx(col: str) -> int:
        if col not in headers:
            raise KeyError(f"Missing column {col} in GameHeader headers: {headers}")
        return headers.index(col)

    i_game = idx("GAME_ID")
    i_home = idx("HOME_TEAM_ID")
    i_away = idx("VISITOR_TEAM_ID")
    i_home_tri = idx("HOME_TEAM_TRICODE")
    i_away_tri = idx("VISITOR_TEAM_TRICODE")

    if not team1q and not team2q:
        return [r[i_game] for r in rows]

    team1_res = search_team(team1q)["results"] if team1q else []
    team2_res = search_team(team2q)["results"] if team2q else []

    team1_id = team1_res[0]["id"] if team1_res else None
    team2_id = team2_res[0]["id"] if team2_res else None

    team1_tri = team1_res[0]["abbreviation"] if team1_res else None
    team2_tri = team2_res[0]["abbreviation"] if team2_res else None

    def has_team_id(r, tid):
        return tid is not None and (r[i_home] == tid or r[i_away] == tid)

    def has_team_tri(r, tri):
        return tri is not None and (r[i_home_tri] == tri or r[i_away_tri] == tri)

    def has_team(r, tid, tri):
        return has_team_id(r, tid) or has_team_tri(r, tri)

    if (team1_id or team1_tri) and (team2_id or team2_tri):
        for r in rows:
            if has_team(r, team1_id, team1_tri) and has_team(r, team2_id, team2_tri):
                return [r[i_game]]

    matches = []
    for r in rows:
        if has_team(r, team1_id, team1_tri):
            matches.append(r[i_game])
        if has_team(r, team2_id, team2_tri):
            matches.append(r[i_game])

    return list(dict.fromkeys(matches))


def get_player_id(name: str) -> int:
    res = search_player(name)
    if not res["results"]:
        raise ValueError(f"No player found for '{name}'")
    return res["results"][0]["id"]


def get_team_id(name: str) -> int:
    res = search_team(name)
    if not res["results"]:
        raise ValueError(f"No team found for '{name}'")
    return res["results"][0]["id"]