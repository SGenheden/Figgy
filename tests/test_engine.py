import random

import pytest
from pgzero.clock import Clock

from figgy.game_logic import Block, Engine


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def engine(pygame_setup, clock):
    random.seed(1)
    return Engine(clock)


def make_block(x, y):
    block = Block("pastel1_0", {"x": 0, "y": 0})
    block.move(x - block.grid_pos[0], y - block.grid_pos[1])
    return block


def positions(engine):
    return sorted(engine._current.to_dict().keys())


def test_not_running_before_start(engine):
    assert not engine.is_running
    # Controls are ignored and drawing is a no-op before the game starts
    engine.move_left()
    engine.rotate()
    engine.drop()
    engine.draw()


def test_start_game(engine):
    engine.start_game()

    assert engine.is_running
    assert engine._current is not None
    assert engine._blocks == {}


def test_tick_moves_object_down(engine, clock):
    engine.start_game()
    before = positions(engine)

    clock.tick(Engine.default_tick_interval + 0.01)

    after = positions(engine)
    assert [(x, y + 1) for x, y in before] == after


def test_pause_stops_and_resumes_ticks(engine, clock):
    engine.start_game()
    engine.pause_game()
    before = positions(engine)

    clock.tick(5 * Engine.default_tick_interval)
    assert positions(engine) == before

    engine.pause_game()
    clock.tick(Engine.default_tick_interval + 0.01)
    assert positions(engine) != before


def test_drop_lands_object(engine, clock):
    engine.start_game()
    first = engine._current

    engine.drop()
    for _ in range(Engine.scene_height + 5):
        clock.tick(0.02)

    assert engine._current is not first
    assert len(engine._blocks) == len(first.to_dict())
    assert max(y for _, y in engine._blocks) == Engine.scene_height - 1


def test_remove_lines(engine):
    engine.start_game()
    bottom = Engine.scene_height - 1
    for line in range(bottom - 3, bottom + 1):
        for col in range(Engine.scene_width):
            engine._blocks[(col, line)] = make_block(col, line)
    loose = make_block(3, bottom - 4)
    engine._blocks[(3, bottom - 4)] = loose

    engine._check_lines()

    assert engine._completed_lines == 4
    assert list(engine._blocks) == [(3, bottom)]
    assert engine._blocks[(3, bottom)] is loose
    assert loose.pos == (3 * Block.block_size, bottom * Block.block_size)
    # Every fourth line speeds the game up
    assert engine._tick_interval == pytest.approx(Engine.default_tick_interval - 0.1)


def test_play_until_game_over(engine, clock, pygame_setup):
    engine.start_game()
    current = None
    for step in range(20000):
        if not engine.is_running:
            break
        if engine._current is not current:
            current = engine._current
            for _ in range(random.randint(0, 3)):
                engine.rotate()
            for _ in range(random.randint(0, 6)):
                random.choice([engine.move_left, engine.move_right])()
            engine.drop()
        clock.tick(0.02)
        if step % 25 == 0:
            pygame_setup.fill((255, 255, 255))
            engine.draw()

    assert not engine.is_running
    for x, y in engine._blocks:
        assert 0 <= x < Engine.scene_width
        assert 0 <= y < Engine.scene_height
