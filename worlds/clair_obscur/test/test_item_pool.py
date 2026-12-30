from . import ClairObscurTestBase, MixinBase
from ..game_data import data


class PoolAssertions(MixinBase):

    def pool_names(self) -> list:
        return [item.name for item in self.multiworld.itempool]

    def test_pool_size_matches_free_locations(self) -> None:
        free = len(self.multiworld.get_unfilled_locations(self.player))
        self.assertEqual(free, len(self.multiworld.itempool))

    def test_journals_never_enter_the_pool(self) -> None:
        journals = self.world.item_name_groups["Journal"]
        self.assertEqual([], [name for name in self.pool_names() if name in journals])


class TestDefaultPool(PoolAssertions, ClairObscurTestBase):
    options = {"goal": "curator"}

    def test_fixed_quantities(self) -> None:
        names = self.pool_names()
        for item_name, expected in [("Progressive Rock", 5), ("Rock Crystal", 3),
                                    ("Healing Tint Shard", 10)]:
            with self.subTest(item=item_name):
                self.assertEqual(expected, names.count(item_name))

    def test_no_chroma_catalyst_anywhere(self) -> None:
        from ..options import CATALYST_ITEMS
        self.assertEqual([], [name for name in self.pool_names() if name in CATALYST_ITEMS])

    def test_upgrades_are_progression_and_pictos_are_not(self) -> None:
        pictos = self.world.item_name_groups["Picto"]
        for item in self.multiworld.itempool:
            if item.name in ("Progressive Weapon Upgrade", "Progressive Pictos Upgrade", "Painted Power"):
                self.assertTrue(item.advancement, item.name)
            elif item.name in pictos:
                self.assertFalse(item.advancement, item.name)
                self.assertTrue(item.useful, item.name)

    def test_enough_progressive_rocks_for_the_hardest_condition(self) -> None:
        deepest = max([cond.get("Progressive Rock", 0) for cond in
                       [c.condition for c in data.connections] + [l.condition for l in data.locations.values()]])
        self.assertGreaterEqual(self.pool_names().count("Progressive Rock"), deepest)

    def test_no_traps_when_the_chance_is_zero(self) -> None:
        traps = self.world.item_name_groups["Trap"]
        self.assertEqual([], [name for name in self.pool_names() if name in traps])

    def test_filler_names_get_copies_on_top_of_their_base_one(self) -> None:
        self.assertGreater(self.pool_names().count("Chroma Pack"), 1)

class TestGestralsOff(PoolAssertions, ClairObscurTestBase):
    options = {"gestral_shuffle": False}

    def test_no_gestral_item_and_no_gestral_location(self) -> None:
        self.assertNotIn("Lost Gestral", self.pool_names())
        gestral_locations = [location.name for location in self.multiworld.get_locations(self.player)
                             if data.locations.get(location.name)
                             and data.locations[location.name].type == "Lost Gestral"]
        self.assertEqual([], gestral_locations)


class TestGestralsOn(PoolAssertions, ClairObscurTestBase):
    options = {"gestral_shuffle": True}

    def test_nine_gestrals_are_shuffled(self) -> None:
        self.assertEqual(9, self.pool_names().count("Lost Gestral"))


class TestMonocoFeetOff(PoolAssertions, ClairObscurTestBase):
    options = {"shuffle_monoco_feet": False}

    def test_no_foot_is_shuffled(self) -> None:
        feet = self.world.item_name_groups["Monoco Foot"]
        self.assertEqual([], [name for name in self.pool_names() if name in feet])


class TestMonocoFeetOn(PoolAssertions, ClairObscurTestBase):
    options = {"shuffle_monoco_feet": True}

    def test_every_foot_is_shuffled_once_as_useful(self) -> None:
        feet = self.world.item_name_groups["Monoco Foot"]
        self.assertEqual(44, len(feet))
        pool = [item for item in self.multiworld.itempool if item.player == self.player]
        shuffled = [item for item in pool if item.name in feet]
        self.assertEqual(sorted(feet), sorted(item.name for item in shuffled))
        for item in shuffled:
            self.assertTrue(item.useful and not item.advancement, item.name)

    def test_the_mod_is_told(self) -> None:
        self.assertEqual(1, self.world.fill_slot_data()["options"]["shuffle_monoco_feet"])


def journal_locations(test) -> list:
    return [location for location in test.multiworld.get_locations(test.player)
            if data.locations.get(location.name) and data.locations[location.name].type == "Journal"]


