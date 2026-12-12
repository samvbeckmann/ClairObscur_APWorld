"""
Compare the apworld's logic (what Universal Tracker shows) with the PopTracker pack's, check by check.

For random item states, each AP location gets a level from both sides:
  apworld: 6 in logic, 5 only with the Sequence Break item, 0 unreachable
  pack:    the AccessibilityLevel of its section, computed by running the pack's own Lua
           (logic.lua, archipelago.lua's apply_slot_data and incrementItem) under a mocked Tracker
Run from the apworld folder: PYTHONPATH=. python worlds/clair_obscur/tools/compare_with_pack.py <pack dir> <out.json> [states] [lua]
FORCE="Item;Item" gives those items in every state.
"""
import glob
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict

from BaseClasses import CollectionState
from test.general import setup_multiworld
from worlds.clair_obscur import ClairObscurWorld
from worlds.clair_obscur.tracker import SEQUENCE_BREAK

PACK = sys.argv[1]
OUT = sys.argv[2]
N_STATES = int(sys.argv[3]) if len(sys.argv) > 3 else 150
LUA = sys.argv[4] if len(sys.argv) > 4 else "lua"
import os
FORCE = [x for x in os.environ.get("FORCE", "").split(";") if x]
# REAL_OPTIONS=<json of slot_data["options"]> and REAL_ITEMS=<file, one received item id per line> compare one fixed
# state (a real save) instead of random ones.
REAL_OPTIONS = os.environ.get("REAL_OPTIONS")
REAL_ITEMS = os.environ.get("REAL_ITEMS")
if REAL_OPTIONS:
    N_STATES = 1

OPTION_SETS = {
    "everything": {"goal": ["simon"], "exclude_endgame_locations": "included", "exclude_endless_tower": "included",
                   "exclude_superbosses": "included", "shopsanity": True, "fighting_merchant": True, "area_logic": "no_logic", "char_shuffle": False,
                   "gestral_shuffle": False, "shuffle_free_aim": True, "gestral_beach_rewards": "included",
                   "journal_locations": True},
    "gestral_shuffle": {"goal": ["simon"], "exclude_endgame_locations": "included", "exclude_endless_tower": "included",
                        "exclude_superbosses": "included", "shopsanity": True, "gestral_shuffle": True, "area_logic": "no_logic", "char_shuffle": False,
                        "shuffle_free_aim": False, "endless_tower_warp": True},
    # The fill's pacing gates: party size and area tickets at the sea crossings
    "pacing_normal": {"goal": ["simon"], "exclude_endgame_locations": "included", "exclude_endless_tower": "included",
                      "exclude_superbosses": "included", "area_logic": "normal", "char_shuffle": True},
    "pacing_no_party": {"goal": ["simon"], "exclude_endgame_locations": "included", "exclude_endless_tower": "included",
                        "exclude_superbosses": "included", "area_logic": "normal", "char_shuffle": True,
                        "party_size_logic": False},
    "pacing_hard": {"goal": ["simon"], "exclude_endgame_locations": "included", "exclude_endless_tower": "included",
                    "exclude_superbosses": "included", "area_logic": "hard", "char_shuffle": True},
    # The warp with the tower left out: only the staircase chest stays, and the cliff chest is free
    "tower_excluded_warp": {"goal": ["simon"], "exclude_endgame_locations": "included",
                            "exclude_endless_tower": "excluded", "exclude_superbosses": "excluded",
                            "endless_tower_warp": True},
}


def lua_value(v):
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (list, tuple)):
        return "{" + ",".join(lua_value(x) for x in v) + "}"
    if isinstance(v, dict):
        return "{" + ",".join(f"[{lua_value(k)}]={lua_value(x)}" for k, x in v.items()) + "}"
    if hasattr(v, "value"):
        return lua_value(v.value)
    return lua_value(str(v))


