import unittest
from BaseClasses import CollectionState, LocationProgressType

from . import ClairObscurTestBase, MixinBase
from ..upgrades import UPGRADE_ITEMS, effective_upgrade_count, upgrade_levels, upgrades_needed
from ..game_data import data
from ..tracker import SEQUENCE_BREAK


class TestDataDrivenConditions(ClairObscurTestBase):
    options = {
        "goal": "simon",
        "exclude_endgame_locations": "included",
        "exclude_endless_tower": "included",
        "exclude_superbosses": "included",
        "gestral_shuffle": True,
        "shuffle_free_aim": True,
        "journal_locations": True,
        "shopsanity": False,
    }

    def test_every_connection_condition_gates_its_entrance(self) -> None:
        for conn in data.connections:
            if not conn.condition:
                continue
            name = f"{conn.origin_region} -> {conn.destination_region}"
            entrance = self.multiworld.get_entrance(name, self.player)
            for item_name in conn.condition:
                with self.subTest(entrance=name, without=item_name):
                    self.assertFalse(entrance.access_rule(self.state_without(item_name)),
                                     f"{name} opens without {item_name}")

    def test_every_connection_condition_is_enough(self) -> None:
        for conn in data.connections:
            name = f"{conn.origin_region} -> {conn.destination_region}"
            entrance = self.multiworld.get_entrance(name, self.player)
            with self.subTest(entrance=name):
                self.assertTrue(entrance.access_rule(self.multiworld.get_all_state()))

    def test_every_location_condition_gates_its_location(self) -> None:
        for location_name, location_data in data.locations.items():
            if not location_data.condition:
                continue
            location = self.multiworld.get_location(location_name, self.player)
            for item_name in location_data.condition:
                with self.subTest(location=location_name, without=item_name):
                    self.assertFalse(location.access_rule(self.state_without(item_name)),
                                     f"{location_name} opens without {item_name}")


class TestUpgradeCurve(unittest.TestCase):

    def test_default_curve_is_one_level_per_upgrade(self) -> None:
        self.assertEqual(list(range(1, 34)), upgrade_levels(32, 33))

    def test_fewer_upgrades_still_reach_the_max_level(self) -> None:
        for count in [1, 4, 8, 11, 16, 31]:
            with self.subTest(count=count):
                levels = upgrade_levels(count, 33)
                self.assertEqual(count + 1, len(levels))
                self.assertEqual(1, levels[0])
                self.assertEqual(33, levels[-1])
                self.assertEqual(levels, sorted(levels))

    def test_count_is_capped_so_every_upgrade_raises_the_level(self) -> None:
        self.assertEqual(11, effective_upgrade_count(32, 12))
        self.assertEqual(32, effective_upgrade_count(32, 33))
        levels = upgrade_levels(effective_upgrade_count(32, 12), 12)
        self.assertEqual(len(levels), len(set(levels)))

    def test_upgrades_needed(self) -> None:
        levels = upgrade_levels(8, 33)  # 1, 5, 9, ... 33
        self.assertEqual(0, upgrades_needed(levels, 1))
        self.assertEqual(1, upgrades_needed(levels, 2))
        self.assertEqual(1, upgrades_needed(levels, 5))
        self.assertEqual(2, upgrades_needed(levels, 6))
        self.assertEqual(8, upgrades_needed(levels, 33))
        self.assertEqual(8, upgrades_needed(levels, 40), "past the curve needs everything")


class GearGatingAssertions(MixinBase):

    def one_region_per_level(self) -> dict[int, str]:
        one_per_level = {}
        for region_name, region_data in data.regions.items():
            # A gear_per_check region gates its checks, not its entrance
            if (region_data.pictos_level > 1 and not region_data.gear_per_check
                    and region_name in self.multiworld.regions.region_cache[self.player]):
                one_per_level.setdefault(region_data.pictos_level, region_name)
        return one_per_level

    def test_pool_holds_every_upgrade(self) -> None:
        names = [item.name for item in self.multiworld.itempool]
        for upgrade in UPGRADE_ITEMS:
            self.assertEqual(self.world.upgrade_count, names.count(upgrade))

    def test_upgrade_threshold_is_exact_and_needs_both_kinds(self) -> None:
        for level, region_name in sorted(self.one_region_per_level().items()):
            required = self.world.upgrades_needed(level)
            if required == 0:
                continue
            for entrance in self.multiworld.get_region(region_name, self.player).entrances:
                for weapon, pictos, opens in [(required - 1, required, False), (required, required - 1, False),
                                              (required, required, True)]:
                    with self.subTest(region=region_name, level=level, weapon=weapon, pictos=pictos):
                        state = self.empty_state()
                        self.collect_all_but_upgrades(state)
                        self.collect_upgrades(weapon, pictos, state)
                        self.assertEqual(opens, entrance.access_rule(state),
                                         f"{entrance.name} with {weapon} weapon / {pictos} pictos upgrades")

    def test_pictos_do_not_gate_anything(self) -> None:
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name not in self.world.item_name_groups["Picto"] or item.name == "Painted Power":
                state.collect(item)
        for location in self.multiworld.get_locations(self.player):
            with self.subTest(location=location.name):
                self.assertTrue(location.can_reach(state), location.name)


