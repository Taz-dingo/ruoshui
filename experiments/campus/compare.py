"""Local reference boards, never a texture source. Supply the unmodified JPEG directory."""
import sys
from pathlib import Path

from PIL import Image, ImageStat

OUT = Path('outputs/campus/avenue')
# Regions in the 1050 x 700 comparison. Means are lighting cues, not geometric error.
PATCHES = {'side': (0, 0, 270, 340), 'canopy': (400, 0, 650, 340),
           'opening': (440, 440, 610, 520), 'road': (210, 580, 840, 700)}


def compare(refs):
    sheet = Image.new('RGB', (2100, 1400))
    for row, (number, label) in enumerate([('5854', 'may'), ('5855', 'low')]):
        for column, path in enumerate([refs/f'P104{number}.JPG', OUT/f'{label}.png']):
            with Image.open(path) as source:
                if source.width * 2 != source.height * 3:
                    raise ValueError(f'Expected 3:2 frame: {path}')
                image = source.convert('RGB').resize((1050, 700), Image.Resampling.LANCZOS)
            print(path.name, {key: round(ImageStat.Stat(image.crop(rect).convert('L')).mean[0])
                              for key, rect in PATCHES.items()})
            sheet.paste(image, (1050*column, 700*row))
    sheet.save(OUT/'comparison.jpg', quality=96)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
