
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from app.chat_router import run_chat_det
from fastapi.responses import PlainTextResponse
from pathlib import Path

from app.tools import (
    get_player_career_stats,
    get_player_gamelog,
    get_player_stats,
    get_team_gamelog,
    get_team_roster,
    get_team_stats,
    search_player,
    search_team,
    get_scoreboard,
    get_boxscore,
    get_boxscore_four_factors,
    get_boxscore_misc,
    get_boxscore_advanced,
)
from app.services import get_game_id
from app.utils import parse_matchup

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/kb/glossary", response_class=PlainTextResponse)
def kb_glossary():
    p = Path("app/kb/nba_glossary.md")
    if not p.exists():
        return "# NBA Glossary\n\nMissing file: app/kb/nba_glossary.md\n"
    return p.read_text(encoding="utf-8")

@app.get("/tools/players/search")
def player_search(name: str = Query(...)):
    return search_player(name)

@app.get("/tools/teams/search")
def team_search(name: str = Query(...)):
    return search_team(name)

@app.get("/tools/players/resolve")
def player_resolve(name: str = Query(...), limit: int = 5):
    res = search_player(name)
    candidates = res["results"][: max(1, min(limit, 25))]
    best = candidates[0] if candidates else None
    return {
        "query": name,
        "best": best,
        "ambiguous": len(candidates) > 1,
        "candidates": candidates,
    }

@app.get("/tools/teams/resolve")
def team_resolve(name: str = Query(...), limit: int = 5):
    res = search_team(name)
    candidates = res["results"][: max(1, min(limit, 25))]
    best = candidates[0] if candidates else None
    return {
        "query": name,
        "best": best,
        "ambiguous": len(candidates) > 1,
        "candidates": candidates,
    }

@app.get("/tools/scoreboard")
def scoreboard(date: str = Query(..., description="YYYY-MM-DD or natural date phrase")):
    return get_scoreboard(date)

@app.get("/tools/games/resolve")
def resolve_game(date: str, team1: str | None = None, team2: str | None = None):
    return {"date": date, "matches": get_game_id(date, team1, team2)}

@app.get("/tools/games/resolve_matchup")
def resolve_game_matchup(date: str, matchup: str):
    team1, team2 = parse_matchup(matchup)
    return {
        "date": date,
        "matchup": matchup,
        "parsed": {"team1": team1, "team2": team2},
        "matches": get_game_id(date, team1, team2),
    }

@app.get("/tools/games/{game_id}/boxscore")
def boxscore(game_id: str):
    try:
        return get_boxscore(game_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Boxscore fetch failed for {game_id}: {e}")

@app.get("/tools/games/{game_id}/boxscore/fourfactors")
def boxscore_four_factors(game_id: str):
    try:
        return get_boxscore_four_factors(game_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Boxscore fetch failed for {game_id}: {e}")

@app.get("/tools/games/{game_id}/boxscore/misc")
def boxscore_misc(game_id: str):
    try:
        return get_boxscore_misc(game_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Boxscore fetch failed for {game_id}: {e}")

@app.get("/tools/games/{game_id}/boxscore/advanced")
def boxscore_advanced(game_id: str):
    try:
        return get_boxscore_advanced(game_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Boxscore fetch failed for {game_id}: {e}")


@app.get("/tools/players/{player_id}/gamelog")
def player_gamelog(
    player_id: int,
    season: str = "2025-26",
    season_type: str = "Regular Season",
):
    return get_player_gamelog(player_id, season, season_type)

@app.get("/tools/teams/{team_id}/gamelog")
def team_gamelog(
    team_id: int,
    season: str = "2025-26",
    season_type: str = "Regular Season",
):
    return get_team_gamelog(team_id, season, season_type)


@app.get("/tools/league/players")
def league_players(
    season: str = "2025-26",
    season_type: str = "Regular Season",
    per_mode_detailed: str = "PerGame",
    measure_type_detailed_defense: str = "Base",
    player_id: int | None = None,
):
    return get_player_stats(
        season=season,
        season_type=season_type,
        per_mode_detailed=per_mode_detailed,
        measure_type_detailed_defense=measure_type_detailed_defense,
        player_id=player_id,
    )

@app.get("/tools/league/teams")
def league_teams(
    season: str = "2025-26",
    season_type: str = "Regular Season",
    measure_type_detailed_defense: str = "Base",
    per_mode_detailed: str = "PerGame",
    team_id: int | None = None,
):
    return get_team_stats(
        season=season,
        season_type=season_type,
        measure_type_detailed_defense=measure_type_detailed_defense,
        per_mode_detailed=per_mode_detailed,
        team_id=team_id,
    )

@app.get("/tools/players/{player_id}/career")
def player_career_stats(player_id: int, per_mode: str = "PerGame"):
    return get_player_career_stats(player_id, per_mode=per_mode)

@app.get("/tools/teams/{team_id}/roster")
def team_roster(team_id: int, season: str = "2025-26"):
    return get_team_roster(team_id, season=season)

@app.post("/chat")
def chat(payload: dict):
    message = payload.get("message", "")
    history = payload.get("history")
    return run_chat_det(message, history=history)