BASE_OFFSET = 330000
LOCATION_OFFSET = 3300

# Deepest region level in regions.json and the highest gear level the game goes to
MAX_GEAR_LEVEL = 33

# Id space reserved per shop has to stay in sync with the ranges of LocationPerShop and ExtraLocationPerShop
MAX_SHOP_SLOT = 8

# Shop get their own range so adding a location never shifts ID. (unless if we have more than 10k location which is huge)
SHOP_ID_BASE = 10_000

# Reserved even if shop don't have fight / extra items
SHOP_ID_RESERVED = MAX_SHOP_SLOT * 2 + 1

# Shops whose slots are always EXCLUDED
# Noco : can disappear after finishing FW
EXCLUDED_SHOPS = frozenset({"Noco"})

# The Endless Tower is one region; each check in it has its own gear level
# Every check here only ever gets filler: the canvases need five characters, which logic can't promise early
FILLER_ONLY_REGIONS = frozenset({"The Chosen Path"})
# Journals the guides place differently, or that can be missed for good (Fracture Survivor needs the prologue's
# Old Key): they only hold filler until their spot is confirmed
FILLER_ONLY_JOURNALS = frozenset({
    "Old Lumiere: Journal - Fracture Survivor",
    "World Map: Journal - Expedition 37",
    "World Map: Journal - Expedition 43",
    "World Map: Journal - Expedition 47",
    "World Map: Journal - Expedition 64",
    "World Map: Journal - Julie Search and Rescue",
    "World Map: Journal - Verso",
})

TOWER_REGION = "Endless Tower"
TOWER_CLIFF_LOCATION = "World Map: Sky - Cliff near Endless Tower"
TOWER_CLIFF_REGION = "WM: Cliff near Endless Tower"
TOWER_STAIRCASE_LOCATION = "Endless Tower: Underneath the right staircase"
# The way in from the world map. The Endless Tower Warp skips it, but not for the superbosses
TOWER_SKY_ENTRANCE = "WM: Sky -> Endless Tower"

# goal name -> region that has to be reachable to win
GOAL_REGIONS = {
    "paintress": "The Monolith",
    "curator": "Lumiere",
    "painted_love": TOWER_REGION,
    "simon": "Renoir's Drafts",
    "clea": "Flying Manor",
    "osquio": "Verso's Drafts"
}

# Goals inside a region that also need a gear level: Painted Love is fought on the tower's stage 11
GOAL_LEVELS = {
    "painted_love": 31,
}

# A goal that stops before the endgame caps what gear level the pool can hold
# The goals not listed here go up to MAX_GEAR_LEVEL (which is 33)
GOAL_LEVEL_CAPS = {
    "paintress": 15,
    "curator": 16,
    "clea": 28,
}