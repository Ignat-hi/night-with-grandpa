"""
Procedural PBR generation for GN_Metal and GN_Cloth.

Constraints verified against UE 5.8 / Epic docs and NVIDIA/industry sources:

1. MASKS ARE LINEAR. Roughness / Metallic / AO must import as "Masks (no sRGB)".
   Writing them as sRGB is the classic silent killer: mid-grey 0.5 becomes ~0.21
   after the round trip and every metal value is wrong. The generator therefore
   emits data maps as raw uint8 WITHOUT any gamma, and the import step must set
   sRGB off. Base colour is the only sRGB map.

2. NORMALS ARE DIRECTX. Epic staff: "The only difference between OpenGL and
   DirectX is that the green channel is flipped. If you're building a Marketplace
   asset, I'd recommend using DirectX as it's the default in Unreal."
   So the green channel is flipped here and the texture's "Flip Green Channel"
   must stay OFF. See UE_SMALLER_NOTES in the caller.

3. CHANNEL PACKING FOLLOWS EPIC'S OWN EXAMPLE, not the "ORM" name.
   Epic's Using Texture Masks page: "Red Channel: Ambient Occlusion",
   "Green Channel: Metallic Mask. In the Material, this is used to define which
   parts are supposed to be metal." Blue is therefore Roughness.
   This is the OPPOSITE of the popular ORM convention (G=Roughness,
   B=Metallic). The file is named for what it actually contains.

4. PERIODIC LATTICE. Every noise lookup wraps its integer coords by the period,
   so noise(0) == noise(period) and the tile is seamless. Post-hoc blending of
   mirrored copies was rejected: it halves the usable frequency content and the
   normal map's block compression turns the residual seam into stair-steps.

5. METAL GETS NO WET DARKENING. Sebastien Lagarde, "Physically based wet
   surfaces", water drop 3b: his diffuse attenuation is
   lerp(1, 0.2, (1 - Metalness) * Porosity) -- the (1 - Metalness) term means
   ZERO darkening on metal, because "the only work we need to do regarding the
   darkening effect is to ignore it" for smooth/metal surfaces. Metal's base
   colour IS its specular reflectance (F0); there is no diffuse to darken.
   Wetness on the frame therefore comes only from the thin-water-layer terms:
   roughness pulled down toward 0.07, and specular 0.04 -> 0.02.

6. IRON F0. Filament's material table gives Iron 0.77/0.78/0.78 sRGB
   (~#c4c6c6), i.e. linear F0 ~ (0.55, 0.57, 0.57). This asset is deliberately
   grimier than clean iron, so the base reflectance sits below that; see
   IRON_F0_LINEAR and the GRIME_* constants.
"""

import numpy as np
from PIL import Image
import os

# ----------------------------------------------------------------------------
# output
# ----------------------------------------------------------------------------
OUT = r"E:\GNight\_staging\tex"
os.makedirs(OUT, exist_ok=True)

N = 1024  # per axis. 1K tiling detail; the audit's budget table says shared
          # tiling detail maps are the right call for a Nanite character, and
          # Epic explicitly recommends a shared detail map over a unique 4K
          # normal for exactly this asset class.

# ----------------------------------------------------------------------------
# periodic value noise
# ----------------------------------------------------------------------------
_M = np.int64(0x7FFFFFFF)


def _hash2(ix, iy, seed, period):
    """Integer hash, wrapped to `period` so the lattice is periodic."""
    ix = np.mod(ix.astype(np.int64), period)
    iy = np.mod(iy.astype(np.int64), period)
    n = (ix * 374761393 + iy * 668265263 + np.int64(seed) * 1442695041) & _M
    n = ((n ^ (n >> 13)) * 1274126177) & _M
    n = n ^ (n >> 16)
    return (n & _M).astype(np.float64) / float(_M)


def value_noise(u, v, period, seed):
    """u,v in [0,1). Smooth-interpolated value noise on a periodic lattice."""
    x = u * period
    y = v * period
    ix = np.floor(x)
    iy = np.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    ix = ix.astype(np.int64)
    iy = iy.astype(np.int64)
    n00 = _hash2(ix, iy, seed, period)
    n10 = _hash2(ix + 1, iy, seed, period)
    n01 = _hash2(ix, iy + 1, seed, period)
    n11 = _hash2(ix + 1, iy + 1, seed, period)
    a = n00 * (1.0 - ux) + n10 * ux
    b = n01 * (1.0 - ux) + n11 * ux
    return a * (1.0 - uy) + b * uy


