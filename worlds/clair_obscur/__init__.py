from typing import Any, ClassVar

import settings
from BaseClasses import ItemClassification, Tutorial
from Options import OptionError
from worlds.AutoWorld import WebWorld, World
from .const import BASE_OFFSET, MAX_GEAR_LEVEL, GOAL_REGIONS, GOAL_LEVEL_CAPS, OLD_KEY
from .game_data import data
from .items import create_item_name_to_ap_id, ClairObscurItem, offset_item_value, \
    create_item_groups, reverse_offset_item_value
from .locations import create_location_name_to_ap_id, create_location_groups, create_locations
from .options import OPTIONS_GROUP, ClairObscurOptions, ChromaPackType, MaxEquipLevel, Goal, \
    ExcludeEndgameLocations, CONSUMABLE_ITEMS, DEFAULT_CONSUMABLE_AMOUNT, ConsumableRollType, DEFAULT_FILLER_WEIGHTS, DEFAULT_TRAP_WEIGHTS, \
    FILLER_ITEMS, DEFAULT_FILLER_SEQUENCE, CATALYST_ITEMS
from .regions import create_regions, connect_regions
from .rules import set_rules
from . import tracker
from .upgrades import UPGRADE_ITEMS, WEAPON_UPGRADE, PICTOS_UPGRADE, effective_upgrade_count, upgrade_levels, \
    upgrades_needed

COSMETIC_TYPES = ("Outfit", "Hairstyle")
MONOCO_FOOT_TYPE = "Monoco Foot"
GRADIENT_ATTACK_TYPE = "Gradient Attack"
SKILL_UNLOCK_TYPE = "Skill Unlock"
PARTY_MEMBERS = ("Gustave", "Lune", "Maelle", "Monoco", "Sciel", "Verso")
# Paid content: only shuffled with deluxe_edition_cosmetics, never a starting look
DELUXE_COSMETICS = frozenset(
    [f"{character} - {look}" for character in PARTY_MEMBERS
     for look in ("Flowers Hairstyle", "Flower Suit Outfit", "Gommage Outfit")]
    + [f"{character} - {look}" for character in ("Gustave", "Maelle", "Verso")
       for look in ("Clair Outfit", "Obscur Outfit")]
)

# How many of each item to generate. Anything not here is added only once
ITEM_AMOUNTS = {
    "Progressive Rock": 5,
    "Rock Crystal": 3,
    "Lost Gestral": 9,

    "Shape of Health": 2,
    "Shape of Life": 2,
    "Shape of Energy": 2,
    "Healing Tint Shard": 10,
    "Energy Tint Shard": 10,
    "Revive Tint Shard": 10,
    "Chroma Elixir Shard": 4,
}

class WebClairObscur(WebWorld):
    """
    Webhost for Clair Obscur Expedition 33.
    """

    theme = "stone"

    setup = Tutorial(
        "Multiworld Setup Guide",
        "Setup guide for Clair Obscur Expedition 33.",
        "English",
        "setup_en.md",
        "setup/en",
        ["Démorck"]
    )

    tutorials = [setup]
    option_groups = OPTIONS_GROUP

class ClairObscurSettings(settings.Group):
    """
    Host side settings for Clair Obscur Expedition 33
    """
    class UTPoptrackerPath(settings.FilePath):
        """Path to the Clair Obscur PopTracker pack zip, for Universal Tracker's map tab."""
        description = "Clair Obscur PopTracker pack zip file"
        required = False

    ut_poptracker_path: UTPoptrackerPath | str = UTPoptrackerPath()

