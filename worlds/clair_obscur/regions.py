from typing import TYPE_CHECKING

from BaseClasses import Region
from .const import TOWER_REGION, TOWER_CLIFF_LOCATION, TOWER_CLIFF_REGION
from .game_data import data
from .tracker import item_rule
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
            for cond, amount in connection.condition.items():
                add_rule(entrance, item_rule(cond, amount, player))

        #Gear level condition: enough Progressive Weapon and Pictos Upgrades for the area level
        lvl = data.regions[destination.name].pictos_level
        if lvl > 1 and not data.regions[destination.name].gear_per_check and world.upgrades_needed(lvl) > 0:
            add_rule(entrance, world.has_gear_level(lvl))

    #Endless Tower warp: the pause menu button reaches the tower from anywhere. Its checks keep their gear levels
    if world.options.endless_tower_warp:
        menu = world.multiworld.get_region("Menu", player)
        tower = world.multiworld.get_region(TOWER_REGION, player)
        menu.connect(tower, "Endless Tower Warp")


def add_tower_cliff(world: "ClairObscurWorld"):
    """With the Endless Tower warp, the cliff chest beside the tower is a walk from where the warp lands, so it is
    reachable from the start. Without it, the chest stays in the sky and needs flight as usual."""
    if not world.options.endless_tower_warp:
        return
    player = world.player
    if TOWER_CLIFF_LOCATION not in world.multiworld.regions.location_cache[player]:
        return
    location = world.multiworld.get_location(TOWER_CLIFF_LOCATION, player)
    sky = location.parent_region
    cliff = Region(TOWER_CLIFF_REGION, player, world.multiworld)
    world.multiworld.regions.append(cliff)
    sky.locations.remove(location)
    cliff.locations.append(location)
    location.parent_region = cliff
    sky.connect(cliff)
    world.multiworld.get_region(TOWER_REGION, player).connect(cliff, "Endless Tower -> Cliff")
