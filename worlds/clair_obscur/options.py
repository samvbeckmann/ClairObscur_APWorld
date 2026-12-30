from dataclasses import dataclass
from Options import Choice, DefaultOnToggle, PerGameCommonOptions, StartInventory, OptionGroup, Toggle, Range, OptionCounter, OptionSet
from worlds.clair_obscur.const import GOAL_REGIONS

# Gear levels come from Progressive Weapon/Pictos Upgrades: catalysts never enter the pool
CATALYST_ITEMS = frozenset({
    "Chroma Catalyst",
    "Polished Chroma Catalyst",
    "Resplendent Chroma Catalyst",
    "Grandiose Chroma Catalyst",
    "Perfect Chroma Catalyst",
})

CONSUMABLE_ITEMS = frozenset({
    "Colour of Lumina",
})

DEFAULT_CONSUMABLE_AMOUNT = 5

# How ofter each filer shows up in the rotation that fill the pool
# Could add an option to modify this
FILLER_ITEMS = CONSUMABLE_ITEMS | { "Chroma Pack" }

DEFAULT_FILLER_WEIGHTS = {
    "Colour of Lumina": 10,
    "Chroma Pack": 10,
}

# Every trap, and how often each one is picked when a filler becomes a trap
DEFAULT_TRAP_WEIGHTS = {
    "Feet Trap": 10,
    "Gold Tax Trap": 10,
    "Exhaustion Trap": 10,
    "Ambush Trap": 10,
}
TRAP_ITEMS = frozenset(DEFAULT_TRAP_WEIGHTS)

DEFAULT_FILLER_SEQUENCE = [name for name in sorted(DEFAULT_FILLER_WEIGHTS)
                           for _ in range(DEFAULT_FILLER_WEIGHTS[name])]

class Goal(OptionSet):
    """
    The victory condition for your run. Pick one or several.
    Allowed values: paintress, curator, clea, painted_love, simon, osquio
    Leaving it empty rolls one for you.
    Curator is the one in Lumiere Act 3
    """
    display_name = "Goal"
    valid_keys = frozenset(GOAL_REGIONS)
    default = frozenset({"curator"})

class GoalRequirement(Choice):
    """
    Only matters when you picked several goals.
    All: every goal has to be done to win.
    Any: the first one you reach wins, you choose your route in game.
    """
    display_name = "Goal Requirement"
    option_all = 0
    option_any = 1
    default = 0

class ExcludeEndgameLocations(Choice):
    """
    Determines how to handle locations higher level than the set goal, if the goal is Paintress or Curator.
    Excluded: Locations won't be added to the pool.
    Filler: Locations will only contain filler items.
    Included: All locations are included.
    """
    display_name = "Exclude Endgame Locations"
    option_excluded = 0
    option_filler = 1
    option_included = 2
    default = 0

class ExcludeEndlessTower(Choice):
    """
    Determines how to handle Endless Tower locations.
    This applies to shining items on the ground inside the tower and the floors. The chest underneath the right
    staircase, at the tower's entrance, is always included.
    Excluded: Locations won't be added to the pool.
    Filler: Locations will only contain filler items.
    Included: All locations are included.
    """
    display_name = "Exclude Endless Tower"
    option_excluded = 0
    option_filler = 1
    option_included = 2
    default = 0

class GestralBeachRewards(Choice):
    """
    Determines how to handle the Gestral beach minigame rewards: the three Beach Volley difficulties, the three
    Gestral Race medals, and finishing Climb Wall, Only Up and Wipeout (9 locations).
    Excluded: Locations won't be added to the pool.
    Filler: Locations will only contain filler items.
    Included: All locations are included.
    """
    display_name = "Gestral Beach Rewards"
    option_excluded = 0
    option_filler = 1
    option_included = 2
    default = 0

class ExcludeSuperbosses(Choice):
    """
    Determines how to handle Superbosses (the four in the Endless Tower).
    Excluded: Locations won't be added to the pool.
    Filler: Locations will only contain filler items.
    Included: All locations are included.
    """
    display_name = "Exclude Superbosses"
    option_excluded = 0
    option_filler = 1
    option_included = 2
    default = 0

class ShuffleLostGestrals(Toggle):
    """
    Shuffles the lost gestrals into the item pool.
    """
    display_name = "Shuffle Lost Gestrals"

