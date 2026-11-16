import unittest
from player_sprites import frame_at, BATTER_TIMES, PITCHER_TIMES, WINDUP, SWING_CONTACT


class AnimationTest(unittest.TestCase):
    def test_contact_and_release_match_animation_boundaries(self):
        self.assertEqual(frame_at(SWING_CONTACT,BATTER_TIMES),4)
        self.assertEqual(frame_at(WINDUP,PITCHER_TIMES),4)

    def test_one_shot_ends_without_looping(self):
        for durations in (BATTER_TIMES,PITCHER_TIMES):
            self.assertEqual(frame_at(-1,durations),0)
            self.assertEqual(frame_at(999,durations),7)


if __name__=='__main__':unittest.main()