def load_pack_sections():
    """Every logic section: full id 'Location/Section' -> list of rule lists to AND (parents first)"""
    sections = {}

    def walk(node, chain):
        if isinstance(node, list):
            for child in node:
                walk(child, chain)
            return
        if not isinstance(node, dict):
            return
        own = node.get("access_rules") or []
        here = chain + ([own] if own else [])
        name = node.get("name")
        for section in node.get("sections", []):
            if "ref" in section:
                continue
            rules = section.get("access_rules") or []
            sections[f"{name}/{section.get('name')}"] = here + ([rules] if rules else [])
        for child in node.get("children", []):
            walk(child, here)

    for f in glob.glob(f"{PACK}/locations/**/*.json", recursive=True):
        if "raw_" in f:
            continue
        walk(json.load(open(f, encoding="utf-8-sig")), [])
    return sections


def load_location_mapping():
    text = open(f"{PACK}/scripts/autotracking/location_mapping.lua", encoding="utf-8").read()
    mapping = defaultdict(list)
    for loc_id, body in re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\}", text, re.S):
        mapping[int(loc_id)] += re.findall(r'"@([^"]+)"', body)
    return mapping


def load_items():
    defs = []

    def walk(node):
        if isinstance(node, list):
            for c in node:
                walk(c)
        elif isinstance(node, dict) and "type" in node and ("codes" in node or "stages" in node):
            defs.append({
                "type": node["type"],
                "codes": [c.strip() for c in node.get("codes", "").split(",") if c.strip()],
                "stages": [[c.strip() for c in s.get("codes", "").split(",") if c.strip()]
                           for s in node.get("stages", [])],
                "inherit": [s.get("inherit_codes", True) for s in node.get("stages", [])],
                "allow_disabled": node.get("allow_disabled", True),
                "stage": node.get("initial_stage_idx", 0),
                "active": node.get("initial_active_state", False),
                "count": node.get("initial_quantity", 0),
            })
    for f in glob.glob(f"{PACK}/items/*.json"):
        walk(json.load(open(f, encoding="utf-8-sig")))
    return defs


