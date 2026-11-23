"""w300_sheet.py -- assemble a numbered burst of frames into ONE contact sheet.

WHY. Reading 24 full frames costs 24 image reads. One contact sheet costs one, and the frame
index printed on each tile is enough to pick the frames worth opening at full size.

ASCII only, Python 3, PIL.

Usage: python _staging\\w300_sheet.py <out.png> <glob-or-dir> [cols] [thumb_width]
"""

import glob
import os
import sys

from PIL import Image, ImageDraw

def collect(arg):
    if os.path.isdir(arg):
        return sorted(glob.glob(os.path.join(arg, '*.png')))
    return sorted(glob.glob(arg))

def main(argv):
    if len(argv) < 3:
        print('usage: w300_sheet.py <out.png> <glob-or-dir> [cols] [thumb_width]')
        return 2
    out = argv[1]
    files = collect(argv[2])
    cols = int(argv[3]) if len(argv) > 3 else 6
    tw = int(argv[4]) if len(argv) > 4 else 320
    if not files:
        print('no files matched %s' % argv[2])
        return 1

    first = Image.open(files[0])
    th = int(tw * first.size[1] / float(first.size[0]))
    rows = (len(files) + cols - 1) // cols
    pad = 4
    sheet = Image.new('RGB', (cols * (tw + pad) + pad, rows * (th + pad) + pad), (18, 18, 18))

    for i, path in enumerate(files):
        im = Image.open(path).convert('RGB').resize((tw, th), Image.LANCZOS)
        x = pad + (i % cols) * (tw + pad)
        y = pad + (i // cols) * (th + pad)
        sheet.paste(im, (x, y))
        d = ImageDraw.Draw(sheet)
        label = os.path.basename(path).replace('.png', '')
        label = label[-24:]
        d.rectangle([x, y, x + 8 * len(label) + 6, y + 14], fill=(0, 0, 0))
        d.text((x + 3, y + 2), label, fill=(0, 255, 120))

    sheet.save(out, 'PNG')
    print('sheet: %s  %d files  %dx%d' % (out, len(files), sheet.size[0], sheet.size[1]))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