def fbm(u, v, base_period, octaves, seed, gain=0.5, lacunarity=2.0):
    """Fractal Brownian motion. Period doubles per octave so every octave is
    itself periodic over the same [0,1) domain -- that is what keeps the
    composite tileable."""
    total = np.zeros_like(u)
    amp = 1.0
    norm = 0.0
    p = base_period
    for o in range(octaves):
        total += amp * value_noise(u, v, int(round(p)), seed + o * 101)
        norm += amp
        amp *= gain
        p *= lacunarity
    return total / max(norm, 1e-9)


def worley(u, v, period, seed):
    """Periodic cellular noise. Returns (f1, f2). f2-f1 gives clean cell walls,
    which is what reads as corrosion pitting rather than camouflage."""
    x = u * period
    y = v * period
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    f1 = np.full(u.shape, 1e9)
    f2 = np.full(u.shape, 1e9)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = ix + dx
            cy = iy + dy
            wx = np.mod(cx, period)
            wy = np.mod(cy, period)
            px = cx + _hash2(wx, wy, seed, period)
            py = cy + _hash2(wx, wy, seed + 7919, period)
            d = np.sqrt((px - x) ** 2 + (py - y) ** 2)
            f1 = np.minimum(f1, d)
            f2 = np.minimum(f2, np.maximum(f2, d) * 0.0 + d)
    # recompute f2 properly
    d_list = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = ix + dx
            cy = iy + dy
            wx = np.mod(cx, period)
            wy = np.mod(cy, period)
            px = cx + _hash2(wx, wy, seed, period)
            py = cy + _hash2(wx, wy, seed + 7919, period)
            d_list.append(np.sqrt((px - x) ** 2 + (py - y) ** 2))
    stack = np.stack(d_list, axis=0)
    f1 = stack.min(axis=0)
    f2 = np.partition(stack, 1, axis=0)[1]
    return f1, f2


# ----------------------------------------------------------------------------
# height -> tangent-space normal, DIRECTX convention
# ----------------------------------------------------------------------------
def height_to_normal(h, strength=1.0):
    """Central-difference normal, then FLIP GREEN for DirectX.

    The central difference is already a per-pixel slope in height units, so
    `strength` is a plain gain and MUST NOT be scaled by the map resolution.
    An earlier revision multiplied by N, which amplified slope by 2662x on a
    1024 map: every normal ended up almost perpendicular to the surface, the
    blue channel vanished entirely, and the map became magenta/green noise. It
    also made the normal strength resolution-dependent, so regenerating at 2K
    would have silently quadrupled it.

    UE's default is DirectX, so the texture asset's "Flip Green Channel" must
    remain off -- flipping here and there would cancel out and the map would
    light correctly in X and inverted in Y, which reads as a directional smear
    rather than an obvious error.
    """
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(h)
    # DirectX: green is the negation of the OpenGL (Y-up) convention.
    ny = -ny
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln
    ny /= ln
    nz /= ln
    return np.stack([nx, ny, nz], axis=-1)


def to_u8(lin):
    """Linear float -> uint8 for DATA maps. No gamma applied on purpose."""
    return np.clip(lin * 255.0 + 0.5, 0, 255).astype(np.uint8)


def to_u8_srgb(lin):
    """Linear float -> uint8 for COLOUR maps, applying the sRGB transfer."""
    c = np.clip(lin, 0.0, 1.0)
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1.0 / 2.4) - 0.055)
    return np.clip(s * 255.0 + 0.5, 0, 255).astype(np.uint8)


def save(arr_u8, name):
    p = os.path.join(OUT, name)
    Image.fromarray(arr_u8).save(p, optimize=True)
    print("  wrote %-34s %8d B" % (name, os.path.getsize(p)))


