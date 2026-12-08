from typing import Any

from Fill import distribute_items_restrictive
from worlds.AutoWorld import call_all
from . import ClairObscurTestBase
from ..game_data import data


class SlotDataAssertions(ClairObscurTestBase):
    def build_slot_data(self) -> dict:
        distribute_items_restrictive(self.multiworld)
        call_all(self.multiworld, "post_fill")
        return self.world.fill_slot_data()

    def test_totals_match_the_item_groups(self) -> None:
        slot_data = self.build_slot_data()
        self.assertEqual(len(self.world.item_name_groups["Picto"]), slot_data["totals"]["pictos"])
        self.assertEqual(len(self.world.item_name_groups["Weapon"]), slot_data["totals"]["weapons"])


class TestUpgradeLevelsDefault(SlotDataAssertions, ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included"}

    def test_old_gear_lists_are_gone(self) -> None:
        slot_data = self.build_slot_data()
        for key in ("pictos", "weapons", "gear_scaling"):
            self.assertNotIn(key, slot_data)

    def test_one_level_per_upgrade(self) -> None:
        self.assertEqual(list(range(1, 34)), self.build_slot_data()["upgrade_levels"])


class TestUpgradeLevelsFewUpgrades(SlotDataAssertions, ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included", "progressive_upgrade_count": 4}

    def test_levels_spread_to_the_max(self) -> None:
        self.assertEqual([1, 9, 17, 25, 33], self.build_slot_data()["upgrade_levels"])


class TestMaxGearLevel(SlotDataAssertions, ClairObscurTestBase):
    options = {"max_equip_level": "custom", "custom_max_equip_level": 12}

    def test_custom_level_is_forwarded(self) -> None:
        self.assertEqual(12, self.build_slot_data()["max_gear_level"])


class TestMaxGearLevelFollowsTheGoal(SlotDataAssertions, ClairObscurTestBase):
    options = {"max_equip_level": "highest_included_location", "goal": "paintress",
               "exclude_endgame_locations": "excluded"}

    def test_highest_included_location_is_used(self) -> None:
        self.assertEqual(15, self.build_slot_data()["max_gear_level"])


class TestShopPrices(SlotDataAssertions, ClairObscurTestBase):
    options = {"shopsanity": True, "location_per_shop": 3, "extra_location_per_shop": 2,
               "min_price_shop": 1000, "max_price_shop": 5000}

    def test_one_price_per_shop_slot_inside_the_range(self) -> None:
        shops = self.build_slot_data()["shops"]
        self.assertEqual(set(data.shops), set(shops))
        for shop_name, shop in data.shops.items():
            with self.subTest(shop=shop_name):
                entry = shops[shop_name]
                self.assertEqual(3, len(entry["prices"]))
                self.assertEqual(2 if shop.has_fight else 0, len(entry["extra_prices"]))
                for price in entry["prices"] + entry["extra_prices"]:
                    self.assertGreaterEqual(price, 1000)
                    self.assertLessEqual(price, 5000)


class TestInvertedPriceRange(SlotDataAssertions, ClairObscurTestBase):
    options = {"shopsanity": True, "location_per_shop": 2, "extra_location_per_shop": 0,
               "min_price_shop": 5000, "max_price_shop": 1000}

    def test_every_price_falls_back_to_the_minimum(self) -> None:
        shops = self.build_slot_data()["shops"]
        for shop_name, entry in shops.items():
            with self.subTest(shop=shop_name):
                self.assertEqual([5000] * 2, entry["prices"])


class TestChromaFixedRange(SlotDataAssertions, ClairObscurTestBase):
    options = {"chroma_pack_type": "random_fixed_range", "min_chroma_pack": 1000, "max_chroma_pack": 2000}

    def test_a_single_value_is_rolled_and_sent(self) -> None:
        chroma = self.build_slot_data()["chroma"]
        self.assertGreaterEqual(chroma, 1000)
        self.assertLessEqual(chroma, 2000)


class TestChromaClientRange(SlotDataAssertions, ClairObscurTestBase):
    options = {"chroma_pack_type": "random_range", "min_chroma_pack": 1000, "max_chroma_pack": 2000}

    def test_the_client_rolls_it_so_nothing_is_sent(self) -> None:
        self.assertNotIn("chroma", self.build_slot_data())

class TestConsumableDefaults(SlotDataAssertions, ClairObscurTestBase):
    options = {}

    def test_untouched_options_give_the_old_amount(self) -> None:
        consumables = self.build_slot_data()["consumables"]
        self.assertEqual(["Colour of Lumina"], list(consumables))
        for name, (low, high) in consumables.items():
            with self.subTest(item=name):
                self.assertEqual([5, 5], [low, high])


class TestConsumablePartialOverride(SlotDataAssertions, ClairObscurTestBase):
    options = {
        "consumable_roll_type": "random_range",
        "consumable_min": {"Colour of Lumina": 10},
        "consumable_max": {"Colour of Lumina": 40},
    }

    def test_only_the_named_item_moved(self) -> None:
        consumables = self.build_slot_data()["consumables"]
        self.assertEqual([10, 40], consumables["Colour of Lumina"])


class TestConsumableInvertedRange(SlotDataAssertions, ClairObscurTestBase):
    options = {
        "consumable_roll_type": "random_range",
        "consumable_min": {"Colour of Lumina": 20},
        "consumable_max": {"Colour of Lumina": 3},
    }

    def test_max_under_min_is_raised(self) -> None:
        self.assertEqual([20, 20], self.build_slot_data()["consumables"]["Colour of Lumina"])


class TestConsumableFixedRoll(SlotDataAssertions, ClairObscurTestBase):
    options = {
        "consumable_roll_type": "random_fixed_range",
        "consumable_min": {"Colour of Lumina": 1},
        "consumable_max": {"Colour of Lumina": 50},
    }

    def test_a_fixed_roll_is_a_range_of_one(self) -> None:
        low, high = self.build_slot_data()["consumables"]["Colour of Lumina"]
        self.assertEqual(low, high)
        self.assertGreaterEqual(low, 1)
        self.assertLessEqual(high, 50)

class TestGoalSlotData(SlotDataAssertions, ClairObscurTestBase):
    options = {"goal": ["simon", "paintress"], "goal_requirement": "any"}

    def test_goal_is_a_sorted_list_of_names(self) -> None:
        options = self.build_slot_data()["options"]
        self.assertEqual(["paintress", "simon"], options["goal"])
        self.assertEqual(1, options["goal_requirement"])


class TestExclusionSlotData(SlotDataAssertions, ClairObscurTestBase):
    options = {"exclude_endgame_locations": "included", "exclude_endless_tower": "excluded",
               "exclude_superbosses": "filler"}

    def test_exclusion_options_are_forwarded(self) -> None:
        options = self.build_slot_data()["options"]
        self.assertEqual(2, options["exclude_endgame_locations"])
        self.assertEqual(0, options["exclude_endless_tower"])
        self.assertEqual(1, options["exclude_superbosses"])