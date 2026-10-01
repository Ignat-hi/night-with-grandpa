from PIL import Image
import random, os

# A correct ORM for cloth.  UE convention: R = Ambient Occlusion,
# G = Roughness, B = Metallic.  The placeholder was RGB(255, 0, 155):
# AO 1.0, roughness 0.0, metallic 0.61 -> a near-mirror, which is why a
# genuinely near-black cloak rendered WHITE (it was reflecting the environment).
#
# Target per docs/topic/ai-and-npc.md: "GN_Cloth (black, roughness 0.85)".
#   R = 255  -> AO 1.0, no self-occlusion
#   G = 217  -> roughness 0.85, cloth
#   B = 0    -> metallic 0.0, dielectric
# Cloth is a dielectric.  Any non-zero blue here is the bug.
W = H = 2048
random.seed(1979)   # the setting's year, because it is that kind of project

base_r, base_g, base_b = 255, 217, 0
img = Image.new('RGB', (W, H))
px = img.load()
for y in range(H):
    for x in range(W):
        # Mild roughness variation so the cloth is not one dead-flat specular
        # lobe. Deliberately small: +-0.035 around 0.85, i.e. G in 208..226.
        n = random.randint(-9, 9)
        px[x, y] = (base_r, max(0, min(255, base_g + n)), base_b)

out = r'E:\GNight\_staging\tex\T_GNCloth_ORM_FIXED.png'
img.save(out, optimize=True)
print('wrote', out, os.path.getsize(out), 'B', img.size)

# Prove the write before it is imported anywhere.
chk = Image.open(out).convert('RGB')
import collections
c = collections.Counter(chk.get_flattened_data() if hasattr(chk,'get_flattened_data') else list(chk.getdata()))
print('distinct colours:', len(c))
print('mean RGB:', tuple(round(sum(k[i]*v for k,v in c.items())/sum(c.values()),1) for i in range(3)))
for col, n in c.most_common(3):
    print('  ', col, 'x', n, '-> AO %.2f rough %.2f metal %.2f' % (col[0]/255, col[1]/255, col[2]/255))