"""w300_ab.py -- put the SAME crop of two frames side by side, at one scale.

WHY. "The cloak looks darker" is a memory claim, and memory is what has produced every
wrong number in this project. Two frames from two builds that differ only in one asset need
to be read as one image, with the crop box identical, or the comparison is an impression.

Usage:
  python _staging\\w300_ab.py <out.png> <a.png> <b.png> [x0 y0 x1 y1] [scale]

With no crop box the whole frame is used.
"""

import sys

from PIL import Image, ImageDraw


def main(argv):
    if len(argv) < 4:
        print('usage: w300_ab.py <out.png> <a.png> <b.png> [x0 y0 x1 y1] [scale]')
        return 2

    out, a_path, b_path = argv[1], argv[2], argv[3]
    a = Image.open(a_path).convert('RGB')
    b = Image.open(b_path).convert('RGB')

    if len(argv) >= 8:
        box = tuple(int(v) for v in argv[4:8])
        a = a.crop(box)
        b = b.crop(box)
        scale = float(argv[8]) if len(argv) > 8 else 2.0
    else:
        scale = float(argv[4]) if len(argv) > 4 else 1.0

    w = int(a.size[0] * scale)
    h = int(a.size[1] * scale)
    a = a.resize((w, h), Image.LANCZOS)
    b = b.resize((w, h), Image.LANCZOS)

    pad = 6
    sheet = Image.new('RGB', (w * 2 + pad * 3, h + pad * 2 + 18), (20, 20, 20))
    sheet.paste(a, (pad, pad + 18))
    sheet.paste(b, (pad * 2 + w, pad + 18))

    d = ImageDraw.Draw(sheet)
    d.text((pad + 3, 4), 'BEFORE  ' + a_path.split('\\')[-1], fill=(255, 210, 80))
    d.text((pad * 2 + w + 3, 4), 'AFTER  ' + b_path.split('\\')[-1], fill=(120, 255, 140))

    sheet.save(out, 'PNG')
    print('ab: %s  %dx%d' % (out, sheet.size[0], sheet.size[1]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
