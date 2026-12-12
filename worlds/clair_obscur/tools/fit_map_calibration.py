"""
Fits the world-to-map calibration used for the tracker's "you are here" icon (see ../tracker.py).

The mod records every spawn point (expedition flag) it sees, with its Unreal world position, in
ClairObscurRandomizer_data/spawn_points.json. The PopTracker pack has a pin for most flags, in map pixels.
Pairing them per level gives reference points, and a similarity transform (scale, rotation, offset,
optionally mirrored) fitted by least squares turns world positions into map pixels.

Usage:
    python fit_map_calibration.py <spawn_points.json> <poptracker pack folder> [output.json]

check_positions.json next to spawn_points.json (where the player stood for each location check) adds more
points, so maps with few flags can be calibrated too. Points far off the fit (a check sent away from its pin)
are dropped.

The output defaults to ../data/ut_map_calibration.json. Levels already calibrated are kept unless refitted.
Each level maps to a list of maps it's drawn on.
"""
import glob
import json
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))

# The world map has no flags. Its entrance spawn points are paired with the continent pins that sit just
# outside each entrance instead: (map, spawn point short name, pin location name)
WORLD_MAP = "Level_WorldMap_Main_V2"
# Only the world map is drawn on it: checks pinned there but sent from inside a level (the Gestral beaches)
# say nothing about that level's own coordinates
CONTINENT_MAP = "Continent"
CONTINENT_ANCHORS = [
    (CONTINENT_MAP, "AbbestCaveEntry", "First Continent - Outside Abbest Cave"),
    (CONTINENT_MAP, "SpringMeadowsEntry", "First Continent - Just outside Spring Meadows"),
    (CONTINENT_MAP, "GestralVillageEntry", "First Continent - Outside Gestral Village"),
    (CONTINENT_MAP, "SmallBourgeon", "First Continent - Just outside The Small Bourgeon"),
    (CONTINENT_MAP, "GestralBeach_1", "First Continent - Outside first Gestral Beach"),
    (CONTINENT_MAP, "GestralTreeCityEntry", "First Continent - Outside Ancient Gestral City"),
    (CONTINENT_MAP, "YellowForestEntry", "First Continent - Paint spike outside Yellow Harvest"),
    (CONTINENT_MAP, "StonewaveCliffsCaveEntry", "First Continent Sea - Paint spike outside Stone Wave Cliffs Cave"),
    (CONTINENT_MAP, "OldLumiereEntry", "Second Continent - Outside Old Lumiere"),
    (CONTINENT_MAP, "CarrouselEntrance", "Second Continent - Outside The Carousel"),
    (CONTINENT_MAP, "SacredRiverEntry", "Second Continent - Outside Sacred River"),
    (CONTINENT_MAP, "ForgottenBattlefieldExit", "West of Forgotten Battlefield exit"),
    (CONTINENT_MAP, "CoastalCaveEntry", "Second Continent - Ruined wall near Coastal Cave"),
]
DEFAULT_OUTPUT = os.path.join(HERE, "..", "data", "ut_map_calibration.json")


def load_pack_pins(pack: str) -> dict[str, tuple[str, float, float]]:
    """Section ref ("Entrance - X/Flag - Y") -> (map name, x, y) for every pinned section"""
    pins: dict[str, tuple[str, float, float]] = {}

    def walk(node: dict) -> None:
        spots = node.get("map_locations") or []
        for section in node.get("sections") or []:
            ref = section.get("ref")
            if ref and spots:
                pins.setdefault(ref, (spots[0]["map"], spots[0]["x"], spots[0]["y"]))
        for child in node.get("children") or []:
            walk(child)

    for path in glob.glob(os.path.join(pack, "locations", "*.json")):
        with open(path, encoding="utf-8-sig") as f:
            for node in json.load(f):
                walk(node)
    return pins


def load_named_pins(pack: str) -> dict[str, tuple[str, float, float]]:
    """Location name -> (map name, x, y), for locations pinned directly (the continent maps)"""
    pins: dict[str, tuple[str, float, float]] = {}

    def walk(node: dict) -> None:
        spots = node.get("map_locations") or []
        if node.get("name") and spots:
            pins.setdefault(node["name"], (spots[0]["map"], spots[0]["x"], spots[0]["y"]))
        for child in node.get("children") or []:
            walk(child)

    for path in glob.glob(os.path.join(pack, "locations", "*.json")):
        with open(path, encoding="utf-8-sig") as f:
            for node in json.load(f):
                walk(node)
    return pins


def load_map_sizes(pack: str) -> dict[str, list[int]]:
    """Map name -> [width, height] of its image, read from the PNG header"""
    import struct
    with open(os.path.join(pack, "maps", "maps.json"), encoding="utf-8-sig") as f:
        maps = json.load(f)
    sizes = {}
    for m in maps:
        try:
            with open(os.path.join(pack, m["img"]), "rb") as img:
                header = img.read(24)
            sizes[m["name"]] = list(struct.unpack(">II", header[16:24]))
        except (OSError, KeyError, struct.error):
            pass
    return sizes