class CosmeticShuffle(Toggle):
    """
    Shuffles the outfits and hairstyles of every party member into the item pool, in place of filler.
    The game no longer gives them on its own (chests, quests, customization merchants).
    This includes the default and story looks (Expedition outfits, white hair, Real Maelle...): your party still
    wears them when the story puts them on, but you can only pick them in the menu once you have found them.
    Deluxe Edition cosmetics are only shuffled with Deluxe Edition Cosmetics on; NPC looks are left alone.
    If there are more cosmetics than free filler slots, a random subset is shuffled and the rest are left vanilla.
    """
    display_name = "Cosmetic Shuffle"

class DeluxeEditionCosmetics(Toggle):
    """
    With Cosmetic Shuffle on, also shuffles the 24 Deluxe Edition outfits and hairstyles (Flowers, Flower Suit,
    Gommage, Clair and Obscur). Turn it on if you own the Deluxe Edition: if the game turns out not to have it,
    each of them is received as a Chroma Pack instead.
    """
    display_name = "Deluxe Edition Cosmetics"

class RandomizeStartingLooks(Toggle):
    """
    Each party member starts wearing a random outfit and hairstyle of their own (Deluxe Edition looks excluded).
    With Cosmetic Shuffle on, those starting pieces are given to you at the start instead of being in the pool.
    """
    display_name = "Randomize Starting Looks"

class AutoEquipCosmetics(Toggle):
    """
    Each outfit or hairstyle you receive is put on its character straight away (after the battle, if you are in one).
    You can still change looks at camp as usual.
    """
    display_name = "Auto-Equip Cosmetics"

class ShuffleEnemies(Choice):
    """
    Shuffles which enemies you meet in battle. Every enemy still appears somewhere, and stats follow the battle's level.
    Enemies walking around keep their looks: you see who you are up against once the battle starts.
    Battles keep their checks. Logic doesn't take this into account, so expect some very uneven fights.
    Tutorials, merchants, quest duels, Petanks and the bosses tied to their arena (Paintress, Curator, the Axons,
    Renoir, Simon, Osquio) stay in place. The Endless Tower is shuffled on its own.
    Off: Enemies are where they always are.
    Separate: Bosses and Alphas trade places with each other, and so do the other enemies.
    Full: Everything is shuffled together. The first Lancelier you meet could be a boss.
    """
    display_name = "Shuffle Enemies"
    option_off = 0
    option_separate = 1
    option_full = 2
    default = 0

class ShuffleMonocoFeet(Toggle):
    """
    Shuffles the 44 enemy feet that teach Monoco his skills into the item pool, in place of filler.
    Enemies no longer drop them: Monoco learns a skill when its foot is received.
    """
    display_name = "Shuffle Monoco's Feet"

class JournalLocations(Toggle):
    """
    Picking up each of the 49 Expedition Journals sends a check. You still keep the journal itself.
    The Fracture Survivor journal in Old Lumiere needs the Old Key, which is then a progression item.
    """
    display_name = "Journal Locations"

class ShuffleGradientAttacks(Toggle):
    """
    Shuffles the 15 gradient attacks (three each for Maelle, Lune, Sciel, Verso and Monoco) into the item pool,
    in place of filler. The story and relationship levels no longer grant them: an attack is available once
    its item is received.
    """
    display_name = "Shuffle Gradient Attacks"

class ShufflePainterSkills(Toggle):
    """
    Shuffles Maelle's painter skills (Phantom Strike, Burning Canvas and Stendhal) into the item pool as one
    item, and her Gustave's Memoire skill as another, in place of filler. The story no longer unlocks them:
    they can be learned once their item is received.
    """
    display_name = "Shuffle Painter Skills"

class ShuffleFreeAim(Toggle):
    """
    Shuffles the ability to shoot outside of battle into the pool.
    """
    display_name = "Shuffle Free Aim"
    default = 0

class AreaLogic(Choice):
    """
    Determines how many major area unlock items will be placed how early.
    Normal: Act 1 major areas won't be placed past Act 1; Forgotten Battlefield and Old Lumiere won't be placed behind
    Visages/Sirene; Visages and Sirene won't be placed behind The Monolith.
    Hard: Only half of the major areas will be placed in those segments.
    No Logic: Areas could be anywhere. You may need to grind world map enemies for a long time.
    """
    display_name = "Area logic"
    option_normal = 1
    option_hard = 2
    option_no_logic = 0
    default = 1

