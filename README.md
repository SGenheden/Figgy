# Figgy

A Tetris-like game with pygame zero

Badges
======
[![Tests](https://github.com/SGenheden/Figgy/actions/workflows/tests.yml/badge.svg)](https://github.com/SGenheden/Figgy/actions/workflows/tests.yml) [![Coverage Status](https://coveralls.io/repos/github/SGenheden/Figgy/badge.svg)](https://coveralls.io/github/SGenheden/Figgy)

Installation
============
Figgy needs Python 3.10 – 3.13. (Newer Pythons are not supported yet, see
[docs/python-upgrade-stage2.md](docs/python-upgrade-stage2.md).)

To install this tool, clone or download the git repository. Change to the downloaded directory and install the software with

```
pip install .
```

Examples
========

```
figgy
```

Press ``n`` to start playing. Use the arrow keys to move (left/right), rotate (up)
and drop (down) the falling piece, ``p`` to pause and ``q`` to quit.

Development
===========

Install the package together with the test and development tools, and run the tests:

```
pip install -e ".[dev]"
pytest --cov=figgy
```

The block images in `figgy/images` can be regenerated with

```
python -m figgy.utils.create_img --colormap Pastel1
```

License
=======

Figgy is released under the MIT License, see [LICENSE](LICENSE).