class TestJournalLocationsOff(PoolAssertions, ClairObscurTestBase):
    options = {"journal_locations": False}

    def test_no_journal_location(self) -> None:
        self.assertEqual([], journal_locations(self))


class TestJournalLocationsOn(PoolAssertions, ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included", "journal_locations": True}

    def test_every_journal_is_a_location(self) -> None:
        self.assertEqual(49, len(journal_locations(self)))

    def test_fracture_survivor_is_a_normal_check_behind_the_old_key(self) -> None:
        from BaseClasses import ItemClassification, LocationProgressType
        location = self.world.get_location("Old Lumiere: Journal - Fracture Survivor")
        self.assertNotEqual(LocationProgressType.EXCLUDED, location.progress_type)
        self.assertTrue(self.world.create_item("Old Key").classification & ItemClassification.progression)
        state = self.multiworld.get_all_state(False)
        self.assertTrue(location.can_reach(state))
        state.remove(self.world.create_item("Old Key"))
        self.assertFalse(location.can_reach(state))

    def test_confirmed_world_map_journals_are_normal_checks(self) -> None:
        from BaseClasses import LocationProgressType
        normal = {location.name for location in journal_locations(self)
                  if location.progress_type != LocationProgressType.EXCLUDED}
        for name in ("Expedition 37", "Expedition 43", "Expedition 47", "Expedition 64",
                     "Julie Search and Rescue", "Verso"):
            self.assertIn(f"World Map: Journal - {name}", normal)

    def test_the_mod_is_told(self) -> None:
        self.assertEqual(1, self.world.fill_slot_data()["options"]["journal_locations"])


class TestGradientAttacksOff(PoolAssertions, ClairObscurTestBase):
    options = {"shuffle_gradient_attacks": False}

    def test_no_gradient_attack_is_shuffled(self) -> None:
        attacks = self.world.item_name_groups["Gradient Attack"]
        self.assertEqual([], [name for name in self.pool_names() if name in attacks])


class TestGradientAttacksOn(PoolAssertions, ClairObscurTestBase):
    options = {"shuffle_gradient_attacks": True}

    def test_every_gradient_attack_is_shuffled_once_as_useful(self) -> None:
        attacks = self.world.item_name_groups["Gradient Attack"]
        self.assertEqual(15, len(attacks))
        pool = [item for item in self.multiworld.itempool if item.player == self.player]
        shuffled = [item for item in pool if item.name in attacks]
        self.assertEqual(sorted(attacks), sorted(item.name for item in shuffled))
        for item in shuffled:
            self.assertTrue(item.useful and not item.advancement, item.name)

    def test_the_mod_is_told(self) -> None:
        self.assertEqual(1, self.world.fill_slot_data()["options"]["shuffle_gradient_attacks"])


class TestPainterSkillsOff(PoolAssertions, ClairObscurTestBase):
    options = {"shuffle_painter_skills": False}

    def test_painter_skills_are_not_shuffled(self) -> None:
        self.assertNotIn("Maelle's Painter Skills", self.pool_names())
        self.assertNotIn("Gustave's Memoire", self.pool_names())


class TestPainterSkillsOn(PoolAssertions, ClairObscurTestBase):
    options = {"shuffle_painter_skills": True}

    def test_painter_skills_are_shuffled_once_as_useful(self) -> None:
        for name in ("Maelle's Painter Skills", "Gustave's Memoire"):
            pool = [item for item in self.multiworld.itempool if item.player == self.player and item.name == name]
            self.assertEqual(1, len(pool), name)
            self.assertTrue(pool[0].useful and not pool[0].advancement, name)

    def test_the_mod_is_told(self) -> None:
        self.assertEqual(1, self.world.fill_slot_data()["options"]["shuffle_painter_skills"])


class TestTrapsEverywhere(PoolAssertions, ClairObscurTestBase):
    options = {"trap_chance": 100}

    def test_every_filler_slot_became_a_trap(self) -> None:
        names = self.pool_names()
        self.assertIn("Feet Trap", names)
        for filler_name in ["Chroma Pack", "Colour of Lumina"]:
            with self.subTest(item=filler_name):
                self.assertEqual(1, names.count(filler_name), "base copy only, no filler slot")

    def test_every_trap_shows_up_with_default_weights(self) -> None:
        names = self.pool_names()
        for trap in ["Feet Trap", "Gold Tax Trap", "Exhaustion Trap", "Ambush Trap"]:
            with self.subTest(trap=trap):
                self.assertIn(trap, names)

    def test_traps_are_classified_as_traps(self) -> None:
        traps = self.world.item_name_groups["Trap"]
        self.assertEqual({"Feet Trap", "Gold Tax Trap", "Exhaustion Trap", "Ambush Trap"}, set(traps))
        for item in self.multiworld.itempool:
            if item.name in traps:
                self.assertTrue(item.trap, item.name)


class TestTrapWeightsPickOnlyWeightedTraps(PoolAssertions, ClairObscurTestBase):
    options = {"trap_chance": 100,
               "trap_weights": {"Feet Trap": 0, "Gold Tax Trap": 0, "Exhaustion Trap": 5}}

    def test_only_the_weighted_traps_show_up(self) -> None:
        traps = set(self.world.item_name_groups["Trap"])
        in_pool = {name for name in self.pool_names() if name in traps}
        # Ambush Trap keeps its default weight since it isn't set
        self.assertEqual({"Exhaustion Trap", "Ambush Trap"}, in_pool)


class TestAllTrapWeightsZeroMeansNoTraps(PoolAssertions, ClairObscurTestBase):
    options = {"trap_chance": 100,
               "trap_weights": {"Feet Trap": 0, "Gold Tax Trap": 0, "Exhaustion Trap": 0, "Ambush Trap": 0}}

    def test_no_traps_and_filler_instead(self) -> None:
        traps = self.world.item_name_groups["Trap"]
        names = self.pool_names()
        self.assertEqual([], [name for name in names if name in traps])
        self.assertGreater(names.count("Chroma Pack"), 1)


class TestShopsWithoutFightingMerchant(PoolAssertions, ClairObscurTestBase):
    options = {"shopsanity": True, "fighting_merchant": False}

    def test_unlocks_leave_the_pool_and_get_locked_on_the_fights(self) -> None:
        unlocks = self.world.item_name_groups["Merchant Unlock"]
        self.assertEqual([], [name for name in self.pool_names() if name in unlocks])

        fights = [location for location in self.multiworld.get_locations(self.player)
                  if location.name.endswith(" - Fight")]
        self.assertTrue(fights, "shopsanity is on, there should be fight locations")
        for location in fights:
            with self.subTest(location=location.name):
                self.assertIsNotNone(location.item)
                self.assertIn(location.item.name, unlocks)


class TestExclusionFillerMode(ClairObscurTestBase):
    options = {"exclude_superbosses": "filler", "exclude_endless_tower": "filler",
               "exclude_endgame_locations": "included", "goal": "simon"}

    def test_superbosses_are_marked_excluded(self) -> None:
        from BaseClasses import LocationProgressType
        superbosses = [name for name, loc in data.locations.items() if loc.type == "Superboss"]
        self.assertTrue(superbosses)
        for name in superbosses:
            with self.subTest(location=name):
                location = self.multiworld.get_location(name, self.player)
                self.assertEqual(LocationProgressType.EXCLUDED, location.progress_type)

class TestFillerWeightsDefault(PoolAssertions, ClairObscurTestBase):
    options = {"goal": "curator"}

    def test_the_rotation_follows_the_default_weights(self) -> None:
        names = self.pool_names()

        lumina = names.count("Colour of Lumina")
        packs = names.count("Chroma Pack")
        self.assertGreater(lumina, 1)
        self.assertGreater(packs, 1, "both default fillers rotate")


class TestFillerWeightZeroed(PoolAssertions, ClairObscurTestBase):
    options = {"filler_weights": {"Chroma Pack": 0}}

    def test_a_zeroed_filler_only_keeps_its_base_copy(self) -> None:
        # the base item from items.json still enters the pool, only the rotation drops it
        self.assertEqual(1, self.pool_names().count("Chroma Pack"))
        self.assertGreater(self.pool_names().count("Colour of Lumina"), 1)


class TestFillerWeightPartialOverride(PoolAssertions, ClairObscurTestBase):
    options = {"filler_weights": {"Chroma Pack": 50}}

    def test_the_other_weights_keep_their_default(self) -> None:
        names = self.pool_names()
        self.assertGreater(names.count("Chroma Pack"), names.count("Colour of Lumina"))
        self.assertGreater(names.count("Colour of Lumina"), 1)


class TestEveryFillerWeightZero(ClairObscurTestBase):
    options = {"filler_weights": {name: 0 for name in
                                  ["Colour of Lumina", "Chroma Pack"]}}
    auto_construct = False

    def test_it_refuses_to_generate(self) -> None:
        from Options import OptionError
        with self.assertRaises(OptionError):
            self.world_setup()

class CosmeticAssertions(PoolAssertions):

    def cosmetic_names(self) -> set[str]:
        return self.world.item_name_groups["Outfit"] | self.world.item_name_groups["Hairstyle"]

    def pooled_cosmetics(self) -> list[str]:
        cosmetics = self.cosmetic_names()
        return sorted(name for name in self.pool_names() if name in cosmetics)

    def test_slot_data_lists_exactly_the_pooled_cosmetics(self) -> None:
        self.assertEqual(self.pooled_cosmetics(), self.world.fill_slot_data()["shuffled_cosmetics"])

    def test_cosmetics_are_never_progression(self) -> None:
        cosmetics = self.cosmetic_names()
        for item in self.multiworld.itempool:
            if item.name in cosmetics:
                self.assertFalse(item.advancement, item.name)


class TestCosmeticsOff(CosmeticAssertions, ClairObscurTestBase):
    options = {"cosmetic_shuffle": False}

    def test_no_cosmetic_in_the_pool(self) -> None:
        self.assertEqual([], self.pooled_cosmetics())


class TestCosmeticsOn(CosmeticAssertions, ClairObscurTestBase):
    options = {"cosmetic_shuffle": True}

    def test_every_cosmetic_is_shuffled_once(self) -> None:
        from .. import DELUXE_COSMETICS
        self.assertEqual(sorted(self.cosmetic_names() - DELUXE_COSMETICS), self.pooled_cosmetics())

    def test_every_party_member_has_cosmetics(self) -> None:
        for character in ["Gustave", "Lune", "Maelle", "Monoco", "Sciel", "Verso"]:
            with self.subTest(character=character):
                self.assertTrue(any(name.startswith(character + " - ") for name in self.pooled_cosmetics()))

    def test_cosmetics_replace_filler_not_real_items(self) -> None:
        self.assertGreater(self.pool_names().count("Chroma Pack"), 0)
        for upgrade in ("Progressive Weapon Upgrade", "Progressive Pictos Upgrade"):
            self.assertEqual(self.world.upgrade_count, self.pool_names().count(upgrade))


class TestDefaultAndStoryLooksAreShuffled(CosmeticAssertions, ClairObscurTestBase):
    options = {"cosmetic_shuffle": True}

    def test_default_and_story_looks_are_in_the_pool(self) -> None:
        for name in ("Gustave - Expedition Outfit", "Gustave - Default Hairstyle", "Verso - No Armband Outfit",
                     "Maelle - Real Maelle Outfit", "Maelle - Ponytail White Hairstyle"):
            with self.subTest(item=name):
                self.assertIn(name, self.pooled_cosmetics())

    def test_no_starting_looks_without_the_option(self) -> None:
        self.assertEqual({}, self.world.fill_slot_data()["starting_looks"])


class StartingLooksAssertions(CosmeticAssertions):

    def starting_looks(self) -> dict:
        return self.world.fill_slot_data()["starting_looks"]

    def test_every_party_member_gets_an_own_outfit_and_hairstyle(self) -> None:
        looks = self.starting_looks()
        self.assertEqual({"Gustave", "Lune", "Maelle", "Monoco", "Sciel", "Verso"}, set(looks))
        for character, look in looks.items():
            with self.subTest(character=character):
                self.assertIn(look["outfit"], self.world.item_name_groups["Outfit"])
                self.assertIn(look["hairstyle"], self.world.item_name_groups["Hairstyle"])
                self.assertTrue(look["outfit"].startswith(character + " - "))
                self.assertTrue(look["hairstyle"].startswith(character + " - "))


class TestStartingLooksWithCosmeticShuffle(StartingLooksAssertions, ClairObscurTestBase):
    options = {"cosmetic_shuffle": True, "randomize_starting_looks": True}

    def starting_pieces(self) -> list[str]:
        return sorted(name for look in self.starting_looks().values() for name in look.values())

    def test_slot_data_lists_exactly_the_pooled_cosmetics(self) -> None:
        # The starting pieces are shuffled too, but given at the start instead of placed
        self.assertEqual(sorted(self.pooled_cosmetics() + self.starting_pieces()),
                         self.world.fill_slot_data()["shuffled_cosmetics"])

    def test_starting_pieces_are_precollected_not_pooled(self) -> None:
        precollected = [item.name for item in self.multiworld.precollected_items[self.player]]
        for name in self.starting_pieces():
            with self.subTest(item=name):
                self.assertIn(name, precollected)
                self.assertNotIn(name, self.pooled_cosmetics())

    def test_every_other_cosmetic_is_pooled(self) -> None:
        from .. import DELUXE_COSMETICS
        self.assertEqual(sorted(self.cosmetic_names() - DELUXE_COSMETICS - set(self.starting_pieces())),
                         self.pooled_cosmetics())

    def test_deluxe_cosmetics_are_never_starting_looks(self) -> None:
        from .. import DELUXE_COSMETICS
        self.assertEqual([], [name for name in self.starting_pieces() if name in DELUXE_COSMETICS])


class TestStartingLooksWithoutCosmeticShuffle(StartingLooksAssertions, ClairObscurTestBase):
    options = {"cosmetic_shuffle": False, "randomize_starting_looks": True}

    def test_nothing_is_precollected_or_pooled(self) -> None:
        cosmetics = self.cosmetic_names()
        self.assertEqual([], self.pooled_cosmetics())
        self.assertEqual([], [item.name for item in self.multiworld.precollected_items[self.player]
                              if item.name in cosmetics])
        self.assertEqual([], self.world.fill_slot_data()["shuffled_cosmetics"])


class TestDeluxeCosmetics(CosmeticAssertions, ClairObscurTestBase):
    options = {"cosmetic_shuffle": True, "deluxe_edition_cosmetics": True}

    def test_every_cosmetic_including_deluxe_is_shuffled(self) -> None:
        self.assertEqual(sorted(self.cosmetic_names()), self.pooled_cosmetics())

    def test_there_are_24_deluxe_cosmetics_and_all_are_items(self) -> None:
        from .. import DELUXE_COSMETICS
        self.assertEqual(24, len(DELUXE_COSMETICS))
        self.assertLessEqual(DELUXE_COSMETICS, self.cosmetic_names())


class TestDeluxeCosmeticsNeedCosmeticShuffle(CosmeticAssertions, ClairObscurTestBase):
    options = {"cosmetic_shuffle": False, "deluxe_edition_cosmetics": True}

    def test_no_cosmetic_in_the_pool(self) -> None:
        self.assertEqual([], self.pooled_cosmetics())


def beach_locations(test: ClairObscurTestBase) -> list:
    return [location for location in test.multiworld.get_locations(test.player)
            if data.locations.get(location.name) and data.locations[location.name].type == "Gestral Beach"]


class TestGestralBeachRewardsExcluded(PoolAssertions, ClairObscurTestBase):
    options = {"gestral_beach_rewards": "excluded"}

    def test_no_beach_location(self) -> None:
        self.assertEqual([], beach_locations(self))


class TestGestralBeachRewardsFiller(PoolAssertions, ClairObscurTestBase):
    options = {"gestral_beach_rewards": "filler"}

    def test_nine_beach_locations_marked_excluded(self) -> None:
        from BaseClasses import LocationProgressType
        locations = beach_locations(self)
        self.assertEqual(9, len(locations))
        for location in locations:
            with self.subTest(location=location.name):
                self.assertEqual(LocationProgressType.EXCLUDED, location.progress_type)


class TestGestralBeachRewardsIncluded(PoolAssertions, ClairObscurTestBase):
    options = {"gestral_beach_rewards": "included"}

    def test_nine_beach_locations_can_hold_anything(self) -> None:
        from BaseClasses import LocationProgressType
        locations = beach_locations(self)
        self.assertEqual(9, len(locations))
        for location in locations:
            with self.subTest(location=location.name):
                self.assertEqual(LocationProgressType.DEFAULT, location.progress_type)


class TestQuestItems(ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included", "char_shuffle": True}

    REWARDS = {
        "Flying Waters: Demineur - Return the Intact Mine": "Intact Mine",
        "Esoteric Ruins: Portier - Give the Wood Boards": "Wood Boards",
        "Spring Meadows: Jar - Give the Resin": "Resin",
        "Gestral Village: Karatom - Defeat the Ultimate Sakapatate": "Mushroom",
    }

    def test_hand_in_rewards_only_hold_filler_and_need_their_item(self) -> None:
        from BaseClasses import LocationProgressType
        for name, item in self.REWARDS.items():
            with self.subTest(location=name):
                location = self.world.get_location(name)
                self.assertEqual(LocationProgressType.EXCLUDED, location.progress_type)
                state = self.multiworld.get_all_state(False)
                self.assertTrue(location.can_reach(state))
                state.remove(self.world.create_item(item))
                self.assertFalse(location.can_reach(state))

    def test_karatom_needs_gustave(self) -> None:
        location = self.world.get_location("Gestral Village: Karatom - Defeat the Ultimate Sakapatate")
        state = self.multiworld.get_all_state(False)
        state.remove(self.world.create_item("Gustave"))
        self.assertFalse(location.can_reach(state))

    def test_old_key_is_filler_without_journal_locations(self) -> None:
        from BaseClasses import ItemClassification
        self.assertEqual(ItemClassification.filler, self.world.create_item("Old Key").classification)

    def test_reclassified_items(self) -> None:
        from BaseClasses import ItemClassification
        for name in ("Shape of Health", "Shape of Energy", "Shape of Life", "Barrier Breaker"):
            self.assertEqual(ItemClassification.useful, self.world.create_item(name).classification, name)
        self.assertEqual(ItemClassification.filler, self.world.create_item("Weird Pictos").classification)
        for name in ("Eternal Ice", "Intact Mine", "Wood Boards", "Resin", "Mushroom"):
            self.assertTrue(self.world.create_item(name).classification & ItemClassification.progression, name)


class TestJarFreeAim(ClairObscurTestBase):
    options = {"goal": "simon", "shuffle_free_aim": True}

    def test_jar_needs_free_aim_to_light_the_lamp(self) -> None:
        location = self.world.get_location("Spring Meadows: Jar - Give the Resin")
        state = self.multiworld.get_all_state(False)
        state.remove(self.world.create_item("Free Aim"))
        self.assertFalse(location.can_reach(state))


class TestGrandisExtraStock(ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included", "shopsanity": True}

    def test_grandis_extra_stock_needs_the_eternal_ice(self) -> None:
        extras = [location for location in self.multiworld.get_locations(self.player)
                  if location.name.startswith("Merchant (Monoco's Station): Grandis - Extra Item")]
        self.assertTrue(extras)
        state = self.multiworld.get_all_state(False)
        self.assertTrue(all(location.can_reach(state) for location in extras))
        state.remove(self.world.create_item("Eternal Ice"))
        self.assertFalse(any(location.can_reach(state) for location in extras))


class TestAutoEquipCosmetics(ClairObscurTestBase):
    options = {"auto_equip_cosmetics": True}

    def test_sent_to_the_mod(self) -> None:
        self.assertEqual(1, self.world.fill_slot_data()["options"]["auto_equip_cosmetics"])


class TestShuffleEnemies(ClairObscurTestBase):
    options = {"shuffle_enemies": "full"}

    def test_sent_to_the_mod(self) -> None:
        self.assertEqual(2, self.world.fill_slot_data()["options"]["shuffle_enemies"])


class TestFamilyPortrait(ClairObscurTestBase):
    options = {"goal": "simon", "exclude_endgame_locations": "included"}

    def test_portrait_pickup_is_a_sky_check_behind_four_rocks(self) -> None:
        from BaseClasses import LocationProgressType
        location = self.world.get_location("World Map: The Canvas - Family Portrait")
        self.assertEqual(LocationProgressType.DEFAULT, location.progress_type)
        self.assertEqual("WM: Sky", location.parent_region.name)
        state = self.multiworld.get_all_state(False)
        state.remove(self.world.create_item("Progressive Rock"))
        state.remove(self.world.create_item("Progressive Rock"))
        self.assertFalse(location.can_reach(state))

    def test_atelier_checks_need_the_portrait(self) -> None:
        for name in ("Manor: Renoir's Atelier", "Manor: Journal - Unknown (Renoir's Atelier)"):
            if name not in self.multiworld.regions.location_cache[self.player]:
                continue
            with self.subTest(location=name):
                state = self.multiworld.get_all_state(False)
                state.remove(self.world.create_item("Manor Family Canvas"))
                self.assertFalse(self.world.get_location(name).can_reach(state))


class TestFamilyPortraitPaintressGoal(ClairObscurTestBase):
    options = {"goal": "paintress", "exclude_endgame_locations": "excluded"}

    def test_portrait_pickup_is_in_a_paintress_seed(self) -> None:
        self.assertIn("World Map: The Canvas - Family Portrait", self.multiworld.regions.location_cache[self.player])