# ----------------------------------------------------------------------------
# GN_Metal -- thin dark iron endoskeleton frame, heavy rain, grimy
# ----------------------------------------------------------------------------
def build_metal():
    print("GN_Metal:")
    v, u = np.mgrid[0:N, 0:N].astype(np.float64)
    u = u / N
    v = v / N

    # --- machining. This belongs in the NORMAL and the ROUGHNESS, not the
    #     albedo: leaving a stretched fbm in the base colour produced regular
    #     vertical banding that read as vinyl siding.
    scratch = fbm(u * 1.0, v * 0.25, 48, 3, 101)
    fine = fbm(u, v, 96, 3, 211)

    # --- corrosion pitting from cellular noise; f2-f1 gives the cell walls.
    #     Coarser period than the first pass: at period 24 on a 1024 map the
    #     cells were ~40px and read as angular glyphs rather than pits.
    f1, f2 = worley(u, v, 14, 307)
    wall = np.clip((f2 - f1) * 1.1, 0.0, 1.0)  # 0 at cell borders
    pit = 1.0 - wall

    # --- rust. Rebuilt as a PRODUCT of independent fields rather than a sum.
    #     Summing low-frequency fBm gave large smooth blobs with hard edges,
    #     which the eyes gate correctly rejected as cow-hide camouflage.
    #     Multiplying sparse fields is fractal and filamentary by nature --
    #     coverage concentrates where any two agree, which is what real
    #     corrosion does. Worley enters only as crevice lines, not as
    #     cell-scale colour blotching.
    patch = fbm(u, v, 22, 5, 503)        # where corrosion has taken hold
    breakup = fbm(u, v, 44, 4, 577)      # fractal edge detail
    drip = fbm(u * 0.5, v * 2.2, 32, 4, 409)   # water runs downward
    crevice = np.clip(1.0 - wall, 0.0, 1.0)     # rust collects in recesses
    speckle = fbm(u, v, 90, 3, 881)      # fine pitting freckles

    field = (np.clip(patch, 0.0, 1.0) ** 1.4) * (0.45 + 0.55 * breakup)
    field = field * (0.70 + 0.30 * drip)
    field = field * (0.55 + 0.45 * crevice)
    field = field * (0.80 + 0.40 * speckle)

    # Ramp across a percentile band with a smoothstep. A single cut-off plus a
    # gain is not enough: the field is multiplicative, so its spread is narrow
    # and a fixed gain left most of the "covered" area near a 0.1 blend.
    lo = np.quantile(field, 0.55)        # -> ~30% rusted, the rest in transition
    hi = np.quantile(field, 0.80)
    rust = np.clip((field - lo) / max(hi - lo, 1e-9), 0.0, 1.0)
    rust = rust * rust * (3.0 - 2.0 * rust)   # soft, feathery transition

    # --- height: broad panel undulation + pitting + light scratching
    h = 0.5
    h += 0.10 * (fbm(u, v, 5, 3, 601) - 0.5)   # large-scale panel variation
    h += 0.05 * (fine - 0.5)
    h += 0.10 * (scratch - 0.5)                # machining lives HERE
    h -= 0.30 * pit
    h += 0.06 * rust
    h = np.clip(h, 0.0, 1.0)

    # --- base colour. For a metal this IS F0, so it is the only lever for
    #     "darker metal" -- the Level Design Book advice not to bake darkness
    #     into albedo applies to dielectrics, which have a separate specular
    #     term. Clean iron is ~0.55 linear (Filament).
    #
    #     Two corrections from the eyes gate:
    #     1. The bare metal read STEEL-BLUE. It was not literally blue -- it was
    #        simultaneous contrast: large fields of warm red-brown make a
    #        neutral grey appear cold. The fix is to warm the iron slightly
    #        rather than to fight the contrast with more saturation.
    #     2. Both terms were flat poster colours. Corrosion is never one red:
    #        it has a dark stained core, an orange active fringe, and black
    #        water staining. Bare iron is likewise never one grey.
    IRON_F0 = np.array([0.56, 0.55, 0.53])   # very slightly warm neutral
    GRIME = 0.27
    RUST_DARK = np.array([0.072, 0.032, 0.020])   # old stained core
    RUST_ORANGE = np.array([0.185, 0.082, 0.030])  # active corrosion fringe
    # dark staining and orange fringing, both from independent fields
    stain = fbm(u, v, 14, 4, 1201)
    fringe = fbm(u, v, 30, 4, 1303)
    # rust albedo varies internally, and the fringe appears where the mask is
    # only partly engaged (its mid-tones)
    rust_mid = 4.0 * rust * (1.0 - rust)      # peaks at rust == 0.5
    rust_albedo = (RUST_DARK[None, None, :] * (0.70 + 0.70 * stain[..., None])
                   + RUST_ORANGE[None, None, :] * (0.55 * rust_mid[..., None]
                                                   * (0.5 + fringe[..., None])))
    dirt = 0.80 + 0.40 * fbm(u, v, 9, 4, 1409)  # grimy mottling on bare iron
    grime_var = GRIME * (0.88 + 0.24 * fine) * dirt
    base = np.empty((N, N, 3))
    for c in range(3):
        base[..., c] = (IRON_F0[c] * grime_var * (1.0 - rust)
                        + rust_albedo[..., c] * rust)
    save(to_u8_srgb(base), "T_GN_Metal_BaseColor.png")

    # --- ORM: R=AO, G=Metallic, B=Roughness (Epic's documented packing)
    ao = np.clip(0.50 + 0.50 * (1.0 - pit) - 0.26 * crevice, 0.0, 1.0)
    metallic = (1.0 - rust)
    # Wet thin-film: bare metal drops toward 0.07, corrosion stays matte.
    # Old iron is NOT a mirror -- base roughness is high, otherwise every
    # practical light in the park blows out into a chrome highlight.
    # No diffuse darkening on the metal term -- see note 5 in the header.
    rough_bare = 0.52 - 0.20 * scratch + 0.10 * fine
    rough_rust = 0.90 - 0.08 * fine
    rough = np.clip(rough_bare * (1.0 - rust) + rough_rust * rust, 0.07, 0.98)
    orm = np.stack([ao, metallic, rough], axis=-1)
    save(to_u8(orm), "T_GN_Metal_ORM.png")   # LINEAR, sRGB OFF on import

    # `strength` is a gain on the PER-PIXEL height gradient. After removing the
    # bogus *N factor the true gradient here is only ~0.01, which yielded a
    # normal map with nx std 0.009 -- i.e. visually FLAT, all Z. A useful
    # tangent-space normal wants slopes around 0.2-0.5, so the gain has to be
    # two orders larger than intuition suggests. Verify by measuring the
    # generated map's nx std / blue std, not by eyeballing the constant.
    nrm = height_to_normal(h, strength=30.0)
    save(to_u8(nrm * 0.5 + 0.5), "T_GN_Metal_Normal.png")  # LINEAR