def load_flag_mapping(pack: str) -> dict[tuple[str, str], str]:
    """(level, short flag name) -> section ref"""
    with open(os.path.join(pack, "scripts", "autotracking", "flag_mapping.lua"), encoding="utf-8") as f:
        text = f.read()
    mapping = {}
    for level, flag, target in re.findall(r'\["([^"]+)=>([^"]+)"\]\s*=\s*\{\s*"([^"]*)"', text):
        if target.startswith("@"):
            mapping[(level, flag)] = target[1:]
    return mapping


def fit_similarity(world: list[tuple[float, float]], pixels: list[tuple[float, float]], mirrored: bool):
    """Least-squares fit of px = a*x - s*b*y + tx, py = b*x + s*a*y + ty (s = -1 when mirrored).
    Returns the affine matrix [a, b', c, d, tx, ty] for px = a*x + b'*y + tx, py = c*x + d*y + ty, and the RMS error."""
    s = -1.0 if mirrored else 1.0
    n = len(world)
    mx = sum(p[0] for p in world) / n
    my = sum(p[1] for p in world) / n
    mu = sum(p[0] for p in pixels) / n
    mv = sum(p[1] for p in pixels) / n
    # centred, with y mirrored first when needed: then it's a plain rotation + scale
    sxx = sxy = norm = 0.0
    for (x, y), (u, v) in zip(world, pixels):
        x, y, u, v = x - mx, s * (y - my), u - mu, v - mv
        sxx += x * u + y * v
        sxy += x * v - y * u
        norm += x * x + y * y
    if norm == 0:
        return None, math.inf
    a, b = sxx / norm, sxy / norm
    matrix = [a, -s * b, b, s * a]
    tx = mu - (matrix[0] * mx + matrix[1] * my)
    ty = mv - (matrix[2] * mx + matrix[3] * my)
    matrix += [tx, ty]
    err = 0.0
    for (x, y), (u, v) in zip(world, pixels):
        pu, pv = apply(matrix, x, y)
        err += (pu - u) ** 2 + (pv - v) ** 2
    return matrix, math.sqrt(err / n)


def apply(matrix, x, y):
    a, b, c, d, tx, ty = matrix
    return a * x + b * y + tx, c * x + d * y + ty


def best_fit(world, pixels):
    fits = [fit_similarity(world, pixels, False)]
    if len(world) >= 3:  # two points fit either orientation exactly
        fits.append(fit_similarity(world, pixels, True))
    return min(fits, key=lambda f: f[1])


def entry(map_name, matrix, points, rms, sizes):
    e = {"map": map_name, "matrix": [round(v, 6) for v in matrix], "points": points, "rms_px": round(rms, 1)}
    if map_name in sizes:
        e["size"] = sizes[map_name]
    return e


def agrees_with(anchors: list, world, pixel, floor_px=80.0) -> bool:
    """Whether a check lands near where the anchors alone put it: a few recorded checks are far off"""
    matrix, rms = best_fit([w for w, _ in anchors], [p for _, p in anchors])
    return matrix is not None and math.dist(apply(matrix, *world), pixel) <= max(floor_px, 3 * rms)


def fit_world_map(spawn_points: dict, named_pins: dict, sizes: dict, extra: list | None = None) -> list:
    points = spawn_points.get(WORLD_MAP, {})
    by_map: dict[str, list] = defaultdict(list)
    for map_name, spawn, pin_name in CONTINENT_ANCHORS:
        pos = points.get("Level.SpawnPoint.WorldMap." + spawn)
        pin = named_pins.get(pin_name)
        if pos and pin and pin[0] == map_name:
            by_map[map_name].append(((pos["x"], pos["y"]), (pin[1], pin[2])))
    for map_name, world, pixel in extra or []:  # checks made on the world map
        anchors = by_map.get(map_name, [])
        if len(anchors) >= 2 and not agrees_with(anchors, world, pixel):
            continue
        by_map[map_name].append((world, pixel))
    entries = {}
    for map_name, pairs in by_map.items():
        if len(pairs) < 2:
            continue
        matrix, rms, used = robust_fit([w for w, _ in pairs], [p for _, p in pairs])
        entries[map_name] = entry(map_name, matrix, used, rms, sizes)
        print(f"{WORLD_MAP:42s} -> {map_name:24s} {used} points, rms {rms:6.1f}px")
    return list(entries.values())


def load_location_mapping(pack: str) -> dict[str, str]:
    """AP location id (as a string) -> section ref, from the pack's location_mapping.lua"""
    with open(os.path.join(pack, "scripts", "autotracking", "location_mapping.lua"), encoding="utf-8") as f:
        text = f.read()
    return {lid: ref for lid, ref in re.findall(r'\[(\d+)\]\s*=\s*\{\s*"@([^"]+)"', text)}


