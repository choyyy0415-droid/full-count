import unittest
from baseball import Game
from fieldplay import FieldPlay


class FieldPlayTest(unittest.TestCase):
    def test_animation_keeps_game_unchanged_until_commit(self):
        g=Game(bases=[True,False,False],strikes=2)
        f=FieldPlay(g,'double',10)
        f.update(11)
        self.assertEqual(g.bases,[True,False,False])
        self.assertEqual(g.strikes,2)
        f.commit(g)
        self.assertEqual(g.bases,[False,True,True])
        self.assertEqual(g.strikes,0)
        with self.assertRaises(RuntimeError):f.commit(g)

    def test_early_and_late_advance_are_rejected(self):
        f=FieldPlay(Game(),'single',0)
        self.assertFalse(f.advance(1))
        self.assertFalse(f.advance(6))

    def test_deep_opposite_field_extra_base_is_safe(self):
        g=Game()
        f=FieldPlay(g,'double',0,direction=1)
        self.assertTrue(f.advance(3))
        self.assertFalse(f.advance(3.1))
        self.assertTrue(f.done(10))
        self.assertEqual(f.race,'safe')
        f.commit(g)
        self.assertEqual(g.bases,[False,False,True])
        self.assertEqual(g.outs,0)

    def test_shallow_extra_base_out_and_third_out_transition(self):
        g=Game(outs=2)
        f=FieldPlay(g,'single',0)
        f.advance(3)
        f.update(10)
        self.assertEqual(f.race,'out')
        f.commit(g)
        self.assertEqual((g.half,g.outs),(1,0))
        self.assertEqual(g.bases,[False]*3)

    def test_retreat_preserves_awarded_base(self):
        g=Game()
        f=FieldPlay(g,'double',0,direction=1)
        f.advance(3)
        self.assertTrue(f.retreat(3.5))
        self.assertTrue(f.done(6))
        self.assertEqual(f.race,'returned')
        f.commit(g)
        self.assertEqual(g.bases,[False,True,False])

    def test_no_retreat_after_throw_already_arrived(self):
        f=FieldPlay(Game(),'single',0)
        f.advance(3)
        self.assertFalse(f.retreat(5))
        self.assertEqual(f.race,'out')

    def test_leading_runner_only_and_score_extra_base(self):
        g=Game(bases=[True,True,False])
        f=FieldPlay(g,'single',0)
        self.assertEqual(f.lead,3)
        f.commit(g)
        self.assertEqual(g.bases,[True,True,True])
        g=Game(bases=[False,True,False])
        f=FieldPlay(g,'single',0,direction=1)
        f.run_duration=.5
        f.advance(3)
        f.update(10)
        f.commit(g)
        self.assertEqual(g.scores,[1,0])
        self.assertEqual(g.bases,[True,False,False])

    def test_homer_scores_every_runner_without_manual_race(self):
        g=Game(bases=[True]*3)
        f=FieldPlay(g,'homer',0)
        self.assertFalse(f.advance(3))
        self.assertTrue(f.done(4))
        f.commit(g)
        self.assertEqual(g.scores,[4,0])
        self.assertEqual(g.bases,[False]*3)

    def test_ai_batting_does_not_wait_for_manual_input(self):
        f=FieldPlay(Game(),'single',0,manual=False)
        self.assertTrue(f.done(3.5))
        self.assertFalse(f.advance(3))

    def test_race_results_independent_of_frame_rate(self):
        for direction in (-1,0,1):
            outcomes=[]
            for dt in (.016, .3, 3):
                f=FieldPlay(Game(),'double',0,direction)
                f.advance(3)
                for i in range(1,501):
                    f.update(3+i*dt)
                    if f.race in ('safe','out'):break
                outcomes.append(f.race)
            self.assertEqual(len(set(outcomes)),1)

    def test_throw_release_and_arrival_match_the_ball_path(self):
        f=FieldPlay(Game(),'double',0,direction=1)
        self.assertTrue(f.advance(3))
        release,arrival,origin,target=f.throw_window()
        self.assertEqual(arrival,f.throw_at)
        x,y,height=f.ball_position((release+arrival)/2)
        self.assertAlmostEqual(x,(origin[0]+target[0])/2)
        self.assertAlmostEqual(y,(origin[1]+target[1])/2)
        self.assertGreater(height,20)
        self.assertEqual(len(f.defenders(1)),9)

    def test_home_run_is_not_fielded_after_it_leaves_the_park(self):
        f=FieldPlay(Game(),'homer',0)
        self.assertIsNone(f.throw_window())
        self.assertIsNone(f.ball_position(2))
        self.assertTrue(all(v.role=='' for v in f.defenders(2)))


if __name__=='__main__':unittest.main()
