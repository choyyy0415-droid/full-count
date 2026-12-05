"""Exercise the real input/update flow without waiting for a human."""
import random
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import pico2d as p
from main import App, W, H
from menu_layout import DIFFICULTY_BUTTONS, INNING_BUTTONS, START_BUTTONS, HELP_BUTTON


class PlayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p.open_canvas(W,H)

    @classmethod
    def tearDownClass(cls):
        p.close_canvas()

    def test_menu_clicks_pass_difficulty_and_innings_to_either_role(self):
        def click(app,button):
            x,y,w,h=button.rect
            event=SimpleNamespace(type=p.SDL_MOUSEBUTTONDOWN,button=p.SDL_BUTTON_LEFT,
                                  x=x+w//2,y=H-y-h//2)
            with patch.object(p,'get_events',return_value=[event]):app.events(10)
        for start in START_BUTTONS:
            app=App(muted=True)
            for button in INNING_BUTTONS:
                click(app,button)
                self.assertEqual(app.innings,button.value)
                self.assertEqual(app.screen,'menu')
            click(app,DIFFICULTY_BUTTONS[1])
            self.assertEqual(app.difficulty.name,'보통')
            click(app,HELP_BUTTON)
            app.close_overlay(11)
            self.assertEqual((app.innings,app.difficulty_index),(9,1))
            click(app,start)
            self.assertEqual(app.screen,'intro')
            self.assertEqual(app.game.innings,9)
            self.assertEqual(app.mode,start.value)
            self.assertEqual(app.role,'pitcher' if start.value=='full' else start.value)
            self.assertEqual(app.difficulty_index,1)

    def test_full_match_controls_pitching_and_batting_in_every_inning(self):
        random.seed(71)
        app=App(muted=True);app.innings=3;app.start('full')
        seen=set()
        for tick in range(15000):
            now=10+tick*.2
            app.update(now)
            if app.game.over:break
            seen.add((app.game.inning,app.game.half,app.role))
            self.assertTrue(app.controls_half())
            if app.field or now<app.wait_until:continue
            if app.role=='pitcher':
                app.mouse=(550,330)
                if app.stage in ('ready','gauge'):app.action(now)
            elif app.stage=='ready':app.action(now)
            elif app.pitch and not app.pitch['swing']:
                if now>=app.pitch['start']+app.pitch['duration']-.7:app.action(now)
        self.assertTrue(app.game.over)
        self.assertEqual(app.screen,'result')
        for inning in range(1,4):
            self.assertIn((inning,0,'pitcher'),seen)
            self.assertIn((inning,1,'batter'),seen)
        app.start(app.mode)
        self.assertEqual((app.mode,app.role),('full','pitcher'))

    def test_specialist_ai_half_is_played_pitch_by_pitch_and_blocks_manual_swing(self):
        app=App(muted=True);app.start('batter')
        app.update(10)
        self.assertEqual((app.game.inning,app.game.half),(1,0))
        self.assertIsNotNone(app.pitch)
        self.assertFalse(app.controls_half())
        app.action(10.1)
        self.assertFalse(app.pitch['swing'])
        click=SimpleNamespace(type=p.SDL_MOUSEBUTTONDOWN,button=p.SDL_BUTTON_LEFT)
        with patch.object(p,'get_events',return_value=[click]):app.events(10.2)
        self.assertFalse(app.pitch['swing'])
        arrival=app.pitch['start']+app.pitch['duration']
        app.pitch['target']=(550,330)
        with patch('main.random.random',return_value=.5),patch('main.contact',return_value='single'):
            app.update(arrival+.001)
        self.assertIsNotNone(app.field)
        self.assertFalse(app.field.manual)
        self.assertEqual(app.game.hits,[0,0])
        app.update(app.field.started+10)
        self.assertEqual(app.game.hits,[1,0])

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
