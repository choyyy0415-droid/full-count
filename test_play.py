"""Exercise the real input/update flow without waiting for a human."""
import random
import unittest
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
        app=App()
        app.start('batter')
        app.game.half=1
        app.action(10)
        app.mouse=app.pitch['target']
        app.action(10+app.pitch['duration'])
        self.assertEqual(app.game.scores,[0,1])
        self.assertEqual(app.message,'홈런!')

    def test_pitch_target_locks_during_gauge(self):
        app=App()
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
            app=App()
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


if __name__=='__main__':unittest.main()
