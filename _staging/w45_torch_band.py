# w45_torch_band.py -- the torch is a CONE, so a whole-frame mean cannot see it.
#
# The gate's test was `on_mean > off_mean * 1.5`, and it printed TORCH_NO_MEASURABLE_EFFECT for a run
# where the lit band on the tree trunk is plainly visible (eyes, 2026-10-25). A flashlight covers a few
# percent of a 1280x720 frame, so its contribution to the mean is bounded by that few percent no matter
# how bright it is. The instrument that works is a LOCAL delta against a control the light cannot reach:
# here the trunk's mid-height band (where the cone lands) versus the sky above it (which a hand torch
# cannot illuminate at this camera pitch).
#
# ASCII only, Python 3, PIL. Usage: python _staging\w45_torch_band.py <off.png> <on.png>

import sys
from PIL import Image

# Image coordinates include the 31 px PrintWindow title bar, and y=31 is the first content row.
BOXES = [
    ('trunk_lit',   (630, 260, 720, 430)),
    ('sky_control', (60, 60, 200, 200)),
    ('ground_ctrl', (1120, 560, 1240, 660)),
    ('whole_frame', (0, 31, 1280, 720)),
]


def box_mean(im, box):
    c = im.crop(box)
    px = list(c.getdata())
    return sum(px) / float(len(px)) if px else 0.0


def main(argv):
    if len(argv) != 3:
        print('usage: w45_torch_band.py <off.png> <on.png>')
        return 2
    a = Image.open(argv[1]).convert('L')
    b = Image.open(argv[2]).convert('L')
    if a.size != b.size:
        print('size mismatch %s vs %s' % (a.size, b.size))
        return 1
    print('%-13s %8s %8s %8s %7s' % ('region', 'off', 'on', 'delta', 'ratio'))
    for name, box in BOXES:
        off = box_mean(a, box)
        on = box_mean(b, box)
        ratio = (on / off) if off > 0.5 else float('inf')
        print('%-13s %8.2f %8.2f %8.2f %7s' % (
            name, off, on, on - off, ('%.2fx' % ratio) if ratio != float('inf') else 'inf'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
