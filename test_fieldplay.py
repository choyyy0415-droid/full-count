import unittest
import math
from baseball import Game
from fieldplay import FieldPlay, INFIELDERS, OUTFIELDERS, DEFENDERS
from stadium import BASES
from stadium import fence_distance


class FieldPlayTest(unittest.TestCase):
    def test_defense_starts_before_a_runner_decides_and_input_does_not_restart_it(self):
        waiting=FieldPlay(Game(),'double',0,direction=1)
        running=FieldPlay(Game(),'double',0,direction=1)
        original=running.throw_legs()
        self.assertLess(original[0].release,running.SETTLE)
        self.assertGreater(original[-1].arrival,running.SETTLE)
        self.assertTrue(running.advance(3))
        self.assertEqual(original,running.throw_legs())
        for now in (2,2.9,3,3.5,4,5):
            self.assertEqual(waiting.ball_position(now),running.ball_position(now))
        self.assertEqual(waiting.throw_at,running.throw_at)

    def test_waiting_to_run_changes_the_result_against_the_same_relay(self):
        early=FieldPlay(Game(),'double',0,direction=1)
        late=FieldPlay(Game(),'double',0,direction=1)
        self.assertTrue(early.advance(early.SETTLE))
        self.assertTrue(late.advance(late.throw_at-.2))
        early.update(10);late.update(10)
        self.assertEqual(early.race,'safe')
        self.assertEqual(late.race,'out')
        self.assertEqual(early.throw_legs(),late.throw_legs())

    def test_runner_can_retreat_from_a_base_that_already_has_the_ball(self):
        f=FieldPlay(Game(),'double',0,direction=1)
        f.advance(f.throw_at-.2)
        f.update(f.throw_at+.1)
        self.assertEqual(f.race,'running')
        self.assertTrue(f.retreat(f.throw_at+.1))
        f.update(10)
        self.assertEqual(f.race,'returned')

    def test_deep_hits_keep_infielders_near_the_diamond(self):
        for direction in (-1,-.5,0,.5,1):
            f=FieldPlay(Game(),'double',0,direction)
            self.assertIn(f.fielder_index,OUTFIELDERS)
            f.advance(3)
            for now in (.5,1.5,3,3.5,5,7):
                for view in f.defenders(now):
                    if view.index in INFIELDERS:
                        self.assertNotIn(view.role,('백업','타구 추적','포구','송구'))
                        self.assertLessEqual(view.position[1],BASES[2][1]+35)
                        self.assertLessEqual(math.dist(DEFENDERS[view.index],view.position),110)
                    if view.role=='백업':self.assertIn(view.index,OUTFIELDERS)

    def test_ball_does_not_jump_when_the_throw_leaves_the_hand(self):
        for direction in (-1,0,1):
            f=FieldPlay(Game(),'double',0,direction)
            f.advance(3)
            release=f.throw_window()[0]
            self.assertLess(math.dist(f.ball_position(release-.00001),
                                      f.ball_position(release+.00001)),3)

    def test_ball_arrives_at_the_receiving_glove(self):
        for direction in (-1,0,1):
            f=FieldPlay(Game(),'double',0,direction)
            f.advance(3)
            arrival=f.throw_window()[1]
            self.assertLess(math.dist(f.ball_position(arrival-.00001),
                                      f.ball_position(arrival+.00001)),1)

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

    def test_no_retreat_after_runner_arrives_at_a_guarded_base(self):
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
        legs=f.throw_legs()
        self.assertEqual(len(legs),2)
        self.assertIn(legs[0].receiver,(5,6))
        self.assertEqual(legs[0].receiver,legs[1].thrower)
        self.assertNotIn(legs[1].receiver,OUTFIELDERS)
        self.assertEqual(legs[-1].arrival,arrival)
        for leg in legs:
            x,y,height=f.ball_position((leg.release+leg.arrival)/2)
            self.assertAlmostEqual(x,(leg.origin[0]+leg.target[0])/2)
            self.assertAlmostEqual(y,(leg.origin[1]+leg.target[1])/2)
            self.assertGreater(height,20)
        self.assertEqual(len(f.defenders(1)),9)

    def test_outfield_throws_pass_through_an_infielder_and_not_an_outfielder(self):
        for direction in (-1,-.5,0,.5,1):
            for base_state in ([False]*3,[True,False,False],[False,True,False]):
                f=FieldPlay(Game(bases=base_state),'double',0,direction)
                f.advance(3)
                first,second=f.throw_legs()
                self.assertIn(first.thrower,OUTFIELDERS)
                self.assertIn(first.receiver,(5,6))
                self.assertEqual(first.receiver,second.thrower)
                self.assertNotIn(second.receiver,OUTFIELDERS)
                self.assertGreater(second.release,first.arrival)
                caught=f.defenders(first.arrival)[first.receiver]
                thrown=f.defenders(second.release)[second.thrower]
                self.assertEqual(caught.role,'중계 포구')
                self.assertEqual(thrown.role,'중계 송구')
                for moment in (first.arrival,second.release,second.arrival):
                    self.assertLess(math.dist(f.ball_position(moment-.00001),
                                              f.ball_position(moment+.00001)),3)

    def test_retreat_waits_for_the_relay_to_finish(self):
        f=FieldPlay(Game(),'double',0,direction=1)
        f.advance(3);f.retreat(3.1)
        arrival=f.throw_legs()[-1].arrival
        self.assertFalse(f.done(arrival-.001))
        self.assertTrue(f.done(arrival+.2))

    def test_close_infield_hit_throws_directly_to_a_base(self):
        f=FieldPlay(Game(),'out',0)
        legs=f.throw_legs()
        self.assertEqual(len(legs),1)
        self.assertNotIn(legs[0].receiver,OUTFIELDERS)

    def test_home_run_is_not_fielded_after_it_leaves_the_park(self):
        f=FieldPlay(Game(),'homer',0)
        self.assertIsNone(f.throw_window())
        self.assertIsNotNone(f.ball_position(2))
        self.assertTrue(all(v.role=='' for v in f.defenders(2)))

    def test_homer_crosses_the_actual_wall_and_lands_in_the_stands(self):
        for direction in (-1,-.5,0,.5,1):
            f=FieldPlay(Game(),'homer',10,direction=direction)
            self.assertFalse(f.over_fence(11))
            self.assertTrue(f.over_fence(12.32))
            x,y,z=f.ball_position(12.4)
            self.assertAlmostEqual(fence_distance((x,y)),1.04)
            self.assertAlmostEqual(z,0)
            self.assertLess(y+z+6,650)
            self.assertIsNone(f.catch_at)
            self.assertTrue(f.done(13.4))

    def test_hits_and_backup_fielders_stay_inside_the_new_fence(self):
        for result in ('single','double'):
            for direction in (-1,0,1):
                f=FieldPlay(Game(),result,0,direction=direction)
                self.assertLess(fence_distance(f.landing),1)
                for now in (.5,1.5,3,5):
                    for view in f.defenders(now):
                        if view.role:
                            self.assertLess(fence_distance(view.position),1)

    def test_airborne_catch_turns_apparent_hit_into_one_out(self):
        g=Game(bases=[True,True,True],strikes=2)
        f=FieldPlay(g,'double',10,trajectory='fly')
        self.assertIsNotNone(f.catch_at)
        f.update(f.catch_at-.001)
        self.assertFalse(f.caught)
        self.assertEqual(g.outs,0)
        with self.assertRaises(RuntimeError):f.commit(g)
        f.update(f.catch_at+.001)
        self.assertTrue(f.caught)
        self.assertEqual(f.result,'out')
        self.assertIsNone(f.throw_window())
        self.assertFalse(f.advance(f.started+3))
        self.assertEqual(len(f.runners(f.catch_at+.1)),3)
        self.assertEqual(f.commit(g),'뜬공 아웃!')
        self.assertEqual((g.outs,g.strikes),(1,0))
        self.assertEqual(g.bases,[True,True,True])
        self.assertEqual(g.scores,[0,0])
        self.assertEqual(g.hits,[0,0])
        with self.assertRaises(RuntimeError):f.commit(g)

    def test_ground_pickup_is_not_an_air_out(self):
        g=Game()
        f=FieldPlay(g,'single',0,trajectory='ground')
        f.update(3)
        self.assertIsNone(f.catch_at)
        self.assertFalse(f.caught)
        self.assertTrue(f.can_advance(3))
        f.commit(g)
        self.assertEqual(g.bases,[True,False,False])
        self.assertEqual((g.outs,g.hits),(0,[1,0]))

    def test_liner_must_be_reachable_before_the_first_bounce(self):
        caught=FieldPlay(Game(),'double',0,direction=0,trajectory='line')
        escaped=FieldPlay(Game(),'double',0,direction=1,trajectory='line')
        self.assertIsNotNone(caught.catch_at)
        self.assertLess(caught.catch_at,caught.LINE_AIR_TIME)
        caught.update(2)
        self.assertTrue(caught.caught)
        self.assertIsNone(escaped.catch_at)
        escaped.update(3)
        self.assertFalse(escaped.caught)
        self.assertTrue(escaped.can_advance(3))

    def test_caught_fly_can_end_the_game_without_runs_or_a_hit(self):
        for dt in (.016,.3,3):
            g=Game(half=1,outs=2,bases=[True]*3)
            f=FieldPlay(g,'double',0,direction=1,trajectory='fly')
            now=0
            while not f.done(now):now+=dt
            f.commit(g)
            self.assertTrue(g.over)
            self.assertEqual(g.scores,[0,0])
            self.assertEqual(g.hits,[0,0])
            self.assertEqual(g.bases,[False]*3)


if __name__=='__main__':unittest.main()
