from typing import TYPE_CHECKING

from .const import GOAL_REGIONS, GOAL_LEVELS
from .options import GoalRequirement
from .tracker import SEQUENCE_BREAK
from ..generic.Rules import add_rule

if TYPE_CHECKING:
    from . import ClairObscurWorld

def set_rules(world: "ClairObscurWorld") -> None:
    player = world.player
    mw = world.multiworld

    goals = sorted(world.options.goal.value)
    # Reaching the goal's region, and its gear level when the goal is deeper in
    reached = {name: (lambda state, region=GOAL_REGIONS[name], level=GOAL_LEVELS.get(name),
                      gear=world.has_gear_level(GOAL_LEVELS.get(name, 1)):
                      state.can_reach_region(region, player) and (level is None or gear(state)))
               for name in goals}

    if world.options.goal_requirement == GoalRequirement.option_all:
        mw.completion_condition[player] = lambda state: all(reached[name](state) for name in goals)
    else:
        mw.completion_condition[player] = lambda state: any(reached[name](state) for name in goals)

    #Major map connections- the playthrough will always go through these.
    major_connection_1 = mw.get_entrance("WM: First Continent South -> WM: South Sea", player)
    major_connection_2 = mw.get_entrance("WM: South Sea -> WM: North Sea", player)
    major_connections_3 = [mw.get_entrance("WM: North Sea -> The Monolith", player),
                           mw.get_entrance("WM: North Sea -> WM: Sky", player)]

    #broad transition reqs: FCS -> SS, SS -> NS
    #   % of area tickets based on settings, character reqs
    #   area tickets need to be in distinct groups for major areas in each section of the game; giving the player
    #   Flying Manor won't ensure they have the level range to do Visages for instance
    #   These pace the fill rather than block the game: the crossings can be made without them, so in
    #   Universal Tracker the Sequence Break item stands in for them (routes past them show as sequence breaks)
    def pacing_rule(entrance, rule):
        add_rule(entrance, lambda state: rule(state) or state.has(SEQUENCE_BREAK, player))

    if world.options.area_logic > 0:
        pacing_rule(major_connection_1, lambda state: state.has_from_list([
            "Area - Flying Waters",
            "Area - Ancient Sanctuary",
            "Area - Yellow Harvest",
            "Area - Stone Wave Cliffs"
        ], player, 4 // world.options.area_logic))
        pacing_rule(major_connection_2, lambda state: state.has_from_list([
            "Area - Forgotten Battlefield",
            "Area - Old Lumiere"
        ], player, 2 // world.options.area_logic))
        for conn in major_connections_3:
            pacing_rule(conn, lambda state: state.has_from_list([
                "Area - Visages",
                "Area - Sirene"
            ], player, 2 // world.options.area_logic))

    if world.options.char_shuffle and world.options.party_size_logic:
        pacing_rule(major_connection_1, lambda state: state.has_group("Character", player, 3))
        pacing_rule(major_connection_2, lambda state: state.has_group("Character", player, 4))

    if not world.options.gestral_shuffle:
        # Reward N needs N lost gestrals found: count them by the world map areas you can reach
        # (gear levels included, so an under-levelled route makes the reward a sequence break)
        gestral_areas = [
            ("WM: First Continent North", None, 1),
            ("WM: First Continent North", ("Progressive Rock", 1), 1),  # outside Stone Wave Cliffs, with Esquie
            ("WM: South Sea", None, 1),
            ("WM: Second Continent South", None, 1),
            ("WM: North Sea", None, 2),
            ("WM: Sky", None, 3),
        ]

        def gestrals_found(state) -> int:
            return sum(count for region, item, count in gestral_areas
                       if state.can_reach_region(region, player) and (item is None or state.has(item[0], player, item[1])))

        for reward in range(1, 10):
            add_rule(mw.get_location(f"Lost Gestral reward {reward}", player),
                     lambda state, n=reward: gestrals_found(state) >= n)

    #Character specific access rules- can't be added to conditions due to shuffle char option
    if world.options.char_shuffle:
        add_rule(mw.get_location("Sacred River: Golgra", player),
                 lambda state: state.has("Monoco", player))
        # Only the fight with Alicia at the end of The Reacher needs Maelle (not there when endgame checks are left out)
        if "The Reacher: Alicia" in mw.regions.location_cache[player]:
            add_rule(mw.get_location("The Reacher: Alicia", player),
                     lambda state: state.has("Maelle", player))
        # Karatom's Ultimate Sakapatate is fought by Gustave alone
        add_rule(mw.get_location("Gestral Village: Karatom - Defeat the Ultimate Sakapatate", player),
                 lambda state: state.has("Gustave", player))
        add_rule(mw.get_entrance("WM: Sky -> Sirene's Dress", player),
                 lambda state: state.has("Lune", player))
        add_rule(mw.get_entrance("WM: Sky -> The Chosen Path", player),
                 lambda state: state.has_all(["Lune", "Sciel", "Monoco", "Maelle", "Verso"], player))
    else:
        add_rule(mw.get_entrance("WM: Sky -> The Chosen Path", player),
                 lambda state: state.has_all(["Area - Flying Waters", "Area - Gestral Village",
                                             "Area - Stone Wave Cliffs", "Area - Monoco's Station"], player))