LUA_HARNESS = r"""
local PACK, ITEM_DEFS, SECTIONS, STATES, SLOT = ...
AccessibilityLevel = {None=0, Partial=1, Inspect=3, SequenceBreak=5, Normal=6, Cleared=7}
Highlight = {None=0}
PopVersion = "0.36.0"
AUTOTRACKER_ENABLE_DEBUG_LOGGING_AP = false
AUTOTRACKER_ENABLE_ITEM_TRACKING = true
local noop = function() end
ScriptHost = {LoadScript = function(self, path) dofile(PACK .. "/" .. path) end, AddWatchForCode = noop, AddOnFrameHandler = noop}
Archipelago = setmetatable({PlayerNumber = 1}, {__index = function() return noop end})
AutoTracker = {GetConnectionState = function() return 0 end}
print = noop

local objects, by_code = {}, {}
local function reset_items()
  objects, by_code = {}, {}
  for _, d in ipairs(ITEM_DEFS) do
    local o = {def = d, Active = d.active, CurrentStage = d.stage, AcquiredCount = d.count, Increment = 1, Type = d.type}
    if d.type == "progressive" and not d.allow_disabled then o.Active = true end
    table.insert(objects, o)
    for _, c in ipairs(d.codes) do by_code[c] = by_code[c] or o end
    for _, s in ipairs(d.stages) do for _, c in ipairs(s) do by_code[c] = by_code[c] or o end end
  end
end

local function provides(o, code)
  local d = o.def
  if d.type == "consumable" then
    for _, c in ipairs(d.codes) do if c == code then return o.AcquiredCount end end
    return 0
  end
  if not o.Active then return 0 end
  for _, c in ipairs(d.codes) do if c == code then return 1 end end
  if d.type == "progressive" then
    local cur = o.CurrentStage + 1
    for i = cur, 1, -1 do
      for _, c in ipairs(d.stages[i] or {}) do if c == code then return 1 end end
      if i < cur and d.inherit[i + 1] == false then break end
    end
  end
  return 0
end

Tracker = {
  FindObjectForCode = function(self, code)
    if code:sub(1, 1) == "@" then return nil end
    return by_code[code]
  end,
  ProviderCountForCode = function(self, code)
    local n = 0
    for _, o in ipairs(objects) do n = n + provides(o, code) end
    return n
  end,
}
reset_items()
dofile(PACK .. "/scripts/utils.lua")
dofile(PACK .. "/scripts/logic/logic.lua")
dofile(PACK .. "/scripts/autotracking/archipelago.lua")

local cache
local function split(s, sep)
  local out = {}
  for part in (s .. sep):gmatch("(.-)" .. sep:gsub("%p", "%%%0")) do table.insert(out, part) end
  return out
end
local function trim(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end

local eval_section
local function call(term)
  local parts = split(term, "|")
  local f = _G[parts[1]]
  if not f then error("no function " .. parts[1]) end
  return f(table.unpack(parts, 2))
end
local function eval_term(t)
  if t:sub(1, 1) == "[" then
    local inner = eval_term(t:sub(2, -2))
    return math.max(inner, 5)
  end
  if t:sub(1, 1) == "{" then
    local inner = eval_term(t:sub(2, -2))
    return inner >= 5 and inner or 3
  end
  if t:sub(1, 2) == "^$" then
    local r = call(t:sub(3))
    if r == true then return 6 elseif r == false or r == nil then return 0 end
    return r
  end
  local need = 1
  local base, cnt = t:match("^(.*):(%d+)$")
  if base then t = base; need = tonumber(cnt) end
  if t:sub(1, 1) == "$" then
    local r = call(t:sub(2))
    if r == true then return 6 elseif r == false or r == nil then return 0 end
    return (r >= need) and 6 or 0
  end
  if t:sub(1, 1) == "@" then return eval_section(t:sub(2)) end
  return (Tracker:ProviderCountForCode(t) >= need) and 6 or 0
end
local function eval_list(rules)
  if #rules == 0 then return 6 end
  local best = 0
  for _, r in ipairs(rules) do
    local lvl = 6
    for _, t in ipairs(split(r, ",")) do
      t = trim(t)
      if t ~= "" then lvl = math.min(lvl, eval_term(t)) end
    end
    best = math.max(best, lvl)
  end
  return best
end
eval_section = function(id)
  if cache[id] then return cache[id] end
  local chain = SECTIONS[id]
  if not chain then return -1 end
  local lvl = 6
  for _, rules in ipairs(chain) do lvl = math.min(lvl, eval_list(rules)) end
  cache[id] = lvl
  return lvl
end

local out = {}
for si, state in ipairs(STATES) do
  reset_items()
  apply_slot_data(SLOT)
  for _, item_id in ipairs(state.items) do
    local m = ITEM_MAPPING[item_id]
    if m then incrementItem(m[1], m[2], m[3] or 1) end
  end
  cache = {}
  local row = {}
  for _, id in ipairs(state.sections) do
    local ok, lvl = pcall(eval_section, id)
    table.insert(row, ok and tostring(lvl) or ("E:" .. tostring(lvl):gsub("[\n,]", " ")))
  end
  table.insert(out, table.concat(row, ","))
end
io.write(table.concat(out, "\n"))
"""


def ap_level(loc, state, broken):
    if loc.can_reach(state):
        return 6
    if loc.can_reach(broken):
        return 5
    return 0


