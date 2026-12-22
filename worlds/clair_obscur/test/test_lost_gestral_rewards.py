from . import ClairObscurTestBase


class TestLostGestralRewardsShuffled(ClairObscurTestBase):
    """Lost Gestrals are handed in at camp, which opens on leaving Spring Meadows: no area ticket is needed."""
    options = {"gestral_shuffle": True}

    def test_rewards_only_need_their_gestrals(self):
        for count in (1, 9):
            reward = f"Lost Gestral reward {count}"
            state = self.multiworld.state.copy()
            gestrals = self.get_items_by_name("Lost Gestral")
            for item in gestrals[:count - 1]:
                state.collect(item, True)
            self.assertFalse(state.can_reach_location(reward, self.player))
            state.collect(gestrals[count - 1], True)
            self.assertTrue(state.can_reach_location(reward, self.player))
