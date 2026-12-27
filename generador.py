
import json
import time
import uuid
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime, timezone

MIN_PLAYERS = 100
MAX_PAGES_PER_SEARCH = 3
OUTPUT_FILE = "catalog.json"

CATEGORIES = {
    "Adventure": ["adventure", "obby"],
    "Simulation": ["simulation", "tycoon"],
    "Roleplay": ["roleplay", "brookhaven"],
    "Horror": ["horror", "survive"],
    "Fighting": ["fighting", "battlegrounds"],
    "RPG": ["anime rpg", "dungeon"],
    "Racing": ["racing", "car"],
    "Other": ["fun games", "popular games"]
}


def get_json(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "RandomRoblox/1.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def find_universe_ids(data):
    """Busca IDs de experiencias dentro de la respuesta de Roblox."""
    found = set()

    def walk(item):
        if isinstance(item, dict):
            value = item.get("universeId") or item.get("universeID")

            if value is not None:
                try:
                    found.add(int(value))
                except (TypeError, ValueError):
                    pass

            for child in item.values():
                walk(child)

        elif isinstance(item, list):
            for child in item:
                walk(child)

    walk(data)
    return found


def search_games(keyword):
    session_id = str(uuid.uuid4())
    page_token = ""
    universe_ids = set()

    for _ in range(MAX_PAGES_PER_SEARCH):
        params = {
            "searchQuery": keyword,
            "sessionId": session_id,
            "pageType": "all",
            "pageToken": page_token
        }

        url = (
            "https://apis.roblox.com/search-api/omni-search?"
            + urllib.parse.urlencode(params)
        )

        try:
            data = get_json(url)
        except Exception as error:
            print(f"Error buscando '{keyword}': {error}")
            break

        universe_ids.update(find_universe_ids(data))
        page_token = data.get("nextPageToken", "")

        if not page_token:
            break

        time.sleep(1)

    return universe_ids


def get_game_details(universe_ids):
    games = []

    ids = list(universe_ids)

    for start in range(0, len(ids), 50):
        batch = ids[start:start + 50]
        url = (
            "https://games.roblox.com/v1/games?universeIds="
            + ",".join(map(str, batch))
        )

        try:
            data = get_json(url)
            games.extend(data.get("data", []))
        except Exception as error:
            print(f"Error consultando experiencias: {error}")

        time.sleep(1)

    return games


def main():
    collected = {}

    for category, keywords in CATEGORIES.items():
        for keyword in keywords:
            print(f"\nBuscando: {keyword} ({category})")

            ids = search_games(keyword)
            print(f"  IDs encontrados: {len(ids)}")

            details = get_game_details(ids)

            for game in details:
                if game.get("playing", 0) < MIN_PLAYERS:
                    continue

                place_id = game.get("rootPlaceId")
                universe_id = game.get("id")

                if not place_id or not universe_id:
                    continue

                collected[str(place_id)] = {
                    "name": game.get("name", "Unknown"),
                    "placeId": place_id,
                    "universeId": universe_id,
                    "playing": game.get("playing", 0),
                    "visits": game.get("visits", 0),
                    "category": category,
                    "url": f"https://www.roblox.com/games/{place_id}"
                }

            print(f"  Experiencias válidas acumuladas: {len(collected)}")

    catalog = {
        "version": 1,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "minimumPlayers": MIN_PLAYERS,
        "games": sorted(
            collected.values(),
            key=lambda game: game["playing"],
            reverse=True
        )
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(catalog, file, ensure_ascii=False, indent=2)

    print("\n------------------------------")
    print(f"Total de experiencias: {len(collected)}")
    print(f"Archivo creado: {OUTPUT_FILE}")
    print("------------------------------")


if __name__ == "__main__":
    main()