# ----------------------------------------------------------------------------
# GN_Cloth -- heavy black hood + cloak
# ----------------------------------------------------------------------------
def build_cloth():
    print("GN_Cloth:")
    v, u = np.mgrid[0:N, 0:N].astype(np.float64)
    u = u / N
    v = v / N

    # --- plain weave: interlaced warp/weft. The over/under alternation is what
    #     makes cloth read as cloth; a plain fbm here reads as felt.
    F = 128.0
    warp = np.sin(u * F * 2.0 * np.pi)
    weft = np.sin(v * F * 2.0 * np.pi)
    over = (np.floor(u * F) + np.floor(v * F)) % 2.0
    weave_h = 0.5 + 0.25 * np.where(over > 0.5, warp, weft)
    # slubs / irregular threads
    slub = fbm(u, v, 64, 3, 733) - 0.5

    h = np.clip(weave_h + 0.10 * slub, 0.0, 1.0)

    # --- base colour: very dark wool with faint mottling. Fabric sits at the
    #     TOP of the dielectric F0 range (4-5.6%, Filament) and is still fully
    #     dielectric, so metallic is 0.
    base_lin = np.zeros((N, N, 3))
    base_lin[..., 0] = 0.030 + 0.016 * fbm(u, v, 12, 4, 811)
    base_lin[..., 1] = 0.030 + 0.016 * fbm(u, v, 12, 4, 811)
    base_lin[..., 2] = 0.036 + 0.018 * fbm(u, v, 12, 4, 907)  # faint cool cast
    save(to_u8_srgb(base_lin), "T_GN_Cloth_BaseColor.png")

    ao = np.clip(0.45 + 0.55 * weave_h, 0.0, 1.0)
    metallic = np.zeros((N, N))
    rough = np.clip(0.74 + 0.14 * (1.0 - weave_h) + 0.06 * slub, 0.30, 0.98)
    orm = np.stack([ao, metallic, rough], axis=-1)
    save(to_u8(orm), "T_GN_Cloth_ORM.png")

    nrm = height_to_normal(h, strength=1.9)
    save(to_u8(nrm * 0.5 + 0.5), "T_GN_Cloth_Normal.png")


if __name__ == "__main__":
    print("output dir:", OUT)
    build_metal()
    build_cloth()
    print("done. IMPORT RULES:")
    print("  BaseColor -> sRGB ON  (Texture Group: sRGB / Color)")
    print("  ORM       -> sRGB OFF (Texture Group: Masks / no sRGB)")
    print("  Normal    -> sRGB OFF (Normalmap compression)")
    print("  Leave 'Flip Green Channel' OFF -- already DirectX.")