def run(label, options, sections, mapping, item_defs, rng):
    mw = setup_multiworld(ClairObscurWorld, seed=7, options=options)
    world = mw.worlds[1]
    if REAL_ITEMS:
        # Like Universal Tracker: the server's received items include the starting inventory
        mw.precollected_items[1] = [it for it in mw.precollected_items[1] if it.code is None]
        mw.state = CollectionState(mw)
    slot = world.fill_slot_data()
    pool = list(mw.get_items())
    by_name = defaultdict(list)
    for it in pool:
        by_name[it.name].append(it)
    locs = [l for l in mw.get_locations(1) if l.address is not None]
    pairs = []  # (location, section id)
    missing = []
    for l in locs:
        ids = mapping.get(l.address, [])
        if not ids:
            missing.append(l.name)
        for sid in ids:
            pairs.append((l, sid))
    section_ids = sorted({sid for _, sid in pairs})

    states, ap_rows, summaries = [], [], []
    names = sorted(by_name)
    for i in range(N_STATES):
        p = rng.choice([0.2, 0.4, 0.6, 0.8])
        chosen = [it for f in FORCE for it in by_name[f]]
        if REAL_ITEMS:
            chosen = [world.create_item(world.item_id_to_name[int(x)])
                      for x in open(REAL_ITEMS).read().split() if int(x) in world.item_id_to_name]
            names = []
        for name in names:
            if name in FORCE:
                continue
            items = by_name[name]
            if len(items) == 1:
                if rng.random() < p:
                    chosen += items
            else:
                chosen += items[:rng.randint(0, len(items))]
        state = CollectionState(mw)
        for it in chosen:
            state.collect(it, True)
        state.sweep_for_advancements()
        broken = state.copy()
        broken.collect(world.create_item(SEQUENCE_BREAK), True)
        broken.sweep_for_advancements()
        ap_rows.append({l.name: ap_level(l, state, broken) for l in locs})
        # The pack gets the starting inventory from the server like any other received item
        ids = [it.code for it in list(mw.precollected_items[1]) + chosen if it.code is not None]
        states.append({"items": ids, "sections": section_ids})
        summaries.append(dict(Counter(it.name for it in chosen if it.advancement)))

    lua_file = OUT + f".{label}.lua"
    with open(lua_file, "w", encoding="utf-8") as fh:
        fh.write("local args = {" + ",".join([
            lua_value(PACK), lua_value(item_defs), lua_value(sections), lua_value(states), lua_value(slot)]) + "}\n")
        fh.write("local chunk = load(" + json.dumps(LUA_HARNESS, ensure_ascii=False) + ")\nchunk(table.unpack(args))\n")
    res = subprocess.run([LUA, lua_file], capture_output=True, text=True, cwd=PACK)
    if res.returncode != 0:
        raise SystemExit(res.stderr)
    pack_rows = [line.split(",") for line in res.stdout.splitlines()]
    col = {sid: i for i, sid in enumerate(section_ids)}

    results = defaultdict(lambda: {"pairs": Counter(), "examples": []})
    for si in range(N_STATES):
        for l, sid in pairs:
            a = ap_rows[si][l.name]
            pv = pack_rows[si][col[sid]]
            key = f"{l.name} || {sid}"
            r = results[key]
            r["pairs"][f"ap{a}/pack{pv}"] += 1
            if str(a) != pv and len(r["examples"]) < 3:
                r["examples"].append({"ap": a, "pack": pv, "items": summaries[si]})
    out = {}
    for key, r in results.items():
        if any(k.split("/")[0][2:] != k.split("/")[1][4:] for k in r["pairs"]):
            out[key] = {"pairs": dict(r["pairs"]), "examples": r["examples"]}
    return {"disagreements": out, "unmapped_ap_locations": missing,
            "pack_sections_missing": [s for s in section_ids if s not in sections]}


def main():
    rng = random.Random(1)
    sections = load_pack_sections()
    mapping = load_location_mapping()
    item_defs = load_items()
    report = {}
    option_sets = OPTION_SETS
    if REAL_OPTIONS:
        option_sets = {"real": json.load(open(REAL_OPTIONS))}
    for label, options in option_sets.items():
        report[label] = run(label, options, sections, mapping, item_defs, rng)
        print(label, len(report[label]["disagreements"]), "disagreeing,",
              len(report[label]["unmapped_ap_locations"]), "unmapped,",
              len(report[label]["pack_sections_missing"]), "missing sections")
    json.dump(report, open(OUT, "w"), indent=1, default=str)


main()
