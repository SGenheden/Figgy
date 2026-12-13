# Python upgrade, stage 2: Python 3.14 and later

*Written 2026-12-13. Re-check the dependency facts below before starting.*

## Where we are

Stage 1 (branch `modernize-py313`) moved Figgy to Python 3.10–3.13 without
changing the game itself:

- packaging moved to `pyproject.toml`; the runtime dependency is only `pgzero`
- the `figgy` command starts the game with the current interpreter
  (`python -m pgzero`), so it works in a virtualenv that is not activated
- GitHub Actions runs the tests on 3.10–3.13
- `tests/test_engine.py` covers the game engine (ticks, pause, drop, line
  clearing, speed-up and a full scripted game until game over); `game_logic.py`
  has 99 % coverage

Verified on Python 3.13.5 with pygame 2.6.1, pgzero 1.2.1 and numpy 2.5.5:
all tests pass with warnings turned into errors, and the game starts and runs.

## Why 3.13 is the ceiling today

| Package | Latest release | Python support |
|---|---|---|
| `pygame` | 2.6.1 (2024-09-29) | wheels for CPython up to 3.13 only; on 3.14+ pip falls back to building from source, which needs SDL2 development libraries and usually fails |
| `pgzero` | 1.2.1 (2021-03-02) | pure Python, works on 3.13, but unmaintained; it requires `pygame~=2.0` **by distribution name** |
| `pygame-ce` | 2.5.8 (2026-08-09) | wheels for CPython 3.10–3.15; maintained fork, imported as `pygame` |

`pygame-ce` would solve the problem, but pip does not accept it as a
replacement for `pygame`, so `pgzero` keeps pulling in upstream `pygame`.
There is no way to express "pgzero, but on pygame-ce" in `pyproject.toml`.

A scan of pgzero 1.2.1 found no use of standard-library modules removed in
recent Pythons (`imp`, `distutils`, `asynchat`, `imghdr`, ...), so pgzero itself
is not what breaks; only its dependency on `pygame` is.

## Recommended plan: replace pgzero with plain pygame-ce

Figgy uses only a small part of Pygame Zero:

| pgzero feature | Where | Replacement |
|---|---|---|
| `Actor` as base class of `Block` (image loading, `pos` with top-left anchor `(0, 0)`, `draw()`) | `figgy/game_logic.py:7`, `:10`, `:29` | small `Block` class holding a `pygame.Surface` and a pixel position; `draw(surface)` does `surface.blit(image, pos)`. Load images once, with `pygame.image.load(...).convert_alpha()` and `importlib.resources` to find them, and cache them by name. |
| `clock.schedule_interval` / `unschedule` | `figgy/game_logic.py:304-305`, `:326-328`, `:358`, `:370` | a ~30-line `Clock` class with the same three methods and a `tick(dt)` that fires due callbacks. Keeping the same interface means `Engine` does not change, and tests keep using `clock.tick(...)`. |
| `screen.fill`, `screen.draw.text(..., shadow=...)` | `figgy/main.py:13-22` | `surface.fill(...)`; text with `pygame.font.Font(None, size)`, drawn twice (offset grey copy first) for the shadow |
| `keyboard.n`, `keyboard.left`, ... inside `on_key_down` | `figgy/main.py:25-39` | handle `pygame.KEYDOWN` events and compare `event.key` with `pygame.K_n`, `pygame.K_LEFT`, ... |
| `WIDTH`, `HEIGHT`, `TITLE` globals and the `pgzrun` runner | `figgy/main.py:5-7`, `figgy/utils/runner.py` | an ordinary `main()` with `pygame.display.set_mode`, `pygame.display.set_caption` and a loop driven by `pygame.time.Clock().tick(60)` |
| `pgzero.game.screen` / `set_root` in tests | `tests/conftest.py` | no longer needed; pass the display surface to `draw()` |

Sketch of the new `figgy/main.py`:

```python
import sys

import pygame

from figgy.game_logic import Block, Clock, Engine

WIDTH = Block.block_size * Engine.scene_width
HEIGHT = Block.block_size * Engine.scene_height
KEYS = {
    pygame.K_n: "start_game",
    pygame.K_p: "pause_game",
    pygame.K_LEFT: "move_left",
    pygame.K_RIGHT: "move_right",
    pygame.K_UP: "rotate",
    pygame.K_DOWN: "drop",
}


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Figgy")
    clock = Clock()
    engine = Engine(clock)
    frame_timer = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_q
            ):
                pygame.quit()
                return 0
            if event.type == pygame.KEYDOWN and event.key in KEYS:
                getattr(engine, KEYS[event.key])()
        clock.tick(frame_timer.tick(60) / 1000)
        screen.fill((255, 255, 255))
        engine.draw(screen)
        if not engine.is_running:
            ...  # "Press N key to start game!" with shadow
        pygame.display.flip()
```

