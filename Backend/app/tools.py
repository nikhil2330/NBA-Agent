from __future__ import annotations

from datetime import datetime
from typing import Optional

from nba_api.stats.static import players, teams
from nba_api.stats.endpoints import (
    scoreboardv3,
    boxscoretraditionalv3,
    playergamelog,
    teamgamelog,
    leaguedashplayerstats,
    leaguedashteamstats,
    playercareerstats,
    commonteamroster,
    boxscorefourfactorsv3,
    boxscoremiscv3,
    boxscoreadvancedv3,
)

from .cache import TTLCache
from .data import PLAYER_ALIASES
from .utils import (
    rank_player,
    call_with_retries,
    parse_date_phrase,
    tables_from_response,
)

_cache = TTLCache(max_items=512)

TTL_PLAYER_SEARCH = 24 * 3600
TTL_TEAM_SEARCH = 24 * 3600
TTL_SCOREBOARD = 45
TTL_BOXSCORE = 120
TTL_PLAYER_GAMELOG = 600
TTL_TEAM_GAMELOG = 600
TTL_LEAGUE_PLAYERS = 900
TTL_LEAGUE_TEAMS = 900
TTL_CAREER = 24 * 3600
TTL_ROSTER = 3600


def _cache_key(prefix: str, *parts) -> str:
    return prefix + ":" + "|".join(str(p) for p in parts)


def search_player(q: str):
    q0 = (q or "").strip().lower()
    if not q0:
        return {"query": q0, "count": 0, "results": []}

    key = _cache_key("player_search", q0)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    qn = PLAYER_ALIASES.get(q0, q0)
    qcount = len(qn.split())

    if qcount > 1:
        results = players.find_players_by_full_name(qn)
    else:
        results = players.find_players_by_full_name(qn)
        results.extend(players.find_players_by_first_name(qn))
        results.extend(players.find_players_by_last_name(qn))
        unique = {}
        for p in results:
            if not p:
                continue
            unique[p["id"]] = p
        results = list(unique.values())

    formatted = [
        {
            "id": p["id"],
            "full_name": p["full_name"],
            "first_name": p["first_name"],
            "last_name": p["last_name"],
            "is_active": p["is_active"],
        }
        for p in results
        if p
    ]
    formatted.sort(key=lambda x: rank_player(x, qn, qcount), reverse=True)

    out = {"query": qn, "count": len(formatted), "results": formatted}
    _cache.set(key, out, TTL_PLAYER_SEARCH)
    return out


def search_team(q: str):
    q0 = (q or "").strip().lower()
    if not q0:
        return {"query": q0, "count": 0, "results": []}

    key = _cache_key("team_search", q0)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    results = teams.find_teams_by_full_name(q0)

    ab = teams.find_team_by_abbreviation(q0.upper())
    if ab is not None:
        results.append(ab)

    results.extend(teams.find_teams_by_city(q0))
    results.extend(teams.find_teams_by_state(q0))
    results.extend(teams.find_teams_by_nickname(q0))

    unique = {}
    for t in results:
        if not t:
            continue
        unique[t["id"]] = t
    results = list(unique.values())

    formatted = [
        {
            "id": t["id"],
            "full_name": t["full_name"],
            "abbreviation": t["abbreviation"],
            "nickname": t["nickname"],
            "city": t["city"],
            "state": t["state"],
            "year_founded": t["year_founded"],
        }
        for t in results
        if t
    ]

    out = {"query": q0, "count": len(formatted), "results": formatted}
    _cache.set(key, out, TTL_TEAM_SEARCH)
    return out


def get_scoreboard(q: str):
    date = parse_date_phrase(q)
    d = datetime.strptime(date, "%Y-%m-%d")
    mmddyyyy = d.strftime("%m/%d/%Y")

    key = _cache_key("scoreboard", date)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return scoreboardv3.ScoreboardV3(game_date=mmddyyyy).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)

    out = {
        "params": {"date": q, "resolved_date": date, "mmddyyyy": mmddyyyy},
        "tables": tables,
        "data": data,
    }
    _cache.set(key, out, TTL_SCOREBOARD)
    return out