def check_pairs(checks: dict, pins: dict, location_mapping: dict) -> dict[str, list]:
    """level -> [(map, world xy, pin xy)] from where the player stood when checking pinned locations"""
    pairs: dict[str, list] = defaultdict(list)
    for level, points in (checks or {}).items():
        for location_id, pos in points.items():
            ref = location_mapping.get(str(location_id))
            pin = pins.get(ref) if ref else None
            if pin:
                pairs[level].append((pin[0], (pos["x"], pos["y"]), (pin[1], pin[2])))
    return pairs


def robust_fit(world, pixels, min_points=4, floor_px=40.0):
    """Fits, then drops the worst point while it's far off (a check sent away from its pin) and enough remain"""
    world, pixels = list(world), list(pixels)
    while True:
        matrix, rms = best_fit(world, pixels)
        if len(world) <= min_points - 1 or matrix is None:
            return matrix, rms, len(world)
        errors = [math.dist(apply(matrix, *w), p) for w, p in zip(world, pixels)]
        ordered = sorted(errors)
        median = ordered[len(ordered) // 2]
        worst = max(range(len(errors)), key=errors.__getitem__)
        if errors[worst] <= max(floor_px, 3 * median) or len(world) <= min_points - 1:
            return matrix, rms, len(world)
        del world[worst], pixels[worst]


def fit_levels(spawn_points: dict, pins: dict, flags: dict, sizes: dict | None = None,
               checks: dict | None = None, location_mapping: dict | None = None) -> dict:
    sizes = sizes or {}
    pairs: dict[str, list] = defaultdict(list)
    for level, points in spawn_points.items():
        for tag, pos in points.items():
            ref = flags.get((level, tag.rsplit(".", 1)[-1]))
            pin = pins.get(ref) if ref else None
            if pin:
                pairs[level].append((pin[0], (pos["x"], pos["y"]), (pin[1], pin[2])))
    for level, found in check_pairs(checks, pins, location_mapping or {}).items():
        pairs[level].extend(found)

    result = {}
    for level, found in sorted(pairs.items()):
        if level == WORLD_MAP:
            continue
        found = [f for f in found if f[0] != CONTINENT_MAP]
        if not found:
            continue
        counts = defaultdict(int)
        for m, _, _ in found:
            counts[m] += 1
        map_name = max(counts, key=counts.get)  # a stray check pinned on another map doesn't count
        found = [f for f in found if f[0] == map_name]
        if len(found) < 2:
            print(f"skip {level}: only {len(found)} reference point")
            continue
        matrix, rms, used = robust_fit([w for _, w, _ in found], [p for _, _, p in found])
        if matrix is None:
            print(f"skip {level}: its reference points are all in one place")
            continue
        result[level] = [entry(map_name, matrix, used, rms, sizes)]
        dropped = f", {len(found) - used} dropped" if used < len(found) else ""
        print(f"{level:42s} -> {map_name:24s} {used} points{dropped}, rms {rms:6.1f}px")
    return result


def drawable(fitted: dict, sizes: dict) -> dict:
    """Only the fits for maps the pack has an image for: a marker on a map PopTracker can't show is no use"""
    result = {}
    for level, entries in fitted.items():
        kept = [e for e in entries if e["map"] in sizes]
        if kept:
            result[level] = kept
    return result


def fit_all(spawn_points: dict, checks: dict, pack: str) -> dict:
    """Every level's calibration from the recorded spawn points and check positions"""
    sizes, pins, mapping = load_map_sizes(pack), load_pack_pins(pack), load_location_mapping(pack)
    fitted = fit_levels(spawn_points, pins, load_flag_mapping(pack), sizes, checks, mapping)
    world_checks = [(m, w, p) for m, w, p in check_pairs({WORLD_MAP: checks.get(WORLD_MAP, {})}, pins, mapping).get(WORLD_MAP, [])]
    world = fit_world_map(spawn_points, load_named_pins(pack), sizes, world_checks)
    if world:
        fitted[WORLD_MAP] = world
    return drawable(fitted, sizes)


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    spawn_file, pack = sys.argv[1], sys.argv[2]
    output = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_OUTPUT

    with open(spawn_file, encoding="utf-8") as f:
        spawn_points = json.load(f)
    checks_file = os.path.join(os.path.dirname(spawn_file), "check_positions.json")
    checks = {}
    if os.path.exists(checks_file):
        with open(checks_file, encoding="utf-8") as f:
            checks = json.load(f)
    fitted = fit_all(spawn_points, checks, pack)

    existing = {}
    if os.path.exists(output):
        with open(output, encoding="utf-8") as f:
            existing = json.load(f)
    existing.update(fitted)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(existing.items())), f, indent=2)
        f.write("\n")
    print(f"wrote {len(existing)} levels to {output}")


if __name__ == "__main__":
    main()