class ShuffleCharacters(Toggle):
    """Shuffles characters into the item pool."""
    display_name = "Shuffle characters"

class PartySizeLogic(DefaultOnToggle):
    """
    With Shuffle Characters on: logic wants 3 party members before the South Sea and 4 before the North Sea.
    Turn this off to drop that requirement, so characters can be found later in the run.
    Characters needed for a specific check (Lune for Sirene's Dress, Maelle for Alicia, Monoco for Golgra,
    the whole party for The Chosen Path) are still required.
    """
    display_name = "Party size logic"

class StartingCharacter(Choice):
    """Determines which character you start with. Does nothing if Shuffle Characters is set to false."""
    display_name = "Starting character"
    option_gustave = 0
    option_lune = 1
    option_maelle = 2
    option_sciel = 3
    option_monoco = 4
    option_verso = 5
    default = 0

class ProgressiveUpgradeCount(Range):
    """
    How many Progressive Weapon Upgrades and Progressive Pictos Upgrades are in the pool (this many of each).
    Every weapon you own is at level 1 + its share of the weapon upgrades received, up to the Max Equipment Level;
    pictos work the same with the pictos upgrades. Owned and future gear always follow the current level.
    Areas need enough of both upgrades to reach their level. Chroma Catalysts are removed entirely.
    The count is lowered to Max Equipment Level - 1 if it is higher, so every upgrade raises the level.
    """
    display_name = "Progressive Upgrade Count"
    range_start = 1
    range_end = 32
    default = 32

class MaxEquipLevel(Choice):
    """
    What level pictos and weapons reach once every Progressive Upgrade is received.
    Highest Included Location: The highest level equipment will match the gear you would normally get from the most
    difficult location included in the pool. With endgame locations excluded, this will be 15 with Paintress as your
    goal, 16 for Curator, 28 for Clea, or 33 for Simon or Painted Love.
    Custom: Set a specific level.
    """
    display_name = "Max Equipment Level"
    option_highest_included_location = 0
    option_custom = 1

class CustomMaxEquipLevel(Range):
    """
    What level pictos and weapons received through Archipelago will go up to if Max Equip Level is set to Custom.
    """
    display_name = "Custom Max Equipment Level"
    range_start = 1
    range_end = 33
    default = 33

class TrapChance(Range):
    """
    The chance for any filler item to be replaced with a trap. Trap Weights picks which trap.
    Feet Trap: plays the "My, what lovely feet" voice line and shows you some feet pics. Are you sure about this....?
    Gold Tax Trap: takes a share of your Chroma (see Gold Tax Percent).
    Exhaustion Trap: the party's AP drops to 0 in the next battle (or the current one).
    Ambush Trap: the party's HP is halved in the next battle (or the current one).
    """
    display_name = "Trap Chance"
    range_start = 0
    range_end = 100
    default = 0

class GoldTaxPercent(Range):
    """
    How much of your Chroma a Gold Tax Trap takes, in percent
    """
    display_name = "Gold Tax Percent"
    range_start = 5
    range_end = 50
    default = 20

class ChromaPackType(Choice):
    """
    Random fixed range: Choses ONE random number between range option. The Chroma pack will always be this value
    Random range: The client chose one random value between the range option. If you rerun the same seed, the client can give different value.
    """
    display_name = "Chroma pack type"
    option_random_fixed_range = 0
    option_random_range = 1

class MinChromaPack(Range):
    """
    How much the filler: "Chroma Pack" can give chroma at minimum. If you have Shopsanity, i suggest to have a high range of chroma pack.
    """
    display_name = "Min Chroma Pack"
    range_start = 0
    range_end = 100_000
    default = 20_000

class MaxChromaPack(Range):
    """
    How much the filler: "Chroma Pack" can give chroma at maximum. If you have Shopsanity, i suggest to have a high range of chroma pack.
    """
    display_name = "Max Chroma Pack"
    range_start = 0
    range_end = 100_000
    default = 60_000


#############################
########## SHOPS ############
#############################

class Shopsanity(Toggle):
    """
    Add shop items to location pool.
    """
    display_name = "Shop Sanity"
    default = 1

