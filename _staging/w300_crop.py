import sys
from PIL import Image
src, dst, x0, y0, x1, y1, scale = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), float(sys.argv[7])
im = Image.open(src).convert('RGB')
c = im.crop((x0, y0, x1, y1))
c = c.resize((int(c.size[0]*scale), int(c.size[1]*scale)), Image.LANCZOS)
c.save(dst, 'PNG')
print('%s -> %s %dx%d' % (src, dst, c.size[0], c.size[1]))