class ClairObscurWorld(World):
    game = "Clair Obscur Expedition 33"
    web = WebClairObscur()
    topology_present = True

    item_pool: list[ClairObscurItem]
    shuffled_cosmetics: list[str]
    starting_looks: dict[str, dict[str, str]]
    upgrade_count: int
    upgrade_levels: list[int]
    filler_sequence: list[str] = DEFAULT_FILLER_SEQUENCE
    consumables_amounts: dict[str, tuple[int, int]]
    shop_sizes: dict[str, tuple[int, int]]

    options_dataclass = ClairObscurOptions
    options: ClairObscurOptions

    allow_surplus_items = True

    item_name_to_id = create_item_name_to_ap_id()
    location_name_to_id = create_location_name_to_ap_id()

    item_name_groups = create_item_groups(data.items)
    location_name_groups = create_location_groups(data.locations)

    required_client_version = (0, 6, 3)

    settings: ClassVar[ClairObscurSettings]
    tracker_world: ClassVar[dict[str, Any]] = tracker.tracker_world
    # Universal Tracker collects this in a second pass to show sequence breaks. It is never in the pool,
    # so generation never relies on it
    glitches_item_name = tracker.SEQUENCE_BREAK
    # Universal Tracker regenerates the world from the player's yaml, passing it the seed's slot data through
    # interpret_slot_data. Don't set ut_can_gen_without_yaml: UT would then use an empty yaml, and every option a
    # seed's slot data doesn't have (area logic on older seeds) would be its default instead of the player's

    @staticmethod
    def interpret_slot_data(slot_data: dict[str, Any]) -> dict[str, Any]:
        return slot_data

    def tracker_slot_data(self) -> dict[str, Any] | None:
        """The real seed's slot data when Universal Tracker is regenerating this world, else None"""
        return getattr(self.multiworld, "re_gen_passthrough", {}).get(self.game)

    def apply_tracker_options(self, slot_data: dict[str, Any]) -> None:
        """Take the seed's options over the yaml's: a seed from before an option was in slot data keeps the yaml's"""
        for name, value in slot_data.get("options", {}).items():
            option = getattr(self.options, name, None)
            if option is not None:
                setattr(self.options, name, type(option).from_any(value))
    highest_location_level = MAX_GEAR_LEVEL

    def upgrades_needed(self, level: int) -> int:
        """
        How many Progressive Weapon Upgrades (and as many Pictos Upgrades) are needed to reach a gear level
        """
        return upgrades_needed(self.upgrade_levels, level)

    def has_gear_level(self, level: int):
        """
        Access rule: enough weapon and pictos upgrades for `level`
        """
        needed = self.upgrades_needed(level)
        counts = {WEAPON_UPGRADE: needed, PICTOS_UPGRADE: needed}
        return lambda state, pl=self.player: state.has_all_counts(counts, pl)             or state.has(tracker.SEQUENCE_BREAK, pl)

    def generate_early(self) -> None:
        tracker_slot_data = self.tracker_slot_data()
        if tracker_slot_data:
            self.apply_tracker_options(tracker_slot_data)

        if self.options.max_chroma_pack < self.options.min_chroma_pack:
            self.options.max_chroma_pack.value = self.options.min_chroma_pack.value

        if self.options.max_price_shop < self.options.min_price_shop:
            self.options.max_price_shop.value = self.options.min_price_shop.value

        self.shop_sizes = self.roll_shop_sizes()

        self.consumables_amounts: dict[str, tuple[int, int]] = {}
        for name in sorted(CONSUMABLE_ITEMS):
            low = self.options.consumable_min.value.get(name, DEFAULT_CONSUMABLE_AMOUNT)
            high = self.options.consumable_max.value.get(name, DEFAULT_CONSUMABLE_AMOUNT)
            self.consumables_amounts[name] = (low, max(low, high))

        weights = { name: DEFAULT_FILLER_WEIGHTS[name] for name in FILLER_ITEMS }
        weights.update(self.options.filler_weights.value)

        self.filler_sequence = [name for name in sorted(weights) for _ in range(weights[name])]
        if not self.filler_sequence:
            raise OptionError("Clair Obscur Expedition 33: every filler weight is 0, at least one has to "
                              "be above it to fill the item pool")

        # Guard is goal.value is empty (one at random)
        if not self.options.goal.value:
            self.options.goal.value = {self.random.choice(sorted(GOAL_REGIONS))}

        self.highest_location_level = MAX_GEAR_LEVEL
        if self.options.exclude_endgame_locations != ExcludeEndgameLocations.option_included:
            self.highest_location_level = max(GOAL_LEVEL_CAPS.get(name, MAX_GEAR_LEVEL)
                                              for name in self.options.goal.value)

        # Needed before regions: their access rules use the upgrade curve
        max_level = self.max_gear_level()
        self.upgrade_count = effective_upgrade_count(self.options.progressive_upgrade_count.value, max_level)
        self.upgrade_levels = upgrade_levels(self.upgrade_count, max_level)

        if tracker_slot_data:
            self.use_tracker_rolls(tracker_slot_data)

    def use_tracker_rolls(self, slot_data: dict[str, Any]) -> None:
        """What generation rolled at random, as the seed has it: shop sizes and the upgrade curve"""
        for shop_name, prices in slot_data.get("shops", {}).items():
            if shop_name in self.shop_sizes:
                self.shop_sizes[shop_name] = (len(prices.get("prices", [])), len(prices.get("extra_prices", [])))
        levels = slot_data.get("upgrade_levels")
        if levels:
            self.upgrade_levels = list(levels)
            self.upgrade_count = len(levels) - 1

    def create_items(self) -> None:
        self.item_pool = []

        excluded_types = ["Journal", "Character", "Trap", "Gear upgrade", *COSMETIC_TYPES]
        if not (self.options.shopsanity and self.options.fighting_merchant): excluded_types.append("Merchant Unlock")
        if not self.options.shuffle_monoco_feet: excluded_types.append(MONOCO_FOOT_TYPE)
        if not self.options.shuffle_gradient_attacks: excluded_types.append(GRADIENT_ATTACK_TYPE)
        if not self.options.shuffle_painter_skills: excluded_types.append(SKILL_UNLOCK_TYPE)
        excluded_names = list(CATALYST_ITEMS)
        if not self.options.gestral_shuffle: excluded_names.append("Lost Gestral")
        if not self.options.shuffle_free_aim: excluded_names.append("Free Aim")

        for item_id, item_data in data.items.items():
            if item_data.type in excluded_types or item_data.name in excluded_names:
                continue

            for _ in range(ITEM_AMOUNTS.get(item_data.name, 1)):
                self.item_pool.append(self.create_item_by_id(item_id))

        for upgrade in UPGRADE_ITEMS:
            self.item_pool += [self.create_item(upgrade) for _ in range(self.upgrade_count)]

        if self.options.char_shuffle:
            #Create items for characters if character shuffle is on.
            chars = ["Gustave", "Maelle", "Lune", "Sciel", "Monoco", "Verso"]
            starting_char = self.options.starting_char.current_option_name
            for char in chars:
                char_item = self.create_item(char)
                if char == starting_char:
                    self.push_precollected(char_item)
                else:
                    self.item_pool.append(char_item)

        free_locations = len(self.multiworld.get_unfilled_locations(self.player))

        self.starting_looks = self.roll_starting_looks() if self.options.randomize_starting_looks else {}

        # Cosmetics only take filler slots: when there are not enough, a random subset is shuffled
        self.shuffled_cosmetics = []
        if self.options.cosmetic_shuffle:
            # The starting looks are owned from the start, so they never take a slot
            starting = sorted(name for look in self.starting_looks.values() for name in look.values())
            for name in starting:
                self.push_precollected(self.create_item(name))

            excluded = set(starting) if self.options.deluxe_edition_cosmetics else set(starting) | DELUXE_COSMETICS
            cosmetics = sorted(item.name for item in data.items.values()
                               if item.type in COSMETIC_TYPES and item.name not in excluded)
            room = max(free_locations - len(self.item_pool), 0)
            if len(cosmetics) > room:
                cosmetics = sorted(self.random.sample(cosmetics, room))
            self.shuffled_cosmetics = sorted(starting + cosmetics)
            self.item_pool += [self.create_item(name) for name in cosmetics]

        #Add filler to match the amount of locations
        remaining_items_to_generate = free_locations - len(self.item_pool)

        if remaining_items_to_generate < 0:
            raise OptionError(f"Clair Obscur Expedition 33: the item pool holds {len(self.item_pool)} items but only "
                            f"{free_locations} locations are open. Include more locations or pick a further goal"
            )

        trap_weights = dict(DEFAULT_TRAP_WEIGHTS)
        trap_weights.update(self.options.trap_weights.value)
        trap_names = sorted(name for name, weight in trap_weights.items() if weight > 0)
        # Every trap weight at 0 means no traps, whatever the chance says
        trap_chance = self.options.trap_chance.value if trap_names else 0
        for i in range(0, remaining_items_to_generate):
            if self.random.randint(1, 100) <= trap_chance:
                item_name = self.random.choices(trap_names, [trap_weights[name] for name in trap_names])[0]
            else:
                item_name = self.filler_sequence[i % len(self.filler_sequence)]
            self.item_pool.append(self.create_item(item_name))

        self.multiworld.itempool += self.item_pool

    def fill_slot_data(self) -> dict[str, Any]:
        slot_data: dict[str, Any] = {
            "options": self.options.as_dict(
                "goal", "goal_requirement",
                "char_shuffle", "party_size_logic", "starting_char", "gestral_shuffle", "shuffle_free_aim", "shuffle_monoco_feet", "shuffle_gradient_attacks", "shuffle_painter_skills", "journal_locations",
                # Only Universal Tracker reads these: they shape locations and logic
                "area_logic", "fighting_merchant", "progressive_upgrade_count",
                "max_equip_level", "custom_max_equip_level",
                "exclude_endgame_locations", "exclude_endless_tower", "exclude_superbosses",
                "gestral_beach_rewards",

                # Enemies
                "shuffle_enemies",

                # Chroma
                "chroma_pack_type", "min_chroma_pack", "max_chroma_pack",

                # Consumables
                "shared_lumina",

                # Traps
                "gold_tax_percent",

                # Cosmetics
                "cosmetic_shuffle", "deluxe_edition_cosmetics", "randomize_starting_looks", "auto_equip_cosmetics",

                # SHOP
                "shopsanity", "location_per_shop", "extra_location_per_shop", "randomize_shop_sizes",
                "show_shop_items", "create_hint"
            ),

            "totals": {
                "pictos": len(self.item_name_groups["Picto"]),
                "weapons": len(self.item_name_groups["Weapon"]),
            },
        }

        if self.options.chroma_pack_type == ChromaPackType.option_random_fixed_range:
            slot_data["chroma"] = self.random.randint(self.options.min_chroma_pack.value,
                                                      self.options.max_chroma_pack.value)

        slot_data["consumables"] = self.consumable_slot_data()
        slot_data["max_gear_level"] = self.max_gear_level()
        slot_data["exclusion_level"] = self.highest_location_level

        # Gear level for 0..N upgrades received, the same curve for weapons and pictos
        slot_data["upgrade_levels"] = self.upgrade_levels

        if self.options.shopsanity:
            slot_data["shops"] = self.shop_slot_data()

        # The client blocks the vanilla sources of these and only these
        slot_data["shuffled_cosmetics"] = self.shuffled_cosmetics
        # The client puts these on each party member once, when the save starts
        slot_data["starting_looks"] = self.starting_looks

        return slot_data


    def max_gear_level(self) -> int:
        """
        Return the maximum gear level for this slot based on settings
        """
        if self.options.max_equip_level == MaxEquipLevel.option_custom:
            return self.options.custom_max_equip_level.value

        return self.highest_location_level

    def roll_starting_looks(self) -> dict[str, dict[str, str]]:
        """
        Pick a random outfit and hairstyle for every party member, by AP item name
        """
        looks = {}
        for character in PARTY_MEMBERS:
            look = {}
            for item_type, key in (("Outfit", "outfit"), ("Hairstyle", "hairstyle")):
                choices = sorted(name for name in self.item_name_groups[item_type]
                                 if name.startswith(character + " - ") and name not in DELUXE_COSMETICS)
                look[key] = self.random.choice(choices)
            looks[character] = look
        return looks

    def roll_shop_sizes(self) -> dict[str, tuple[int, int]]:
        """
        How many normal and extra locations each shop has, keyed by shop name.
        Without Randomize Shop Sizes every shop gets the Location Per Shop options as they are.
        """
        high = self.options.location_per_shop.value
        extra_high = self.options.extra_location_per_shop.value
        low, extra_low = high, extra_high
        if self.options.randomize_shop_sizes:
            low = min(self.options.min_location_per_shop.value, high)
            extra_low = min(self.options.min_extra_location_per_shop.value, extra_high)

        sizes: dict[str, tuple[int, int]] = {}
        for shop_name in sorted(data.shops):
            shop = data.shops[shop_name]
            # Only roll when there is a range, so a seed without the option keeps the same random sequence
            slots = self.random.randint(low, high) if low < high else high
            extra_slots = 0
            if shop.unlock_item:
                extra_slots = self.random.randint(extra_low, extra_high) if extra_low < extra_high else extra_high
            sizes[shop_name] = (slots, extra_slots)

        return sizes

    def shop_slot_data(self) -> dict[str, dict[str, list[int]]]:
        """
        One price per location of each shop: the length of each list is also the shop's size for the client
        """
        shops: dict[str, dict[str, list[int]]] = {}
        low = self.options.min_price_shop.value
        high = self.options.max_price_shop.value

        for shop_name in data.shops:
            slots, extra_slots = self.shop_sizes[shop_name]
            shops[shop_name] = {
                "prices": [self.random.randint(low, high) for _ in range(slots)],
                "extra_prices": [self.random.randint(low, high) for _ in range(extra_slots)],
            }

        return shops

    def consumable_slot_data(self) -> dict[str, list[int]]:
        """
        How much each consumable gives, as a [min, max] the client rolls inside
        A fixed roll is just min == max so the client does the same thing regardless the option
        """
        amounts = {}
        for name, (low, high) in self.consumables_amounts.items():
            if self.options.consumable_roll_type == ConsumableRollType.option_random_fixed_range:
                rolled = self.random.randint(low, high)
                amounts[name] = [rolled, rolled]
            else:
                amounts[name] = [low, high]

        return amounts

    def create_item(self, name: str) -> ClairObscurItem:
        if name == tracker.SEQUENCE_BREAK:
            # Event item with no ID: only Universal Tracker creates it
            return ClairObscurItem(name, ItemClassification.progression, None, self.player)
        return self.create_item_by_id(reverse_offset_item_value(self.item_name_to_id[name]))

    def create_item_by_id(self, item_id: int) -> ClairObscurItem:
        item_data = data.items[item_id]
        classification = item_data.classification
        if item_data.name == OLD_KEY and not self.options.journal_locations:
            classification = ItemClassification.filler

        return ClairObscurItem(item_data.name, classification, offset_item_value(item_id), self.player)

    def get_pre_fill_items(self) -> list[ClairObscurItem]:
        return [self.create_item(self.get_filler_item_name())]

    def get_filler_item_name(self) -> str:
        return self.random.choice(self.filler_sequence)

    def create_regions(self) -> None:
        regions = create_regions(self)
        connect_regions(self)
        create_locations(self, regions)

    def set_rules(self):
        set_rules(self)
