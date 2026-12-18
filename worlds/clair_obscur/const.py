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
# Journals that can be missed for good only hold filler. None are left: Fracture Survivor needs the Old Key, which
# is an item. The world map journals the guides disagreed on (Expeditions 37, 43, 47 and 64, Verso,
# Julie Search and Rescue) were confirmed by pickups in Dec 2026 and are normal checks.
FILLER_ONLY_JOURNALS: frozenset[str] = frozenset()

# Rewards for handing a quest item to a friendly Nevron or Gestral: they can be missed (kill the Nevron first,
# or finish Act 1 before Karatom's fight), so they only hold filler
FILLER_ONLY_TYPES = frozenset({"Quest Reward"})

# Only gates a check when journals are locations
OLD_KEY = "Old Key"

TOWER_REGION = "Endless Tower"
TOWER_STAIRCASE_LOCATION = "Endless Tower: Underneath the right staircase"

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