def get_boxscore(game_id: str):
    key = _cache_key("boxscore_trad", game_id)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return boxscoretraditionalv3.BoxScoreTraditionalV3(
            game_id=game_id,
            start_period=1,
            end_period=10,
        ).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)
    out = {"params": {"game_id": game_id}, "tables": tables, "data": data}

    _cache.set(key, out, TTL_BOXSCORE)
    return out


def get_boxscore_four_factors(game_id: str):
    key = _cache_key("boxscore_fourfactors", game_id)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return boxscorefourfactorsv3.BoxScoreFourFactorsV3(game_id=game_id, start_period=1, end_period=10).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)
    out = {"params": {"game_id": game_id}, "tables": tables, "data": data}
    _cache.set(key, out, TTL_BOXSCORE)
    return out


def get_boxscore_misc(game_id: str):
    key = _cache_key("boxscore_misc", game_id)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return boxscoremiscv3.BoxScoreMiscV3(game_id=game_id).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)
    out = {"params": {"game_id": game_id}, "tables": tables, "data": data}
    _cache.set(key, out, TTL_BOXSCORE)
    return out


def get_boxscore_advanced(game_id: str):
    key = _cache_key("boxscore_advanced", game_id)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return boxscoreadvancedv3.BoxScoreAdvancedV3(game_id=game_id).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)
    out = {"params": {"game_id": game_id}, "tables": tables, "data": data}
    _cache.set(key, out, TTL_BOXSCORE)
    return out


def get_player_gamelog(player_id: int, season: str = "2025-26", season_type: str = "Regular Season"):
    key = _cache_key("player_gamelog", player_id, season, season_type)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return playergamelog.PlayerGameLog(
            player_id=player_id,
            season=season,
            season_type_all_star=season_type,
        ).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)
    out = {"params": {"player_id": player_id, "season": season, "season_type_all_star": season_type}, "tables": tables, "data": data}
    _cache.set(key, out, TTL_PLAYER_GAMELOG)
    return out


def get_team_gamelog(team_id: int, season: str = "2025-26", season_type: str = "Regular Season"):
    key = _cache_key("team_gamelog", team_id, season, season_type)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return teamgamelog.TeamGameLog(
            team_id=team_id,
            season=season,
            season_type_all_star=season_type,
        ).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)
    out = {"params": {"team_id": team_id, "season": season, "season_type_all_star": season_type}, "tables": tables, "data": data}
    _cache.set(key, out, TTL_TEAM_GAMELOG)
    return out


def get_player_stats(
    season: str = "2025-26",
    season_type: str = "Regular Season",
    per_mode_detailed: str = "PerGame",
    measure_type_detailed_defense: str = "Base",
    player_id: Optional[int] = None,
):
    key = _cache_key("league_players", season, season_type, per_mode_detailed, measure_type_detailed_defense)
    hit = _cache.get(key)
    if hit is None:
        def _call():
            return leaguedashplayerstats.LeagueDashPlayerStats(
                season=season,
                season_type_all_star=season_type,
                per_mode_detailed=per_mode_detailed,
                measure_type_detailed_defense=measure_type_detailed_defense,
            ).get_dict()

        data = call_with_retries(_call, retries=1, sleep=0.25)
        tables = tables_from_response(data)
        hit = {"params": {"season": season, "season_type_all_star": season_type, "per_mode_detailed": per_mode_detailed,
                          "measure_type_detailed_defense": measure_type_detailed_defense, "player_id": None},
               "tables": tables, "data": data}
        _cache.set(key, hit, TTL_LEAGUE_PLAYERS)

    if player_id is None:
        return hit

    data = hit["data"]
    rs0 = (data.get("resultSets") or [{}])[0]
    headers = rs0.get("headers", [])
    rows = rs0.get("rowSet", [])
    if "PLAYER_ID" in headers:
        i = headers.index("PLAYER_ID")
        rs0 = dict(rs0)
        rs0["rowSet"] = [r for r in rows if r[i] == player_id]
        data = dict(data)
        data["resultSets"] = [rs0] + list((hit["data"].get("resultSets") or [])[1:])

    tables = tables_from_response(data)
    return {"params": {**hit["params"], "player_id": player_id}, "tables": tables, "data": data}


