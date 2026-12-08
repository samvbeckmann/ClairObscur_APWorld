from BaseClasses import CollectionState
from test.bases import WorldTestBase
from typing import TYPE_CHECKING

from ..upgrades import UPGRADE_ITEMS, WEAPON_UPGRADE, PICTOS_UPGRADE

class ClairObscurTestBase(WorldTestBase):
    """
    Shared base for every preset test
    """

    game = "Clair Obscur Expedition 33"
    player = 1

    def empty_state(self) -> CollectionState:
        return CollectionState(self.multiworld)

    def state_without(self, item_name: str) -> CollectionState:
        state = self.empty_state()
        self.collect_all_but(item_name, state)
        return state

    def collect_all_but_upgrades(self, state: CollectionState) -> None:
        for item in self.multiworld.get_items():
            if item.name not in UPGRADE_ITEMS:
                state.collect(item)

    def collect_upgrades(self, weapon: int, pictos: int, state: CollectionState) -> None:
        wanted = {WEAPON_UPGRADE: weapon, PICTOS_UPGRADE: pictos}
        for item in self.multiworld.itempool:
            if wanted.get(item.name, 0) > 0:
                state.collect(item)
                wanted[item.name] -= 1
        self.assertEqual({WEAPON_UPGRADE: 0, PICTOS_UPGRADE: 0}, wanted, "not enough upgrades in the pool")

if TYPE_CHECKING:
    MixinBase = ClairObscurTestBase
else:
    MixinBase = object