The `figgy` script then points straight at `figgy.main:main`, and
`figgy/utils/runner.py` and the subprocess call go away.

### Steps

1. **Branch** off the merged stage 1 work.
2. **Add the `Clock` class** to `figgy/game_logic.py` (or a new
   `figgy/clock.py`) with tests of its own: an interval fires repeatedly,
   `unschedule` removes every schedule of that callback, and scheduling the
   same callback twice gives two schedules (pgzero's behaviour: `Engine` always
   calls `unschedule` before `schedule_interval` to avoid this). Switch `tests/test_engine.py` to it. The engine tests must still pass
   unchanged; that proves the clock behaves the same.
3. **Rewrite `Block`** without `Actor`. Keep `grid_pos`, `origin`, `pos`,
   `move()` and `rotate()` exactly as they are; `tests/test_block.py` and
   `tests/test_falling.py` must pass unchanged. Change `draw()` to take the
   target surface and thread it through `FallingObject.draw` and `Engine.draw`.
4. **Rewrite `figgy/main.py`** as above; point the `figgy` entry point at
   `figgy.main:main`; delete `figgy/utils/runner.py` and `tests/test_runner.py`.
5. **Dependencies**: in `pyproject.toml` replace `pgzero~=1.2` with
   `pygame-ce>=2.5`. Extend the classifiers and the CI matrix with 3.14 and
   3.15 (keep 3.10 as minimum: pygame-ce needs it).
6. **Tests for `main.py`**: add a smoke test that posts a few `KEYDOWN`
   events and a `QUIT` event with `pygame.event.post` before calling `main()`,
   and checks that it returns 0. That covers `main.py`, which has no
   coverage today.
7. **Play it by hand** on 3.13 and on the newest Python: start, move, rotate,
   drop, clear a line, pause, game over, restart with `n`, quit with `q`.
   Compare the start text and block placement with the stage 1 version.
8. Update the README (it still says "with pygame zero") and this document.

### Things to watch out for

- **Both pygames installed**: `pygame` and `pygame-ce` share the `pygame`
  import name. An environment that still has the old `pygame` (for example
  pulled in by another package) can shadow pygame-ce. Use fresh virtualenvs and
  check `pygame.IS_CE` in a test.
- **Image anchor**: `Actor(image, pos, (0, 0))` anchors at the top left, so
  `pos` is the top-left pixel. Blit at `pos` directly, and don't centre.
- **Exact timing**: pgzero's clock fires each due callback at most once per
  tick, and schedules the next run `delay` seconds after the current clock time
  (not after the missed due time). Copy this so the speed-up levels and the
  0.01 s drop interval feel the same.
- **Errors in callbacks**: pgzero's clock catches an exception raised by a
  callback, prints the traceback and unschedules the callback, so a bug in
  `Engine._tick` silently freezes the falling piece instead of crashing. Decide
  deliberately whether the new clock should do the same (letting it crash is
  easier to debug).
- **Lower-case asset check**: pgzero refuses image names with upper-case
  letters. That check goes away; keep the image names lower case anyway.

## Alternatives considered

1. **Keep pgzero, install with `--no-deps` on top of pygame-ce**
   (`pip install pygame-ce numpy && pip install --no-deps pgzero`).
   This works as a manual stopgap, but `pip install .` cannot do it, and it
   leaves an unmaintained dependency in place. Not recommended beyond local
   experiments.
2. **Wait for upstream pygame wheels for 3.14+**. Zero code changes, but there
   has been no pygame release since September 2024. Check
   <https://pypi.org/project/pygame/#files> before starting; if a release with
   `cp314`/`cp315` wheels has appeared, adding the versions to CI may be all
   that is needed. pgzero would still be unmaintained, though.
3. **Wait for a new pgzero release** that supports pygame-ce. Check
   <https://pypi.org/project/pgzero/#history> and the project's GitHub. As of
   writing, the last release was in March 2021.

## When to do this

- When you need to run Figgy on Python 3.14 or newer, or
- when Python 3.13 nears end of support (October 2029), or
- earlier, if a pygame or pgzero release breaks the stage 1 setup.
