from unittest import mock

from Fill import distribute_items_restrictive
from test.general import setup_solo_multiworld

from . import ClairObscurTestBase
from .. import ClairObscurWorld
from ..tracker import SEQUENCE_BREAK
from ..upgrades import WEAPON_UPGRADE, PICTOS_UPGRADE


class TestSequenceBreak(ClairObscurTestBase):
    def test_universal_tracker_finds_the_item(self) -> None:
        self.assertEqual(SEQUENCE_BREAK, ClairObscurWorld.glitches_item_name)

    def test_item_is_an_event_outside_the_pool(self) -> None:
        item = self.world.create_item(SEQUENCE_BREAK)
        self.assertIsNone(item.code)
        self.assertTrue(item.advancement)
        self.assertNotIn(SEQUENCE_BREAK, ClairObscurWorld.item_name_to_id)
        self.assertNotIn(SEQUENCE_BREAK, [item.name for item in self.multiworld.get_items()])

    def test_it_stands_in_for_the_gear_level(self) -> None:
        region = self.multiworld.get_region("Forgotten Battlefield", self.player)
        state = self.empty_state()
        self.collect_all_but_upgrades(state)
        self.assertFalse(region.can_reach(state), "reachable without upgrades")
        state.collect(self.world.create_item(SEQUENCE_BREAK), True)
        self.assertTrue(region.can_reach(state), "not reachable as a sequence break")


def _old_gear_level(self, level: int):
    needed = self.upgrades_needed(level)
    counts = {WEAPON_UPGRADE: needed, PICTOS_UPGRADE: needed}
    return lambda state, pl=self.player: state.has_all_counts(counts, pl)


def _placements(seed: int) -> dict[str, str]:
    multiworld = setup_solo_multiworld(ClairObscurWorld, seed=seed)
    distribute_items_restrictive(multiworld)
    return {location.name: location.item.name for location in multiworld.get_locations() if location.item}


class TestGenerationUnchanged(ClairObscurTestBase):
    def test_same_seed_places_the_same_items(self) -> None:
        for seed in (1, 2, 3):
            with self.subTest(seed=seed):
                with mock.patch.object(ClairObscurWorld, "has_gear_level", _old_gear_level):
                    before = _placements(seed)
                self.assertEqual(before, _placements(seed))
