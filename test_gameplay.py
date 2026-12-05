"""Regression checks for the final playable flow, not just individual frames."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import pico2d as p
from baseball import Game
from fieldplay import FieldPlay, BASES
from gameplay import DIFFICULTIES, swing_quality
from main import App, W, H


class FinalFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):p.open_canvas(W,H)

    @classmethod
    def tearDownClass(cls):p.close_canvas()

    def test_rookie_can_hit_a_swing_that_normal_punishes(self):
        self.assertIn(swing_quality(.16,25,1,DIFFICULTIES[0]),('single','double'))
        self.assertEqual(swing_quality(.16,25,1,DIFFICULTIES[1]),'foul')
        self.assertEqual(swing_quality(.5,0,1,DIFFICULTIES[0]),'strike')

    def test_pause_does_not_consume_pending_contact(self):
        a=App(muted=True);a.start('batter');a.game.half=1
        a.action(10);a.mouse=a.pitch['target']
        arrival=a.pitch['start']+a.pitch['duration']
        a.action(arrival-.1)
        a.open_overlay('pause',arrival-.08)
        a.update(arrival+19)
        self.assertIsNotNone(a.pending_swing)
        a.close_overlay(arrival+20)
        a.update(arrival+20.079)
        self.assertIsNotNone(a.pending_swing)
        a.update(arrival+20.081)
        self.assertIsNone(a.pending_swing)
        self.assertEqual(a.field.result,'homer')

    def test_early_whiff_keeps_ball_in_flight_until_catcher_arrival(self):
        a=App(muted=True);a.start('batter');a.game.half=1
        a.action(10);arrival=10+a.pitch['duration']
        a.action(arrival-.8);a.update(arrival-.5)
        self.assertIsNotNone(a.pitch)
        self.assertEqual(a.game.strikes,0)
        self.assertEqual(a.contact_result,'strike')
        a.update(arrival+.11)
        self.assertIsNone(a.pitch)
        self.assertEqual(a.game.strikes,1)

    def test_runner_and_throw_both_freeze_during_pause(self):
        a=App(muted=True);a.start('batter');a.game.half=1;a.hit_direction=1
        a.finish('double',10);self.assertTrue(a.field.advance(13.6))
        progress=a.field.progress(14.1)
        a.open_overlay('pause',14.1);a.update(40);a.close_overlay(44.1)
        self.assertAlmostEqual(a.field.progress(44.1),progress)
        a.update(45.61)
        self.assertEqual(a.field.race,'safe')
        a.update(46.7)
        self.assertEqual(a.game.bases,[False,False,True])

    def test_air_catch_clock_also_freezes_during_pause(self):
        a=App(muted=True);a.start('batter');a.game.half=1
        a.hit_trajectory='fly';a.finish('double',10)
        catch=a.field.catch_at
        self.assertIsNotNone(catch)
        a.open_overlay('pause',catch-.05);a.update(catch+9)
        self.assertFalse(a.field.caught)
        a.close_overlay(catch+10)
        self.assertAlmostEqual(a.field.catch_at,catch+10.05)
        a.update(catch+10.06)
        self.assertTrue(a.field.caught)
        a.update(catch+11)
        self.assertIsNone(a.field)
        self.assertEqual(a.game.outs,1)
        self.assertEqual(a.game.hits,[0,0])

    def test_intro_and_help_keep_the_game_from_starting_behind_overlay(self):
        a=App(muted=True);a.begin('pitcher',10)
        a.open_overlay('help',11);a.update(50);a.close_overlay(51)
        a.update(51.1);self.assertEqual(a.screen,'intro')
        a.update(52.3);self.assertEqual(a.screen,'game')
        self.assertEqual(a.game.half,0)

    def test_escape_pauses_and_mouse_click_cannot_swing_behind_pause(self):
        a=App(muted=True);a.start('batter');a.game.half=1;a.action(10)
        escape=SimpleNamespace(type=p.SDL_KEYDOWN,key=p.SDLK_ESCAPE)
        with patch.object(p,'get_events',return_value=[escape]):a.events(10.2)
        self.assertEqual(a.screen,'pause')
        click=SimpleNamespace(type=p.SDL_MOUSEBUTTONDOWN,button=p.SDL_BUTTON_LEFT)
        with patch.object(p,'get_events',return_value=[click]):a.events(11)
        self.assertFalse(a.pitch['swing'])
        with patch.object(p,'get_events',return_value=[escape]):a.events(12.2)
        self.assertEqual(a.screen,'game')
        self.assertAlmostEqual(a.pitch['start'],12)

    def test_field_has_one_ball_and_real_cover_movement(self):
        f=FieldPlay(Game(),'double',0,direction=1)
        initial=f.defenders(0)
        self.assertEqual(len(initial),9)
        cover0=next(v for v in f.defenders(0) if v.role=='베이스 커버')
        cover1=next(v for v in f.defenders(.5) if v.role=='베이스 커버')
        self.assertNotEqual(cover0.position,cover1.position)
        self.assertTrue(f.advance(3))
        release,arrival,origin,target=f.throw_window()
        for leg in f.throw_legs():
            x,y,height=f.ball_position((leg.release+leg.arrival)/2)
            self.assertAlmostEqual(x,(leg.origin[0]+leg.target[0])/2)
            self.assertAlmostEqual(y,(leg.origin[1]+leg.target[1])/2)
            self.assertGreater(height,20)
        f.update(3+f.run_duration+.001)
        self.assertEqual(f.race,'safe')

    def test_home_run_ball_never_returns_to_a_fielders_glove(self):
        f=FieldPlay(Game(),'homer',0)
        self.assertIsNotNone(f.ball_position(2))
        self.assertTrue(f.over_fence(2.4))
        self.assertTrue(all(v.role=='' for v in f.defenders(2)))

    def test_line_score_includes_walks_homers_and_extra_base_runs(self):
        g=Game(innings=3,bases=[True]*3,balls=3)
        g.apply('ball');g.apply('homer')
        self.assertEqual(g.scores,[5,0])
        self.assertEqual(g.hits,[1,0])
        self.assertEqual(g.home_runs,[1,0])
        for _ in range(3):g.apply('out')
        g.bases=[False,True,False]
        f=FieldPlay(g,'single',0,direction=1);f.run_duration=.5
        f.advance(3);f.update(10);f.commit(g)
        self.assertEqual(g.inning_scores,[[5,0,0],[1,0,0]])
        self.assertEqual([sum(row) for row in g.inning_scores],g.scores)


if __name__=='__main__':unittest.main()