class TestGearGatingDefault(GearGatingAssertions, ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included"}


class TestGearGatingFewUpgrades(GearGatingAssertions, ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included", "progressive_upgrade_count": 8}


class TestGearGatingCustomMaxLevel(GearGatingAssertions, ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included",
               "max_equip_level": "custom", "custom_max_equip_level": 20}

    def test_count_is_capped_by_the_max_level(self) -> None:
        self.assertEqual(19, self.world.upgrade_count)
        self.assertEqual(20, self.world.upgrade_levels[-1])

class TestCharacterRules(ClairObscurTestBase):
    options = {"char_shuffle": True, "starting_char": "gustave", "goal": "simon",
               "exclude_endgame_locations": "included"}

    def test_only_the_starting_character_is_precollected(self) -> None:
        chars = self.world.item_name_groups["Character"]
        precollected = {item.name for item in self.multiworld.precollected_items[self.player]}
        self.assertEqual({"Gustave"}, precollected & chars)

    def test_the_other_five_characters_are_in_the_pool(self) -> None:
        chars = self.world.item_name_groups["Character"]
        in_pool = [item.name for item in self.multiworld.itempool if item.name in chars]
        self.assertCountEqual(["Maelle", "Lune", "Sciel", "Monoco", "Verso"], in_pool)

    def test_golgra_needs_monoco(self) -> None:
        self.assertAccessDependency(["Sacred River: Golgra"], [["Monoco"]], only_check_listed=True)

    def test_sky_branches_need_their_character(self) -> None:
        for entrance_name, character in [("WM: Sky -> Sirene's Dress", "Lune")]:
            with self.subTest(entrance=entrance_name):
                entrance = self.multiworld.get_entrance(entrance_name, self.player)
                self.assertFalse(entrance.access_rule(self.state_without(character)))

    def test_only_alicia_needs_maelle_in_the_reacher(self) -> None:
        entrance = self.multiworld.get_entrance("WM: Sky -> The Reacher", self.player)
        self.assertTrue(entrance.access_rule(self.state_without("Maelle")))
        self.assertAccessDependency(["The Reacher: Alicia"], [["Maelle"]], only_check_listed=True)

    def test_chosen_path_needs_the_whole_party(self) -> None:
        entrance = self.multiworld.get_entrance("WM: Sky -> The Chosen Path", self.player)
        for character in ["Lune", "Sciel", "Monoco", "Maelle", "Verso"]:
            with self.subTest(without=character):
                self.assertFalse(entrance.access_rule(self.state_without(character)))

    def test_sea_crossings_need_a_party(self) -> None:
        # three characters for the first crossing, four for the second
        for entrance_name, needed in [("WM: First Continent South -> WM: South Sea", 3),
                                      ("WM: South Sea -> WM: North Sea", 4)]:
            entrance = self.multiworld.get_entrance(entrance_name, self.player)
            chars = ["Maelle", "Lune", "Sciel", "Monoco", "Verso"]
            with self.subTest(entrance=entrance_name):
                state = self.empty_state()
                self.collect_all_but(chars, state)
                # Gustave is precollected so needed - 1 more are required
                self.collect_by_name(chars[:needed - 2])
                self.assertFalse(entrance.access_rule(state))

    def test_a_small_party_crossing_is_a_sequence_break(self) -> None:
        # The party size only paces the fill: Universal Tracker's Sequence Break item stands in for it
        state = self.empty_state()
        self.collect_all_but(["Maelle", "Lune", "Verso", "Sciel"], state)  # Gustave and Monoco only
        for entrance_name in ["WM: First Continent South -> WM: South Sea", "WM: South Sea -> WM: North Sea"]:
            with self.subTest(entrance=entrance_name):
                entrance = self.multiworld.get_entrance(entrance_name, self.player)
                self.assertFalse(entrance.access_rule(state))
                broken = state.copy()
                broken.collect(self.world.create_item(SEQUENCE_BREAK), True)
                self.assertTrue(entrance.access_rule(broken))


class TestNoPartySizeLogic(ClairObscurTestBase):
    options = {"char_shuffle": True, "party_size_logic": False, "area_logic": "no_logic", "goal": "simon",
               "exclude_endgame_locations": "included"}

    def test_sea_crossings_need_no_party(self) -> None:
        state = self.empty_state()
        self.collect_all_but(["Maelle", "Lune", "Sciel", "Monoco", "Verso"], state)
        for entrance_name in ["WM: First Continent South -> WM: South Sea", "WM: South Sea -> WM: North Sea"]:
            with self.subTest(entrance=entrance_name):
                self.assertTrue(self.multiworld.get_entrance(entrance_name, self.player).access_rule(state))

    def test_specific_characters_are_still_needed(self) -> None:
        self.assertAccessDependency(["Sacred River: Golgra"], [["Monoco"]], only_check_listed=True)


class TestAreaLogicNormal(ClairObscurTestBase):
    options = {"area_logic": "normal", "goal": "simon", "exclude_endgame_locations": "included"}

    def test_first_crossing_needs_every_act_one_area(self) -> None:
        entrance = self.multiworld.get_entrance("WM: First Continent South -> WM: South Sea", self.player)
        for area in ["Area - Flying Waters", "Area - Ancient Sanctuary",
                     "Area - Yellow Harvest", "Area - Stone Wave Cliffs"]:
            with self.subTest(without=area):
                self.assertFalse(entrance.access_rule(self.state_without(area)))

    def test_missing_area_tickets_are_a_sequence_break(self) -> None:
        entrance = self.multiworld.get_entrance("WM: First Continent South -> WM: South Sea", self.player)
        broken = self.state_without("Area - Flying Waters")
        broken.collect(self.world.create_item(SEQUENCE_BREAK), True)
        self.assertTrue(entrance.access_rule(broken))


class TestAreaLogicHardIsLooser(ClairObscurTestBase):
    options = {"area_logic": "hard", "goal": "simon", "exclude_endgame_locations": "included"}

    def test_first_crossing_needs_only_half_the_areas(self) -> None:
        entrance = self.multiworld.get_entrance("WM: First Continent South -> WM: South Sea", self.player)
        self.assertTrue(entrance.access_rule(self.state_without("Area - Flying Waters")))

class TestGoalAll(ClairObscurTestBase):
    options = {"goal": ["paintress", "clea"], "goal_requirement": "all",
               "exclude_endgame_locations": "excluded"}

    def test_both_goals_are_required(self) -> None:
        state = self.state_without("Area - Flying Manor")
        self.assertFalse(self.multiworld.completion_condition[self.player](state))

    def test_the_cap_follows_the_deepest_goal(self) -> None:
        self.assertEqual(28, self.world.highest_location_level)


class TestGoalAny(ClairObscurTestBase):
    options = {"goal": ["paintress", "clea"], "goal_requirement": "any",
               "exclude_endgame_locations": "included"}

    def test_one_goal_is_enough(self) -> None:
        state = self.state_without("Area - Flying Manor")
        self.assertTrue(self.multiworld.completion_condition[self.player](state))


class TestGoalEmptyRollsOne(ClairObscurTestBase):
    options = {"goal": []}

    def test_a_goal_was_picked(self) -> None:
        self.assertEqual(1, len(self.world.options.goal.value))

class TestBoatGraveyardChest(ClairObscurTestBase):
    """The chest sits on the Second Continent coast: swimming alone is not enough."""
    options = {"goal": "simon", "exclude_endgame_locations": "included"}
    location = "World Map: Second Continent - Outside Boat Graveyard"

    def state_with_rocks(self, rocks: int) -> CollectionState:
        state = self.empty_state()
        self.collect_all_but(["Progressive Rock", "Area - Forgotten Battlefield"], state)
        for item in self.get_items_by_name("Progressive Rock")[:rocks]:
            state.collect(item)
        return state

    def test_swimming_alone_does_not_reach_it(self) -> None:
        state = self.state_with_rocks(2)
        self.assertTrue(state.can_reach_region("WM: South Sea", self.player))
        self.assertFalse(state.can_reach_location(self.location, self.player))

    def test_coral_reaches_it(self) -> None:
        self.assertTrue(self.state_with_rocks(3).can_reach_location(self.location, self.player))

    def test_forgotten_battlefield_reaches_it(self) -> None:
        state = self.state_with_rocks(2)
        state.collect(self.get_item_by_name("Area - Forgotten Battlefield"))
        self.assertTrue(state.can_reach_location(self.location, self.player))


class TestEndlessTowerWarp(ClairObscurTestBase):
    """The warp reaches the tower without flying or its ticket, but only at the tower's gear level."""
    options = {"endless_tower_warp": True, "exclude_endless_tower": "included",
               "exclude_superbosses": "included", "goal": "simon",
               "exclude_endgame_locations": "included"}
    stage_1 = "Endless Tower: Stage 1-1"
    superboss = "Endless Tower: Duollistes"

    def state_without_flight(self) -> CollectionState:
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name not in UPGRADE_ITEMS and item.name not in ("Painted Power", "Area - Endless Tower"):
                state.collect(item)
        return state

    def test_stage_one_needs_the_tower_gear_level(self) -> None:
        state = self.state_without_flight()
        needed = self.world.upgrades_needed(data.regions["Endless Tower"].pictos_level)
        self.collect_upgrades(needed - 1, needed - 1, state)
        self.assertFalse(state.can_reach_location(self.stage_1, self.player))
        self.collect_upgrades(1, 1, state)
        self.assertTrue(state.can_reach_location(self.stage_1, self.player))

    def test_superbosses_keep_their_requirements(self) -> None:
        state = self.state_without_flight()
        self.collect_upgrades(len(self.world.upgrade_levels) - 1, len(self.world.upgrade_levels) - 1, state)
        self.assertFalse(state.can_reach_location(self.superboss, self.player))

    def test_the_cliff_chest_is_free(self) -> None:
        self.assertTrue(self.empty_state().can_reach_location("World Map: Sky - Cliff near Endless Tower",
                                                              self.player))


class TestEndlessTowerWarpOff(ClairObscurTestBase):
    options = {"exclude_endless_tower": "included", "goal": "simon", "exclude_endgame_locations": "included"}

    def test_tower_needs_flight_without_the_warp(self) -> None:
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name != "Painted Power":
                state.collect(item)
        self.assertFalse(state.can_reach_location("Endless Tower: Stage 1-1", self.player))

    def test_the_cliff_chest_needs_flight_without_the_warp(self) -> None:
        cliff = "World Map: Sky - Cliff near Endless Tower"
        self.assertFalse(self.empty_state().can_reach_location(cliff, self.player))
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name != "Progressive Rock":
                state.collect(item)
        self.assertFalse(state.can_reach_location(cliff, self.player))


class TestBoatGraveyard(ClairObscurTestBase):
    """The Boat Graveyard is on the second continent's south coast: coral, or through Forgotten Battlefield"""
    location = "Boat Graveyard item"

    def state_with_rocks(self, rocks: int, skip: tuple[str, ...] = ()) -> CollectionState:
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name == "Progressive Rock":
                if rocks > 0:
                    state.collect(item)
                    rocks -= 1
            elif item.name not in skip:
                state.collect(item)
        return state

    def test_coral_reaches_it(self) -> None:
        self.assertTrue(self.state_with_rocks(3, skip=("Area - Forgotten Battlefield",))
                        .can_reach_location(self.location, self.player))

    def test_forgotten_battlefield_reaches_it(self) -> None:
        self.assertTrue(self.state_with_rocks(2).can_reach_location(self.location, self.player))

    def test_swimming_alone_does_not(self) -> None:
        self.assertFalse(self.state_with_rocks(2, skip=("Area - Forgotten Battlefield",))
                         .can_reach_location(self.location, self.player))


class TestSprong(ClairObscurTestBase):
    """Sprong is reached by swimming. Painted Power and level 24 are in logic, but only a sequence break without."""
    options = {"goal": "simon", "exclude_endgame_locations": "included"}
    location = "World Map: Sprong"

    def state_swimming(self, skip: tuple[str, ...] = ()) -> CollectionState:
        state = self.empty_state()
        rocks = 2
        for item in self.multiworld.get_items():
            if item.name == "Progressive Rock":
                if rocks > 0:
                    state.collect(item)
                    rocks -= 1
            elif item.name not in skip:
                state.collect(item)
        return state

    def test_swimming_reaches_it(self) -> None:
        self.assertTrue(self.state_swimming().can_reach_location(self.location, self.player))

    def test_painted_power_is_needed_in_logic(self) -> None:
        self.assertFalse(self.state_swimming(skip=("Painted Power",))
                         .can_reach_location(self.location, self.player))

    def test_gear_is_needed_in_logic(self) -> None:
        self.assertFalse(self.state_swimming(skip=tuple(UPGRADE_ITEMS))
                         .can_reach_location(self.location, self.player))

    def test_both_are_a_sequence_break(self) -> None:
        state = self.state_swimming(skip=("Painted Power", *UPGRADE_ITEMS))
        state.collect(self.world.create_item(SEQUENCE_BREAK), True)
        self.assertTrue(state.can_reach_location(self.location, self.player))


class TestJumeliba(ClairObscurTestBase):
    """Jumeliba is in the north of the first continent, but only Esquie (the first rock) reaches him"""
    options = {"goal": "simon", "shopsanity": True}

    def location(self) -> str:
        from ..locations import shop_location_name
        return shop_location_name(data.shops["Jumeliba"], "Item 1")

    def state_with_rocks(self, rocks: int) -> CollectionState:
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name == "Progressive Rock":
                if rocks > 0:
                    state.collect(item)
                    rocks -= 1
            else:
                state.collect(item)
        return state

    def test_flying_waters_alone_does_not_reach_him(self) -> None:
        state = self.state_with_rocks(0)
        self.assertTrue(state.can_reach_region("WM: First Continent North", self.player))
        self.assertFalse(state.can_reach_location(self.location(), self.player))

    def test_esquie_reaches_him(self) -> None:
        self.assertTrue(self.state_with_rocks(1).can_reach_location(self.location(), self.player))


class TestCratesBeforeFlyingWaters(ClairObscurTestBase):
    """The crates are on the way from Spring Meadows to Flying Waters: nothing is needed"""

    def test_reachable_with_nothing(self) -> None:
        self.assertTrue(self.empty_state().can_reach_location(
            "World Map: First Continent - In crates before Flying Waters", self.player))


class TestComparedWithPack(ClairObscurTestBase):
    """Decisions from comparing every check with the PopTracker pack"""
    options = {"goal": "simon", "exclude_endgame_locations": "included", "shopsanity": True,
               "area_logic": "no_logic", "char_shuffle": False}

    def state_without(self, *names: str, rocks: int = 5) -> CollectionState:
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name == "Progressive Rock":
                if rocks > 0:
                    state.collect(item)
                    rocks -= 1
            elif item.name not in names:
                state.collect(item)
        return state

    def reaches(self, state: CollectionState, location: str) -> bool:
        return state.can_reach_location(location, self.player)

    def test_monolith_needs_no_barrier_breaker(self) -> None:
        self.assertTrue(self.reaches(self.state_without("Barrier Breaker", rocks=3),
                                     "Monolith: Tainted Battlefield - After Expedition Flag"))

    def test_lumiere_needs_flight_and_its_ticket_only(self) -> None:
        location = "Lumiere (Act 3): Central Plaza - Near fountain"
        self.assertTrue(self.reaches(self.state_without("Area - The Monolith", rocks=4), location))
        self.assertFalse(self.reaches(self.state_without(rocks=3), location))
        self.assertFalse(self.reaches(self.state_without("Area - Lumiere"), location))

    def test_dark_shores_by_swimming(self) -> None:
        self.assertTrue(self.reaches(self.state_without(rocks=2), "Dark Shores: Behind two Nevrons"))

    def test_painted_power_is_a_sequence_break(self) -> None:
        location = "Dark Shores: Behind two Nevrons"
        state = self.state_without("Painted Power")
        self.assertFalse(self.reaches(state, location))
        state.collect(self.world.create_item(SEQUENCE_BREAK), True)
        self.assertTrue(self.reaches(state, location))

    def test_manor_by_swimming(self) -> None:
        self.assertTrue(self.reaches(self.state_without("Area - Flying Waters", rocks=2), "Manor: Dining Hall Puzzle"))

    def test_colaro_through_stone_wave_cliffs(self) -> None:
        from ..locations import shop_location_name
        colaro = shop_location_name(data.shops["Colaro"], "Item 1")
        self.assertEqual("Merchant (WM: South Sea): Colaro - Item 1", colaro)
        self.assertTrue(self.reaches(self.state_without(rocks=1), colaro))

    def test_rubiju_needs_flight(self) -> None:
        from ..locations import shop_location_name
        rubiju = shop_location_name(data.shops["Rubiju"], "Item 1")
        self.assertFalse(self.reaches(self.state_without(rocks=3), rubiju))
        self.assertTrue(self.reaches(self.state_without(rocks=4), rubiju))

    def test_monocos_station_is_level_9(self) -> None:
        self.assertEqual(9, data.regions["Monoco's Station"].pictos_level)
        self.assertEqual(8, data.shops["White Bruler"].pictos_level)


class TestComparedWithPackAgain(ClairObscurTestBase):
    """Second round of decisions from comparing with the pack"""
    options = {"goal": "simon", "exclude_endgame_locations": "included", "shopsanity": True,
               "fighting_merchant": True, "area_logic": "no_logic", "char_shuffle": False}

    def state_without(self, *names: str, rocks: int = 5) -> CollectionState:
        state = self.empty_state()
        for item in self.multiworld.get_items():
            if item.name == "Progressive Rock":
                if rocks > 0:
                    state.collect(item)
                    rocks -= 1
            elif item.name not in names:
                state.collect(item)
        return state

    def test_isle_of_the_eyes_chest_is_free_but_its_bosses_need_gear(self) -> None:
        state = self.state_without(*UPGRADE_ITEMS)
        self.assertTrue(state.can_reach_location("Isle of the Eyes: Item 1", self.player))
        self.assertFalse(state.can_reach_location("Isle of the Eyes: Petank", self.player))

    def test_lampmaster_needs_flight_to_put_the_parts_in(self) -> None:
        self.assertFalse(self.state_without(rocks=3).can_reach_location("Painting Workshop: Lampmaster", self.player))
        self.assertTrue(self.state_without(rocks=4).can_reach_location("Painting Workshop: Lampmaster", self.player))

    def test_chosen_path_only_gets_filler(self) -> None:
        for location in self.multiworld.get_region("The Chosen Path", self.player).locations:
            self.assertEqual(LocationProgressType.EXCLUDED, location.progress_type, location.name)

    def test_sacred_river_merchant_fight_wants_painted_power(self) -> None:
        from ..locations import shop_location_name
        fight = shop_location_name(data.shops["Gestral Merchant"], "Fight")
        state = self.state_without("Painted Power")
        self.assertFalse(state.can_reach_location(fight, self.player))
        state.collect(self.world.create_item(SEQUENCE_BREAK), True)
        self.assertTrue(state.can_reach_location(fight, self.player))


class TestSplitSharedChecks(ClairObscurTestBase):
    """Each chest that used to share a check with another now has its own"""
    options = {"goal": "simon", "exclude_endgame_locations": "included", "area_logic": "no_logic",
               "char_shuffle": False}

    def test_each_chest_is_in_its_own_area(self) -> None:
        for name, region in [("Ancient Sanctuary: Entrance - Across bridge", "Ancient Sanctuary"),
                             ("Forgotten Battlefield: Fort Ruins - In left ruins near dead end", "Forgotten Battlefield"),
                             ("Isle of the Eyes: Item 2", "Isle of the Eyes"),
                             ("The Crows: Item", "The Crows"),
                             ("Esquies Nest: Get Outta My Way! - Go right from Sunniso", "Esquie's Nest"),
                             ("Monolith: Tainted Lumiere - Left before Expedition Flag", "The Monolith")]:
            self.assertEqual(region, self.multiworld.get_location(name, self.player).parent_region.name)

    def test_old_ids_stay_with_the_first_chest(self) -> None:
        ids = self.world.location_name_to_id
        self.assertEqual(333306, ids["Ancient Sanctuary: Entrance - Across bridge"])
        self.assertEqual(333708, ids["Isle of the Eyes: Item 2"])
        self.assertEqual(333872, ids["Esquies Nest: Get Outta My Way! - Go right from Sunniso"])
