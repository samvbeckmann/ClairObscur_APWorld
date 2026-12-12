import json
from typing import Any

from BaseClasses import CollectionState, MultiWorld
import importlib.util
import math
import os
import unittest
from unittest import mock

from .. import tracker
from .. import ClairObscurWorld
from . import ClairObscurTestBase

_TOOL = os.path.join(os.path.dirname(__file__), "..", "tools", "fit_map_calibration.py")
_spec = importlib.util.spec_from_file_location("fit_map_calibration", _TOOL)
fit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fit)

REACHER = tracker.MAP_INDEX["Reacher"]
CALIBRATION = {
    "Level_Reacher_Main_V2": [{"map": "Reacher", "matrix": [0.1, 0.0, 0.0, 0.1, 500, 300], "size": [1000, 800]}],
    "Level_WorldMap_Main_V2": [
        {"map": "Continent", "matrix": [0.01, 0.0, 0.0, 0.01, 0, 0], "size": [2000, 2000]},
        {"map": "Spring Meadows", "matrix": [0.01, 0.0, 0.0, 0.01, -1000, 0], "size": [2000, 2000]},
    ],
}


class TestTrackerWorld(unittest.TestCase):
    def test_world_exposes_the_tracker_config(self):
        tw = ClairObscurWorld.tracker_world
        self.assertEqual(tw["location_setting_key"], "{player}-coe33-position")
        self.assertEqual(tw["map_page_setting_key"], "{player}-coe33-currentLocation")
        self.assertEqual(tw["external_pack_key"], "ut_poptracker_path")

    def test_areas_tab_to_their_map(self):
        self.assertEqual(tracker.map_page_index("SideLevel_Reacher"), REACHER)
        self.assertEqual(tracker.map_page_index("SpringMeadows"), tracker.MAP_INDEX["Spring Meadows"])

    def test_unknown_areas_keep_the_tab(self):
        self.assertEqual(tracker.map_page_index("WorldMap"), -1)
        self.assertEqual(tracker.map_page_index(""), -1)
        self.assertEqual(tracker.map_page_index(None), -1)

    def test_every_area_map_exists(self):
        for area, map_name in tracker.AREA_MAPS.items():
            self.assertIn(map_name, tracker.MAP_INDEX, area)

    def test_calibration_file_loads(self):
        self.assertIsInstance(tracker._load_calibration(), dict)