def get_team_stats(
    season: str = "2025-26",
    season_type: str = "Regular Season",
    measure_type_detailed_defense: str = "Base",
    per_mode_detailed: str = "PerGame",
    team_id: Optional[int] = None,
):
    key = _cache_key("league_teams", season, season_type, per_mode_detailed, measure_type_detailed_defense)
    hit = _cache.get(key)
    if hit is None:
        def _call():
            return leaguedashteamstats.LeagueDashTeamStats(
                season=season,
                season_type_all_star=season_type,
                measure_type_detailed_defense=measure_type_detailed_defense,
                per_mode_detailed=per_mode_detailed,
            ).get_dict()

        data = call_with_retries(_call, retries=1, sleep=0.25)
        tables = tables_from_response(data)
        hit = {"params": {"season": season, "season_type_all_star": season_type,
                          "measure_type_detailed_defense": measure_type_detailed_defense,
                          "team_id": None, "per_mode_detailed": per_mode_detailed},
               "tables": tables, "data": data}
        _cache.set(key, hit, TTL_LEAGUE_TEAMS)

    if team_id is None:
        return hit

    data = hit["data"]
    rs0 = (data.get("resultSets") or [{}])[0]
    headers = rs0.get("headers", [])
    rows = rs0.get("rowSet", [])
    if "TEAM_ID" in headers:
        i = headers.index("TEAM_ID")
        rs0 = dict(rs0)
        rs0["rowSet"] = [r for r in rows if r[i] == team_id]
        data = dict(data)
        data["resultSets"] = [rs0] + list((hit["data"].get("resultSets") or [])[1:])

    tables = tables_from_response(data)
    return {"params": {**hit["params"], "team_id": team_id}, "tables": tables, "data": data}


def get_player_career_stats(player_id: int, per_mode: str = "PerGame"):
    key = _cache_key("player_career", player_id, per_mode)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return playercareerstats.PlayerCareerStats(player_id=player_id, per_mode36=per_mode).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)

    picked = {
        "CareerTotalsRegularSeason": tables.get("CareerTotalsRegularSeason"),
        "CareerTotalsPostSeason": tables.get("CareerTotalsPostSeason"),
        "SeasonTotalsRegularSeason": tables.get("SeasonTotalsRegularSeason"),
        "SeasonTotalsPostSeason": tables.get("SeasonTotalsPostSeason"),
        "SeasonRankingsRegularSeason": tables.get("SeasonRankingsRegularSeason"),
        "SeasonRankingsPostSeason": tables.get("SeasonRankingsPostSeason"),
        "CareerRankingsRegularSeason": tables.get("CareerRankingsRegularSeason"),
        "CareerRankingsPostSeason": tables.get("CareerRankingsPostSeason"),
    }
    out = {"params": {"player_id": player_id, "per_mode": per_mode}, "tables": picked, "data": data}
    _cache.set(key, out, TTL_CAREER)
    return out


def get_team_roster(team_id: int, season: str = "2025-26"):
    key = _cache_key("team_roster", team_id, season)
    hit = _cache.get(key)
    if hit is not None:
        return hit

    def _call():
        return commonteamroster.CommonTeamRoster(team_id=team_id, season=season).get_dict()

    data = call_with_retries(_call, retries=1, sleep=0.25)
    tables = tables_from_response(data)

    picked = {"CommonTeamRoster": tables.get("CommonTeamRoster"), "Coaches": tables.get("Coaches")}
    out = {"params": {"team_id": team_id, "season": season}, "tables": picked, "data": data}
    _cache.set(key, out, TTL_ROSTER)
    return out