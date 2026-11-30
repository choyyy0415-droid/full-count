"""Rendering-independent arcade baseball rules."""
from dataclasses import dataclass, field
import random


@dataclass
class Game:
    innings: int = 1
    inning: int = 1
    half: int = 0
    scores: list = field(default_factory=lambda: [0, 0])
    balls: int = 0
    strikes: int = 0
    outs: int = 0
    bases: list = field(default_factory=lambda: [False, False, False])
    over: bool = False
    hits: list = field(default_factory=lambda: [0, 0])
    home_runs: list = field(default_factory=lambda: [0, 0])
    strikeouts: list = field(default_factory=lambda: [0, 0])
    inning_scores: list = field(default_factory=list)

    def __post_init__(self):
        if not self.inning_scores:
            self.inning_scores = [[0] * self.innings for _ in range(2)]

    def score(self, runs=1):
        self.scores[self.half] += runs
        self.inning_scores[self.half][self.inning - 1] += runs

    def reset_count(self):
        self.balls = self.strikes = 0

    def out(self):
        self.reset_count()
        self.outs += 1
        if self.outs == 3:
            self.outs = 0
            self.bases = [False] * 3
            if self.half == 0:
                self.half = 1
            elif self.inning == self.innings:
                self.over = True
            else:
                self.inning += 1
                self.half = 0

    def apply(self, result):
        if self.over:
            return '경기 종료'
        if result == 'ball':
            self.balls += 1
            if self.balls < 4:
                return '볼'
            self.reset_count()
            if all(self.bases):
                self.score()
            if self.bases[0] and self.bases[1]:
                self.bases[2] = True
            if self.bases[0]:
                self.bases[1] = True
            self.bases[0] = True
            return '볼넷'
        if result == 'foul':
            self.strikes = min(2, self.strikes + 1)
            return '파울'
        if result == 'strike':
            self.strikes += 1
            if self.strikes == 3:
                self.strikeouts[self.half] += 1
                self.out()
                return '삼진!'
            return '스트라이크'
        if result == 'out':
            self.out()
            return '아웃!'
        steps = {'single': 1, 'double': 2, 'homer': 4}[result]
        self.hits[self.half] += 1
        if result == 'homer':
            self.home_runs[self.half] += 1
        new = [False] * 3
        for i, occupied in enumerate(self.bases):
            if occupied:
                target = i + steps
                if target >= 3:
                    self.score()
                else:
                    new[target] = True
        if steps == 4:
            self.score()
        else:
            new[steps - 1] = True
        self.bases = new
        self.reset_count()
        return {'single': '안타!', 'double': '2루타!', 'homer': '홈런!'}[result]


def contact(timing, distance, bonus=1.0):
    """Timing in seconds and aim error in pixels."""
    if timing > .19 * bonus or distance > 105:
        return 'strike'
    if timing > .12 * bonus or distance > 65:
        return 'foul'
    quality = max(0, 1 - timing / (.16 * bonus)) * max(0, 1 - distance / 110)
    if quality > .78:
        return 'homer'
    if quality > .52:
        return 'double'
    if quality > .25:
        return 'single'
    return 'out'


def simulate_half(game, rng=None):
    rng = rng or random
    before = (game.inning, game.half)
    score = sum(game.scores)
    while not game.over and (game.inning, game.half) == before:
        game.apply(rng.choices(['out', 'single', 'double', 'homer', 'ball', 'strike'],
                               [48, 16, 5, 2, 13, 16])[0])
    return sum(game.scores) - score