class LocationPerShop(Range):
    """
    How many locations are in each shop. Does nothing if Shopsanity is disabled.
    """
    display_name = "Location Per Shop"
    range_start = 0
    range_end = 8
    default = 4

class FightingMerchant(Toggle):
    """
    If enabled, fighting merchant gives a check. Otherwise it will unlock extra items in shop like in vanilla.
    Also, if enabled, you need to find your merchant unlock in the pool to unlock extra items in shop
    """
    display_name = "Fighting Merchant"
    default = 1

class ExtraLocationPerShop(Range):
    """
    How many locations are in each extra shop (when fighting/having the extra shop item).
    """
    display_name = "Extra Location Per Shop"
    range_start = 0
    range_end = 8
    default = 4

class RandomizeShopSizes(Toggle):
    """
    If enabled, each shop rolls its own number of locations. Location Per Shop and Extra Location Per Shop become
    the maximum, and Minimum Location Per Shop and Minimum Extra Location Per Shop the minimum.
    """
    display_name = "Randomize Shop Sizes"
    default = 0

class MinLocationPerShop(Range):
    """
    Fewest locations a shop can roll when Randomize Shop Sizes is enabled.
    If it's above Location Per Shop, every shop gets Location Per Shop.
    """
    display_name = "Minimum Location Per Shop"
    range_start = 0
    range_end = 8
    default = 1

class MinExtraLocationPerShop(Range):
    """
    Fewest extra locations a shop can roll when Randomize Shop Sizes is enabled.
    If it's above Extra Location Per Shop, every shop gets Extra Location Per Shop.
    """
    display_name = "Minimum Extra Location Per Shop"
    range_start = 0
    range_end = 8
    default = 1

class MinPriceShop(Range):
    """
    How much the price of location shop is at minimum
    """
    display_name = "Minimum Price Shop"
    range_start = 0
    range_end = 100_000
    default = 1_000

class MaxPriceShop(Range):
    """
    How much the price of location shop is at maximum. If it's below the minimum, the max price will be equals to the minimum price
    """
    display_name = "Maximum Price Shop"
    range_start = 0
    range_end = 100_000
    default = 10_000

class ShowShopItems(Toggle):
    """
    Show clearly what the item in shop location is (progressive, item for which player).
    Extra shop locations are hidden until your have the corresponding item to unlock them.
    """
    display_name = "Show Shop Items"
    default = 1

#############################
######### FILLERS ###########
#############################

class FillerWeights(OptionCounter):
    """
    How often each filler shows up when the pool needs to be filled
    A key you remove keeps its default and a key set to 0 never shows up at all (if you don't want Colour of lumina...)
    Allowed keys: Colour of Lumina, Chroma Pack
    """
    display_name = "Filler Weights"
    valid_keys = FILLER_ITEMS
    min = 0
    max = 100
    default = dict(DEFAULT_FILLER_WEIGHTS)

class TrapWeights(OptionCounter):
    """
    How often each trap shows up when a filler becomes a trap (see Trap Chance)
    A key you remove keeps its default and a key set to 0 never shows up at all
    Allowed keys: Feet Trap, Gold Tax Trap, Exhaustion Trap, Ambush Trap
    """
    display_name = "Trap Weights"
    valid_keys = TRAP_ITEMS
    min = 0
    max = 100
    default = dict(DEFAULT_TRAP_WEIGHTS)

class ConsumableRollType(Choice):
    """
    Random fixed range: one amount is rolled per consumable when the world is generated
    Random range: the client rolls inside the range every time you receive one
    """
    display_name = "Consumable Roll Type"
    option_random_fixed_range = 0
    option_random_range = 1
    default = 0

class ConsumableMin(OptionCounter):
    """
    How much each consumable gives at minimum, default its 5.
    Allowed keys: Colour of Lumina
    """
    display_name = "Minimum Consumable Amount"
    valid_keys = CONSUMABLE_ITEMS
    min = 1
    max = 999
    default = {name: DEFAULT_CONSUMABLE_AMOUNT for name in sorted(CONSUMABLE_ITEMS)}


