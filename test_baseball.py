import random
import unittest
from baseball import Game, contact, simulate_half


class RulesTest(unittest.TestCase):
    def test_loaded_walk_only_forces_runners(self):
        g=Game(bases=[True,True,True],balls=3)
        self.assertEqual(g.apply('ball'),'볼넷')
        self.assertEqual(g.scores,[1,0])
        self.assertEqual(g.bases,[True,True,True])
        g=Game(bases=[False,False,True],balls=3)
        g.apply('ball')
        self.assertEqual(g.bases,[True,False,True])

    def test_two_strike_fouls_and_strikeout(self):
        g=Game(strikes=2)
        for _ in range(10):g.apply('foul')
        self.assertEqual(g.strikes,2)
        g.apply('strike')
        self.assertEqual((g.strikes,g.outs),(0,1))

    def test_grand_slam_and_double(self):
        g=Game(bases=[True]*3)
        g.apply('homer')
        self.assertEqual(g.scores,[4,0])
        self.assertEqual(g.bases,[False]*3)
        g.bases=[True,True,False]
        g.apply('double')
        self.assertEqual(g.scores,[5,0])
        self.assertEqual(g.bases,[False,True,True])

    def test_innings_end_and_frozen_result(self):
        g=Game(innings=3)
        for i in range(18):g.apply('out')
        self.assertTrue(g.over)
        self.assertEqual((g.inning,g.half),(3,1))
        g.apply('homer')
        self.assertEqual(g.scores,[0,0])

    def test_automatic_half_stops_on_transition(self):
        g=Game(innings=9)
        simulate_half(g,random.Random(12))
        self.assertEqual((g.inning,g.half,g.outs),(1,1,0))
        self.assertEqual(g.bases,[False]*3)

    def test_contact_rewards_aim_and_timing(self):
        self.assertEqual(contact(0,0),'homer')
        self.assertEqual(contact(.3,0),'strike')
        self.assertEqual(contact(0,120),'strike')
        self.assertEqual(contact(.14,0),'foul')

    def test_inning_scores_and_hits_survive_side_changes(self):
        g=Game(innings=3,bases=[True]*3,balls=3)
        g.apply('ball');g.apply('homer')
        for _ in range(3):g.apply('out')
        g.apply('double');g.apply('double')
        self.assertEqual(g.inning_scores,[[5,0,0],[1,0,0]])
        self.assertEqual(g.hits,[1,2])
        self.assertEqual(g.home_runs,[1,0])
        self.assertEqual([sum(row) for row in g.inning_scores],g.scores)


if __name__=='__main__':unittest.main()
