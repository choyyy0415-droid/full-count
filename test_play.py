"""Exercise the real input/update flow without waiting for a human."""
import random
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import pico2d as p
from main import App, W, H


class PlayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p.open_canvas(W,H)

    @classmethod
    def tearDownClass(cls):
        p.close_canvas()

    def test_batter_perfect_contact(self):
        app=App(muted=True)
        app.start('batter')
        app.game.half=1
        app.action(10)
        app.mouse=app.pitch['target']
        arrival=10+app.pitch['duration']
        app.action(arrival-.10)
        self.assertEqual(app.game.scores,[0,0])
        self.assertIsNotNone(app.pending_swing)
        app.update(arrival+.001)
        self.assertIsNotNone(app.field)
        app.update(app.field.started+4)
        self.assertEqual(app.game.scores,[0,1])
        self.assertEqual(app.message,'홈런!')

    def test_pitch_target_locks_during_gauge(self):
        app=App(muted=True)
        app.start('pitcher')
        app.mouse=(550,330)
        app.action(10)
        self.assertEqual(app.stage,'gauge')
        app.action(10)
        self.assertLess(abs(app.pitch['target'][0]-550),9)
        self.assertEqual(app.stage,'flight')

    def test_both_roles_can_finish_three_innings(self):
        random.seed(42)
        for role in ('batter','pitcher'):
            app=App(muted=True)
            app.innings=3
            app.start(role)
            now=10
            for _ in range(600):
                now+=3
                app.update(now)
                if app.screen=='result':break
                if app.game.half!=app.player_half() or now<app.wait_until:continue
                if app.stage=='ready':
                    app.mouse=(550,330)
                    app.action(now)
                    if role=='pitcher':app.action(now+.4)
            self.assertEqual(app.screen,'result',role)
            self.assertTrue(app.game.over)
            self.assertEqual(app.game.inning,3)

    def test_field_inputs_and_retreat_return_to_next_at_bat(self):
        app=App(muted=True)
        app.start('batter')
        app.game.half=1
        app.hit_direction=1
        app.finish('double',10)
        app.action(13.5)
        self.assertIsNone(app.pitch)
        for key,when in [(p.SDLK_r,13.5),(p.SDLK_f,14)]:
            e=SimpleNamespace(type=p.SDL_KEYDOWN,key=key)
            with patch.object(p,'get_events',return_value=[e]):app.events(when)
        self.assertEqual(app.field.race,'returning')
        app.update(max(16,app.field.throw_at+.2))
        self.assertIsNone(app.field)
        self.assertEqual(app.game.bases,[False,True,False])
        self.assertEqual(app.stage,'ready')

    def test_field_out_can_end_final_inning(self):
        app=App(muted=True)
        app.start('batter')
        app.game.half=1
        app.game.outs=2
        app.finish('out',10)
        app.update(15)
        self.assertEqual(app.screen,'result')
        self.assertTrue(app.game.over)


if __name__=='__main__':unittest.main()
