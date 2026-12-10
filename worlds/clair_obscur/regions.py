from typing import TYPE_CHECKING

from BaseClasses import Region
from .const import TOWER_REGION
from .game_data import data
from ..generic.Rules import add_rule

if TYPE_CHECKING:
    from . import ClairObscurWorld


def create_regions(world: "ClairObscurWorld") -> dict[str, Region]:
    regions: dict[str, Region] = {}

    #Create menu region
    menu = Region("Menu", world.player, world.multiworld)
    world.multiworld.regions.append(menu)

    #Create regions and add to multiworld
    for region_name, region_data in data.regions.items():
        new_region = Region(region_name, world.player, world.multiworld)
        regions[region_name] = new_region
        world.multiworld.regions.append(new_region)

    return regions

def connect_regions(world: "ClairObscurWorld"):
    player = world.player

    for connection in data.connections:
        origin = world.multiworld.get_region(connection.origin_region, player)
        destination = world.multiworld.get_region(connection.destination_region, player)
        entrance = origin.connect(destination)

        #Connection condition: usually area item or rock count, but sometimes barrier breaker or painted power
        if connection.condition:
            for cond in connection.condition.keys():
                amount = connection.condition[cond]
                add_rule(entrance, lambda state, con = cond, pl = player, am=amount: state.has(con, pl, am))

        #Gear level condition: enough Progressive Weapon and Pictos Upgrades for the area level
        lvl = data.regions[destination.name].pictos_level
        if lvl > 1 and world.upgrades_needed(lvl) > 0:
            add_rule(entrance, world.has_gear_level(lvl))

    #Endless Tower warp: the pause menu button reaches the tower from anywhere, still gated by gear level
    if world.options.endless_tower_warp:
        menu = world.multiworld.get_region("Menu", player)
        tower = world.multiworld.get_region(TOWER_REGION, player)
        warp = menu.connect(tower, "Endless Tower Warp")
        lvl = data.regions[tower.name].pictos_level
        if lvl > 1 and world.upgrades_needed(lvl) > 0:
            add_rule(warp, world.has_gear_level(lvl))
