import os

import pytest
import pygame
import pgzero.game
from pgzero.loaders import set_root

import figgy
from figgy.game_logic import Block, Engine


@pytest.fixture
def pygame_setup():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.init()
    screen = pygame.display.set_mode(
        (Block.block_size * Engine.scene_width, Block.block_size * Engine.scene_height)
    )
    # Normally done by the Pygame Zero runner; needed for Actor.draw()
    pgzero.game.screen = screen
    set_root(os.path.dirname(os.path.abspath(figgy.__file__)))
    yield screen
    pgzero.game.screen = None
    pygame.display.quit()
