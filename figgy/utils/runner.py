import os
import subprocess
import sys


def main():
    """Launch the game with the Pygame Zero runner of the current interpreter."""
    figgy_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"
    )
    return subprocess.call([sys.executable, "-m", "pgzero", figgy_path])


if __name__ == "__main__":
    sys.exit(main())
