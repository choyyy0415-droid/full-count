"""Shared rectangles for drawing and clicking the match setup menu."""
from dataclasses import dataclass


@dataclass(frozen=True)
class MenuButton:
    rect: tuple
    action: str
    value: object = None

    def contains(self, x, y):
        left,bottom,width,height=self.rect
        return left<=x<left+width and bottom<=y<bottom+height


INNING_CHOICES=(1,3,6,9)
DIFFICULTY_BUTTONS=tuple(MenuButton((350+i*218,475,202,70),'difficulty',i) for i in range(2))
INNING_BUTTONS=tuple(MenuButton((350+i*104,365,92,65),'innings',n) for i,n in enumerate(INNING_CHOICES))
START_BUTTONS=(MenuButton((174,270,752,72),'start','full'),
               MenuButton((174,198,350,56),'start','batter'),
               MenuButton((576,198,350,56),'start','pitcher'))
HELP_BUTTON=MenuButton((174,153,150,30),'help')
SOUND_BUTTON=MenuButton((744,153,182,30),'sound')
BUTTONS=(*DIFFICULTY_BUTTONS,*INNING_BUTTONS,*START_BUTTONS,HELP_BUTTON,SOUND_BUTTON)
