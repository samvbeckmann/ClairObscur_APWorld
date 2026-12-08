"""
Progressive Weapon/Pictos Upgrades: how many of each give which gear level.

The client gets the curve in slot data (`upgrade_levels`) and sets every owned weapon (or picto) to
upgrade_levels[upgrades received]. Logic uses the same curve to know how many upgrades an area needs.
"""
from math import ceil

WEAPON_UPGRADE = "Progressive Weapon Upgrade"
PICTOS_UPGRADE = "Progressive Pictos Upgrade"
UPGRADE_ITEMS = (WEAPON_UPGRADE, PICTOS_UPGRADE)


def effective_upgrade_count(requested: int, max_level: int) -> int:
    """
    The option is capped so every upgrade raises the level (32 upgrades can't all matter with a max level of 12)
    """
    return max(1, min(requested, max_level - 1))


def upgrade_levels(count: int, max_level: int) -> list[int]:
    """
    Gear level after receiving 0..count upgrades: starts at 1, ends at max_level, never goes down
    """
    if max_level <= 1:
        return [1] * (count + 1)
    return [1 + ceil(received * (max_level - 1) / count) for received in range(count + 1)]


def upgrades_needed(levels: list[int], level: int) -> int:
    """
    How many upgrades of each kind are needed to reach `level`. Past the curve, all of them
    """
    for received, reached in enumerate(levels):
        if reached >= level:
            return received
    return len(levels) - 1