class TestPlayerIcon(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(tracker, "CALIBRATION", CALIBRATION)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_icon_is_on_the_calibrated_pixel(self):
        data = {"level": "Level_Reacher_Main_V2", "x": 1000, "y": -2000, "z": 0}
        self.assertEqual(tracker.location_icon_coords(REACHER, data), (600, 100, tracker.PLAYER_ICON))

    def test_the_icon_hides_on_other_maps(self):
        data = {"level": "Level_Reacher_Main_V2", "x": 1000, "y": -2000, "z": 0}
        self.assertIsNone(tracker.location_icon_coords(tracker.MAP_INDEX["Lumiere"], data))

    def test_the_icon_hides_off_the_map_image(self):
        data = {"level": "Level_Reacher_Main_V2", "x": 9000, "y": 0, "z": 0}  # x = 1400 > width
        self.assertIsNone(tracker.location_icon_coords(REACHER, data))

    def test_a_level_on_several_maps_uses_the_shown_one(self):
        data = {"level": "Level_WorldMap_Main_V2", "x": 150000, "y": 50000, "z": 0}
        first, second = tracker.MAP_INDEX["Continent"], tracker.MAP_INDEX["Spring Meadows"]
        self.assertEqual(tracker.location_icon_coords(first, data), (1500, 500, tracker.PLAYER_ICON))
        self.assertEqual(tracker.location_icon_coords(second, data), (500, 500, tracker.PLAYER_ICON))

    def test_the_icon_hides_for_uncalibrated_levels_and_bad_data(self):
        self.assertIsNone(tracker.location_icon_coords(REACHER, {"level": "Level_Unknown", "x": 0, "y": 0}))
        self.assertIsNone(tracker.location_icon_coords(REACHER, ""))
        self.assertIsNone(tracker.location_icon_coords(REACHER, {"level": "Level_Reacher_Main_V2"}))
        self.assertIsNone(tracker.location_icon_coords(-1, {"level": "Level_Reacher_Main_V2", "x": 0, "y": 0}))


def _transform(world, angle, scale, offset, mirrored=False):
    c, s = math.cos(angle) * scale, math.sin(angle) * scale
    out = []
    for x, y in world:
        if mirrored:
            y = -y
        out.append((c * x - s * y + offset[0], s * x + c * y + offset[1]))
    return out


class TestCalibrationFit(unittest.TestCase):
    WORLD = [(0, 0), (10000, 0), (0, 8000), (-5000, 3000)]

    def assertRecovers(self, mirrored):
        pixels = _transform(self.WORLD, 0.7, 0.05, (400, 250), mirrored)
        fits = [fit.fit_similarity(self.WORLD, pixels, False), fit.fit_similarity(self.WORLD, pixels, True)]
        matrix, rms = min(fits, key=lambda f: f[1])
        self.assertLess(rms, 1e-6)
        for (x, y), (u, v) in zip(self.WORLD, pixels):
            pu, pv = fit.apply(matrix, x, y)
            self.assertAlmostEqual(pu, u, places=4)
            self.assertAlmostEqual(pv, v, places=4)

    def test_a_rotated_scaled_map_is_recovered(self):
        self.assertRecovers(False)

    def test_a_mirrored_map_is_recovered(self):
        self.assertRecovers(True)

    def test_levels_pair_spawn_points_with_flag_pins(self):
        pixels = _transform(self.WORLD[:3], 0.0, 0.1, (100, 100))
        spawn = {"Level_A": {f"Level.SpawnPoint.A.F{i}": {"x": x, "y": y, "z": 0}
                             for i, (x, y) in enumerate(self.WORLD[:3])}}
        flags = {("Level_A", f"F{i}"): f"Entrance - A/Flag {i}" for i in range(3)}
        pins = {f"Entrance - A/Flag {i}": ("A Map", u, v) for i, (u, v) in enumerate(pixels)}
        result = fit.fit_levels(spawn, pins, flags, {"A Map": [500, 400]})
        (only,) = result["Level_A"]
        self.assertEqual(only["map"], "A Map")
        self.assertEqual(only["points"], 3)
        self.assertEqual(only["size"], [500, 400])
        self.assertLess(only["rms_px"], 0.1)

    def test_a_single_pin_is_not_enough(self):
        spawn = {"Level_A": {"Level.SpawnPoint.A.F0": {"x": 0, "y": 0, "z": 0}}}
        result = fit.fit_levels(spawn, {"r": ("A Map", 1, 1)}, {("Level_A", "F0"): "r"})
        self.assertNotIn("Level_A", result)


    def test_maps_without_an_image_are_dropped(self):
        fitted = {"Level_A": [{"map": "A Map"}], "Level_B": [{"map": "No Image"}],
                  "Level_C": [{"map": "A Map"}, {"map": "No Image"}]}
        self.assertEqual({"Level_A": [{"map": "A Map"}], "Level_C": [{"map": "A Map"}]},
                         fit.drawable(fitted, {"A Map": [500, 400]}))


class TestWorldMapFit(unittest.TestCase):
    def test_the_continent_fits_from_its_anchors(self):
        anchors = fit.CONTINENT_ANCHORS
        world = [(i * 10000.0, (i % 2) * 7000.0) for i in range(len(anchors))]
        pixels = _transform(world, 0.3, 0.01, (800, 900))
        spawn = {fit.WORLD_MAP: {"Level.SpawnPoint.WorldMap." + s: {"x": x, "y": y, "z": 0}
                                 for (_, s, _), (x, y) in zip(anchors, world)}}
        named = {pin: ("Continent", u, v) for (_, _, pin), (u, v) in zip(anchors, pixels)}
        entries = {e["map"]: e for e in fit.fit_world_map(spawn, named, {})}
        self.assertEqual(["Continent"], list(entries))
        self.assertLess(entries["Continent"]["rms_px"], 0.1)
        self.assertEqual(len(anchors), entries["Continent"]["points"])

    def test_a_check_far_from_the_anchor_fit_is_left_out(self):
        anchors = fit.CONTINENT_ANCHORS
        world = [(i * 10000.0, (i % 2) * 7000.0) for i in range(len(anchors))]
        pixels = _transform(world, 0.3, 0.01, (800, 900))
        spawn = {fit.WORLD_MAP: {"Level.SpawnPoint.WorldMap." + s: {"x": x, "y": y, "z": 0}
                                 for (_, s, _), (x, y) in zip(anchors, world)}}
        named = {pin: ("Continent", u, v) for (_, _, pin), (u, v) in zip(anchors, pixels)}
        stray = ("Continent", (5000.0, 3000.0), (4000.0, 4000.0))
        entries = {e["map"]: e for e in fit.fit_world_map(spawn, named, {}, [stray])}
        self.assertEqual(len(anchors), entries["Continent"]["points"])
        self.assertLess(entries["Continent"]["rms_px"], 0.1)

    def test_checks_pinned_on_the_continent_do_not_calibrate_a_level(self):
        world = [(0, 0), (10000, 0), (0, 8000)]
        pixels = _transform(world, 0.4, 0.02, (300, 200))
        checks = {"Level_Beach": {str(100 + i): {"x": x, "y": y, "z": 0} for i, (x, y) in enumerate(world)}}
        mapping = {str(100 + i): f"Beach/Check {i}" for i in range(len(world))}
        pins = {f"Beach/Check {i}": ("Continent", u, v) for i, (u, v) in enumerate(pixels)}
        self.assertNotIn("Level_Beach", fit.fit_levels({}, pins, {}, None, checks, mapping))


class TestCheckPositions(unittest.TestCase):
    def test_checks_calibrate_a_level_without_flags(self):
        world = [(0, 0), (10000, 0), (0, 8000), (6000, 6000)]
        pixels = _transform(world, 0.4, 0.02, (300, 200))
        checks = {"Level_B": {str(100 + i): {"x": x, "y": y, "z": 0} for i, (x, y) in enumerate(world)}}
        mapping = {str(100 + i): f"Entrance - B/Check {i}" for i in range(len(world))}
        pins = {f"Entrance - B/Check {i}": ("B Map", u, v) for i, (u, v) in enumerate(pixels)}
        (only,) = fit.fit_levels({}, pins, {}, {}, checks, mapping)["Level_B"]
        self.assertEqual(only["map"], "B Map")
        self.assertEqual(only["points"], 4)
        self.assertLess(only["rms_px"], 0.1)

    def test_a_check_sent_away_from_its_pin_is_dropped(self):
        world = [(0, 0), (10000, 0), (0, 8000), (6000, 6000), (3000, 1000)]
        pixels = _transform(world, 0.0, 0.05, (100, 100))
        pixels[4] = (pixels[4][0] + 400, pixels[4][1])  # e.g. a reward granted at camp
        checks = {"Level_B": {str(i): {"x": x, "y": y, "z": 0} for i, (x, y) in enumerate(world)}}
        mapping = {str(i): f"r{i}" for i in range(len(world))}
        pins = {f"r{i}": ("B Map", u, v) for i, (u, v) in enumerate(pixels)}
        (only,) = fit.fit_levels({}, pins, {}, {}, checks, mapping)["Level_B"]
        self.assertEqual(only["points"], 4)
        self.assertLess(only["rms_px"], 0.1)

    def test_the_pack_location_mapping_loads(self):
        pack = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "poptracker")
        if not os.path.isdir(pack):
            self.skipTest("PopTracker pack not next to the apworld")
        mapping = fit.load_location_mapping(pack)
        self.assertGreater(len(mapping), 100)
        self.assertTrue(all(not ref.startswith("@") for ref in mapping.values()))


