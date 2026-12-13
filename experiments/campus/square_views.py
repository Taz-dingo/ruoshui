"""Bridge the calibrated library to the plaza with nadir and four oblique passes."""
import csv
import shutil
import sys
from pathlib import Path

from PIL import Image

LIB = Path('outputs/library')
# Visually checked centre frames and adjacent shots. Retain 0330 and its
# neighbours to recover the same local axes in check_sfm.py.
PASSES = {
    '101': [(268,272),(295,304),(793,798)],
    '102': [(67,72),(327,332),(570,575)],
}


def prepare(root, run):
    folder = run/'images'
    folder.mkdir(parents=True,exist_ok=False)
    for image in (LIB/'sfm50/images').glob('*.jpg'):
        shutil.copyfile(image,folder/image.name)
    if len(list(folder.glob('*.jpg'))) != 50:
        raise ValueError('Expected library pilot images')
    with (LIB/'photos.csv').open() as stream:
        meta = {r['file']:r for r in csv.DictReader(stream)}
    for card, spans in PASSES.items():
        for first,last in spans:
            for i in range(first,last+1):
                name = f'{card}MEDIA/DJI_{i:04d}.JPG'
                if meta[name]['camera'] != 'FC3170':
                    raise ValueError(name)
                dest = folder/f'{card}_{i:04d}.jpg'
                if not dest.exists():
                    with Image.open(root/name) as im:
                        im.draft('RGB',(1280,960))
                        im.resize((1280,960),Image.Resampling.LANCZOS).save(dest,quality=94)
    print(len(list(folder.glob('*.jpg'))),'joint frames')


if __name__ == '__main__':
    prepare(Path(sys.argv[1]),Path(sys.argv[2]))
