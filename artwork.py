"""Rebuild the title, HUD and sprites after a full bake."""
from pathlib import Path
from graphics import make_art

if __name__ == '__main__':
    make_art((Path(__file__).parent / 'data/atlas.bin').read_bytes())