class ConsumableMax(OptionCounter):
    """
    How much each consumable gives at maximum, default its also 5
    A value under its matching minimum is raised to it
    """
    display_name = "Maximum Consumable Amount"
    valid_keys = CONSUMABLE_ITEMS
    min = 1
    max = 999
    default = {name: DEFAULT_CONSUMABLE_AMOUNT for name in sorted(CONSUMABLE_ITEMS)}


class SharedLumina(Toggle):
    """
    A received Colour of Lumina raises the Lumina points of every character by its amount,
    instead of going to the inventory. Characters you haven't received yet get them too.
    """
    display_name = "Shared Colours of Lumina"
    default = 0


#############################
###### DEFAULT STUFF ########
#############################

class CreateHintAutomaticallyShop(Toggle):
    """
    Opening a merchant's shop hints every item it sells. His extra stock is hinted once it's unlocked
    (by beating him, or giving him the item he asks for) and you open the shop again.
    """
    display_name = "Create Hint Automatically"
    default = 1

class ClairObscurStartInventory(StartInventory):
    """
    Start with these items
    """

@dataclass
class ClairObscurOptions(PerGameCommonOptions):
    goal: Goal
    goal_requirement: GoalRequirement

    char_shuffle: ShuffleCharacters
    party_size_logic: PartySizeLogic
    shuffle_free_aim: ShuffleFreeAim
    exclude_endgame_locations: ExcludeEndgameLocations
    exclude_endless_tower: ExcludeEndlessTower
    gestral_beach_rewards: GestralBeachRewards
    exclude_superbosses: ExcludeSuperbosses
    gestral_shuffle: ShuffleLostGestrals
    shuffle_enemies: ShuffleEnemies
    shuffle_monoco_feet: ShuffleMonocoFeet
    shuffle_gradient_attacks: ShuffleGradientAttacks
    shuffle_painter_skills: ShufflePainterSkills
    journal_locations: JournalLocations
    cosmetic_shuffle: CosmeticShuffle
    deluxe_edition_cosmetics: DeluxeEditionCosmetics
    randomize_starting_looks: RandomizeStartingLooks
    auto_equip_cosmetics: AutoEquipCosmetics
    starting_char: StartingCharacter
    progressive_upgrade_count: ProgressiveUpgradeCount
    max_equip_level: MaxEquipLevel
    custom_max_equip_level: CustomMaxEquipLevel
    area_logic: AreaLogic
    trap_chance: TrapChance
    trap_weights: TrapWeights
    gold_tax_percent: GoldTaxPercent
    filler_weights: FillerWeights

    # Chroma pack
    chroma_pack_type: ChromaPackType
    min_chroma_pack: MinChromaPack
    max_chroma_pack: MaxChromaPack

    # Shops
    shopsanity: Shopsanity
    location_per_shop: LocationPerShop
    fighting_merchant: FightingMerchant
    extra_location_per_shop: ExtraLocationPerShop
    randomize_shop_sizes: RandomizeShopSizes
    min_location_per_shop: MinLocationPerShop
    min_extra_location_per_shop: MinExtraLocationPerShop
    min_price_shop: MinPriceShop
    max_price_shop: MaxPriceShop
    show_shop_items: ShowShopItems
    create_hint: CreateHintAutomaticallyShop

    # Consumables
    consumable_roll_type: ConsumableRollType
    consumable_min: ConsumableMin
    consumable_max: ConsumableMax
    shared_lumina: SharedLumina

    # AP base
    start_inventory: ClairObscurStartInventory

OPTIONS_GROUP = [
    OptionGroup(
        "Shop", [
            Shopsanity,
            LocationPerShop,
            FightingMerchant,
            ExtraLocationPerShop,
            RandomizeShopSizes,
            MinLocationPerShop,
            MinExtraLocationPerShop,
            MinPriceShop,
            MaxPriceShop,
            ShowShopItems,
            CreateHintAutomaticallyShop,
        ]),
    OptionGroup(
        "Fillers & Consumables", [
            FillerWeights,
            TrapChance,
            TrapWeights,
            GoldTaxPercent,
            ConsumableRollType,
            ConsumableMin,
            ConsumableMax,
            SharedLumina,
        ]),
    OptionGroup(
        "Item & Location Options", [
            ProgressiveUpgradeCount,
            CosmeticShuffle,
            DeluxeEditionCosmetics,
            RandomizeStartingLooks,
            AutoEquipCosmetics,
            ClairObscurStartInventory,
        ]),
]