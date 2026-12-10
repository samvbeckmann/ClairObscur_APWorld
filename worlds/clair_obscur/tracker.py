"""
Universal Tracker map tab integration.

Data storage keys the mod writes ({player} is the slot number):
- "{player}-coe33-currentLocation": the area name on every level change ("SpringMeadows", "WorldMap", ...).
  Used for auto tabbing.
- "{player}-coe33-position": {"level": "<level asset name>", "x": int, "y": int, "z": int}, Unreal world units,
  sent about once a second while the player moves. Used for the "you are here" icon.

data/ut_map_calibration.json turns a level's world x/y into pixels on the PopTracker maps it's drawn on:
    {"<level asset>": [{"map": "<maps.json name>", "matrix": [a, b, c, d, tx, ty], "size": [w, h], ...}, ...]}
    px = a*x + b*y + tx,  py = c*x + d*y + ty
Each level is drawn on one map. "size" is the map image's size:
positions outside it aren't on that map.
It's fitted by tools/fit_map_calibration.py from the flags the mod records.
"""
import json
import pkgutil
from typing import Any

POSITION_KEY = "{player}-coe33-position"
CURRENT_LOCATION_KEY = "{player}-coe33-currentLocation"
# Universal Tracker's glitched-logic item: being under-levelled for an area shows its checks as sequence breaks
SEQUENCE_BREAK = "Sequence Break"

# Items that are in logic but never physically required: without them a check is a sequence break
SOFT_ITEMS = frozenset({"Painted Power"})


def item_rule(item: str, amount: int, player: int):
    """
    Access rule for needing `amount` of `item`. A soft item can be stood in for by the Sequence Break item
    """
    if item in SOFT_ITEMS:
        return lambda state: state.has(item, player, amount) or state.has(SEQUENCE_BREAK, player)
    return lambda state: state.has(item, player, amount)
PLAYER_ICON = "images/items/maelle.png"

# The order of the PopTracker pack's maps/maps.json: UT tabs by index
MAP_ORDER = [
    "Continent", "Spring Meadows", "Flying Waters",
    "Ancient Sanctuary", "Gestral Village", "Esquie's Nest", "Stone Wave Cliffs", "Forgotten Battlefield",
    "Monoco's Station", "Old Lumiere", "Visages", "Sirene", "The Monolith", "Lumiere", "Yellow Harvest",
    "Stone Wave Cliffs Cave", "Crimson Forest", "Flying Manor", "Frozen Hearts", "Reacher", "Renoir's Draft",
    "Verso's Drafts", "Camp", "Crushing Cavern", "Dark Shores", "Endless Night Sanctuary", "Falling Leaves",
    "Manor", "Sinister Cave",
]
MAP_INDEX = {name: i for i, name in enumerate(MAP_ORDER)}

# currentLocation values -> map (from the pack's autotab mapping)
AREA_MAPS = {
    "SpringMeadows": "Spring Meadows",
    "GoblusLair": "Flying Waters",
    "AncientSanctuary": "Ancient Sanctuary",
    "SideLevel_RedForest": "Crimson Forest",
    "EsquieNest": "Esquie's Nest",
    "SideLevel_OrangeForest": "Falling Leaves",
    "SideLevel_CleasFlyingHouse": "Flying Manor",
    "ForgottenBattlefield": "Forgotten Battlefield",
    "SidelLevel_FrozenHearts": "Frozen Hearts",
    "GestralVillage": "Gestral Village",
    "MonocoStation": "Monoco's Station",
    "Lumiere": "Lumiere",
    "Monolith_Interior_PaintressIntro": "The Monolith",
    "Monolith_Interior_Climb": "The Monolith",
    "OldLumiere": "Old Lumiere",
    "SideLevel_Reacher": "Reacher",
    "SideLevel_AxonPath": "Renoir's Draft",
    "SmallLevel_SimonArea": "Renoir's Draft",
    "SeaCliff": "Stone Wave Cliffs",
    "Sirene": "Sirene",
    "SideLevel_TwilightSanctuary": "Endless Night Sanctuary",
    "Visages": "Visages",
    "SideLevel_YellowForest": "Yellow Harvest",
    "SideLevel_DarkShores": "Dark Shores",
    "SideLevel_VersosDraft": "Verso's Drafts",
    "Manor": "Manor",
    "Camps": "Camp",
}


def _load_calibration() -> dict[str, list[dict]]:
    try:
        raw = pkgutil.get_data(__name__.rsplit(".", 1)[0], "data/ut_map_calibration.json")
    except (OSError, ValueError):
        return {}
    return json.loads(raw) if raw else {}


CALIBRATION = _load_calibration()


def map_page_index(data: Any) -> int:
    """currentLocation -> map tab; -1 keeps the current tab"""
    return MAP_INDEX.get(AREA_MAPS.get(data, ""), -1)


def world_to_map(level: str, x: float, y: float, map_name: str) -> tuple[int, int] | None:
    """The pixel a world position falls on in a map, if the level is calibrated for it and it's on the image"""
    for cal in CALIBRATION.get(level, []):
        if cal["map"] != map_name:
            continue
        a, b, c, d, tx, ty = cal["matrix"]
        px, py = round(a * x + b * y + tx), round(c * x + d * y + ty)
        width, height = cal.get("size", (None, None))
        if px < 0 or py < 0 or (width is not None and (px >= width or py >= height)):
            return None
        return px, py
    return None


def location_icon_coords(index: int, data: Any) -> tuple[int, int, str] | None:
    """The player icon on the shown map, or None when the player isn't on it"""
    if not isinstance(data, dict) or not isinstance(index, int) or not 0 <= index < len(MAP_ORDER):
        return None
    try:
        spot = world_to_map(data["level"], float(data["x"]), float(data["y"]), MAP_ORDER[index])
    except (KeyError, TypeError, ValueError):
        return None
    if spot is None:
        return None
    return spot[0], spot[1], PLAYER_ICON


tracker_world = {
    "external_pack_key": "ut_poptracker_path",
    "map_page_maps": ["maps/maps.json"],
    "map_page_locations": [],
    "map_page_setting_key": CURRENT_LOCATION_KEY,
    "map_page_index": map_page_index,
    "location_setting_key": POSITION_KEY,
    "location_icon_coords": location_icon_coords,
}