class TestTrackerRegeneration(ClairObscurTestBase):
    """Universal Tracker regenerates the world from the seed's slot data, with another seed and the yaml it has"""
    options = {"goal": "simon", "exclude_endgame_locations": "included", "shopsanity": True,
               "fighting_merchant": True, "randomize_shop_sizes": True, "location_per_shop": 8,
               "min_location_per_shop": 1, "extra_location_per_shop": 8, "min_extra_location_per_shop": 1,
               "area_logic": "no_logic", "progressive_upgrade_count": 12}

    def regenerate(self, slot_data: dict[str, Any]) -> MultiWorld:
        from argparse import Namespace
        from worlds import AutoWorld
        from worlds.AutoWorld import call_all
        multiworld = MultiWorld(1)
        multiworld.game[self.player] = self.game
        multiworld.player_name = {self.player: "Tester"}
        multiworld.set_seed(self.multiworld.seed + 1)
        multiworld.re_gen_passthrough = {self.game: ClairObscurWorld.interpret_slot_data(slot_data)}
        args = Namespace()
        # The tracker's yaml: every option at its default
        for name, option in AutoWorld.AutoWorldRegister.world_types[self.game].options_dataclass.type_hints.items():
            setattr(args, name, {self.player: option.from_any(option.default)})
        multiworld.set_options(args)
        multiworld.state = CollectionState(multiworld)
        for step in ("generate_early", "create_regions", "create_items", "set_rules", "connect_entrances"):
            call_all(multiworld, step)
        return multiworld

    def test_tracker_has_the_seeds_locations_and_upgrade_curve(self) -> None:
        from Fill import distribute_items_restrictive
        from worlds.AutoWorld import call_all
        distribute_items_restrictive(self.multiworld)
        call_all(self.multiworld, "post_fill")
        slot_data = json.loads(json.dumps(self.world.fill_slot_data()))

        tracker = self.regenerate(slot_data)
        tracker_world = tracker.worlds[self.player]
        self.assertEqual({loc.name for loc in self.multiworld.get_locations(self.player)},
                         {loc.name for loc in tracker.get_locations(self.player)})
        self.assertEqual(self.world.shop_sizes, tracker_world.shop_sizes)
        self.assertEqual(self.world.upgrade_levels, tracker_world.upgrade_levels)

    def test_tracker_reads_the_players_yaml(self) -> None:
        # Without a yaml, options older seeds don't record would silently be defaults
        self.assertFalse(getattr(ClairObscurWorld, "ut_can_gen_without_yaml", False))
