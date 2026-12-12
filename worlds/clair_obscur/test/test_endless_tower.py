import re

from . import ClairObscurTestBase
from ..const import TOWER_REGION
from ..game_data import data

TOWER_OPTIONS = {"exclude_endless_tower": "included", "exclude_superbosses": "included", "goal": "simon",
                 "exclude_endgame_locations": "included"}


def stage_level(location_name: str) -> int:
    """The gear level each tower check needs: its stage's, 33 for superbosses. The staircase chest is free"""
    stage = re.match(r"Endless Tower: Stage (\d+)-\d", location_name)
    if stage:
        return 20 + int(stage.group(1))
    if data.locations[location_name].type == "Superboss":
        return 33
    return 1


class TestEndlessTowerRegion(ClairObscurTestBase):
    options = TOWER_OPTIONS

    def test_every_tower_check_is_in_one_region(self) -> None:
        tower = [name for name in data.locations if name.startswith("Endless Tower: ")]
        self.assertEqual(38, len(tower))
        self.assertEqual(sorted(tower), sorted(data.regions[TOWER_REGION].locations))
        self.assertEqual([TOWER_REGION], [name for name in data.regions if name.startswith("Endless Tower")])

    def test_each_check_needs_its_stage_gear_level(self) -> None:
        for name in data.regions[TOWER_REGION].locations:
            needed = self.world.upgrades_needed(stage_level(name))
            with self.subTest(location=name, upgrades=needed):
                if needed > 0:
                    state = self.empty_state()
                    self.collect_all_but_upgrades(state)
                    self.collect_upgrades(needed - 1, needed - 1, state)
                    self.assertFalse(state.can_reach_location(name, self.player), "reachable a level early")
                state = self.empty_state()
                self.collect_all_but_upgrades(state)
                self.collect_upgrades(needed, needed, state)
                self.assertTrue(state.can_reach_location(name, self.player), "not reachable at its level")


class TestTowerStaircase(ClairObscurTestBase):
    options = TOWER_OPTIONS

    def test_the_staircase_chest_needs_no_upgrades(self) -> None:
        state = self.empty_state()
        self.collect_all_but_upgrades(state)
        self.assertTrue(state.can_reach_location("Endless Tower: Underneath the right staircase", self.player))
        self.assertFalse(state.can_reach_location("Endless Tower: Stage 1-1", self.player))


class TestPaintedLoveGoal(ClairObscurTestBase):
    options = {**TOWER_OPTIONS, "goal": "painted_love"}

    def test_the_goal_needs_stage_eleven_gear(self) -> None:
        needed = self.world.upgrades_needed(31)
        state = self.empty_state()
        self.collect_all_but_upgrades(state)
        self.collect_upgrades(needed - 1, needed - 1, state)
        self.assertFalse(self.multiworld.completion_condition[self.player](state))
        self.collect_upgrades(1, 1, state)
        self.assertTrue(self.multiworld.completion_condition[self.player](state))


STAIRCASE = "Endless Tower: Underneath the right staircase"


class TestTowerExcluded(ClairObscurTestBase):
    options = {"exclude_endless_tower": "excluded", "exclude_superbosses": "excluded", "goal": "simon",
               "exclude_endgame_locations": "included"}

    def test_only_the_staircase_chest_stays(self) -> None:
        tower = [loc.name for loc in self.multiworld.get_region(TOWER_REGION, self.player).locations]
        self.assertEqual([STAIRCASE], tower)


class TestTowerFiller(ClairObscurTestBase):
    options = {"exclude_endless_tower": "filler", "exclude_superbosses": "filler", "goal": "simon",
               "exclude_endgame_locations": "included"}

    def test_the_staircase_chest_is_not_marked_excluded(self) -> None:
        from BaseClasses import LocationProgressType
        self.assertEqual(LocationProgressType.DEFAULT,
                         self.multiworld.get_location(STAIRCASE, self.player).progress_type)
        self.assertEqual(LocationProgressType.EXCLUDED,
                         self.multiworld.get_location("Endless Tower: Stage 1-1", self.player).progress_type)
