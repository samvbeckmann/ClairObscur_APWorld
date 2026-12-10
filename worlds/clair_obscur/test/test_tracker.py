import importlib.util
import math
import os
import unittest
from unittest import mock

from .. import tracker
from .. import ClairObscurWorld

_TOOL = os.path.join(os.path.dirname(__file__), "..", "tools", "fit_map_calibration.py")
_spec = importlib.util.spec_from_file_location("fit_map_calibration", _TOOL)
fit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fit)

REACHER = tracker.MAP_INDEX["Reacher"]
CALIBRATION = {
    "Level_Reacher_Main_V2": [{"map": "Reacher", "matrix": [0.1, 0.0, 0.0, 0.1, 500, 300], "size": [1000, 800]}],
    "Level_WorldMap_Main_V2": [
        {"map": "South Continent", "matrix": [0.01, 0.0, 0.0, 0.01, 0, 0], "size": [2000, 2000]},
        {"map": "Middle Continent", "matrix": [0.01, 0.0, 0.0, 0.01, -1000, 0], "size": [2000, 2000]},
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
        south, middle = tracker.MAP_INDEX["South Continent"], tracker.MAP_INDEX["Middle Continent"]
        self.assertEqual(tracker.location_icon_coords(south, data), (1500, 500, tracker.PLAYER_ICON))
        self.assertEqual(tracker.location_icon_coords(middle, data), (500, 500, tracker.PLAYER_ICON))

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


class TestWorldMapFit(unittest.TestCase):
    def test_continents_fit_from_anchors_and_derive_the_north(self):
        anchors = [a for a in fit.CONTINENT_ANCHORS if a[0] == "Middle Continent"]
        world = [(i * 10000.0, (i % 2) * 7000.0) for i in range(len(anchors))]
        pixels = _transform(world, 0.3, 0.01, (800, 900))
        spawn = {fit.WORLD_MAP: {"Level.SpawnPoint.WorldMap." + s: {"x": x, "y": y, "z": 0}
                                 for (_, s, _), (x, y) in zip(anchors, world)}}
        named = {pin: ("Middle Continent", u, v) for (_, _, pin), (u, v) in zip(anchors, pixels)}
        entries = {e["map"]: e for e in fit.fit_world_map(spawn, named, {})}
        self.assertLess(entries["Middle Continent"]["rms_px"], 0.1)
        north, middle = entries["North Continent"]["matrix"], entries["Middle Continent"]["matrix"]
        dx, dy = dict((m, o) for m, _, o in [(d[0], d[1], d[2]) for d in fit.DERIVED_MAPS])["North Continent"]
        self.assertAlmostEqual(north[4], middle[4] + dx, places=3)
        self.assertAlmostEqual(north[5], middle[5] + dy, places=3)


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
