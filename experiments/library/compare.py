"""Local-only reference vs render contact sheet. Same crop in each pair."""
import sys
from pathlib import Path

from PIL import Image

out = Path('outputs/library')
board = Image.new('RGB', (1410, 930), '#202020')
for i, (source, view, left) in enumerate([
    ('101MEDIA/DJI_0834.JPG', 'south', 100),
    ('102MEDIA/DJI_0279.JPG', 'north', 270),
]):
    for j, path in enumerate([Path(sys.argv[1]) / source, out / f'{view}.png']):
        with Image.open(path) as im:
            assert im.size == ((4000, 3000) if not j else (1000, 750))
            preview = im.resize((1000, 750), Image.Resampling.LANCZOS)
            board.paste(preview.crop((left, 110, left+700, 570)), (710*j, 470*i))
board.save(out / 'comparison.jpg', quality=95)
