"""Frame-aligned signal probe.

Seeking to total//2 is NOT frame aligned, which desynchronises 24-bit sample
packing and produces garbage at full scale. Every read here seeks to
data_off + frame_index * frame_bytes.
"""
import struct, numpy as np, os, sys


def probe(p, label, nframes=120000):
    if not os.path.exists(p):
        return dict(label=label, status="MISSING")
    size = os.path.getsize(p)
    with open(p, "rb") as f:
        head = f.read(200000)
        i, off, sz, ba, bits, ch, sr = 12, None, None, 1, 0, 0, 0
        while i < len(head) - 8:
            cid = head[i:i + 4]
            csz = struct.unpack("<I", head[i + 4:i + 8])[0]
            if cid == b"fmt ":
                tag, c, s, br, bla, bp = struct.unpack("<HHIIHH", head[i + 8:i + 24])
                ch, sr, ba, bits = c, s, bla, bp
                if bp == 0:
                    bits = struct.unpack("<H", head[i + 34:i + 36])[0]
            if cid == b"data":
                off, sz = i + 8, csz
                break
            i += 8 + csz + (csz & 1)
    bps = bits // 8
    fbytes = ch * bps
    total_frames = (size - off) // fbytes
    start = max(0, total_frames // 2)
    with open(p, "rb") as f:
        f.seek(off + start * fbytes)
        raw = f.read(nframes * fbytes)
    if bits == 16:
        a = np.frombuffer(raw, "<i2").reshape(-1, ch).astype(np.float64) / 32768.0
    elif bits == 24:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3 * ch).astype(np.int32)
        v = b[:, 0::3] | (b[:, 1::3] << 8) | (b[:, 2::3] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        a = v.reshape(-1, ch).astype(np.float64) / 8388608.0
    else:
        raise ValueError(bits)
    pk = float(np.abs(a).max())
    rms = float(np.sqrt((a.astype(np.float64) ** 2).mean()))
    return dict(label=label, ch=ch, bits=bits, sr=sr, size=size,
                total_frames=total_frames, peak=pk, rms=rms,
                peak_db=20 * np.log10(max(pk, 1e-12)),
                rms_db=20 * np.log10(max(rms, 1e-12)),
                status=("SILENT" if pk < 1e-6 else "signal"))


if __name__ == "__main__":
    targets = [
        (r"E:\GNight\Audio\Rendered\A8_resplit\A8_16bit\A8_MUSIC_5_1_48k_16b.wav", "A8 MUSIC 5.1 16b"),
        (r"E:\GNight\Audio\Rendered\A8_resplit\A8_16bit\A8_SFX_B1_5_1_48k_16b.wav", "A8 SFX_B1 5.1 16b"),
        (r"E:\GNight\Audio\Rendered\A8_resplit\A8_16bit\A8_SFX_B2_5_1_48k_16b.wav", "A8 SFX_B2 5.1 16b"),
        (r"E:\GNight\Audio\Rendered\A6_24bit\GN_MUSIC_MASTER_ARCHIVE_12CH_48k_24b.wav", "A6 MUSIC 12ch 24b (baseline)"),
        (r"E:\GNight\Audio\Rendered\A6_24bit\GN_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b.wav", "A6 SFX_B1 12ch 24b (baseline)"),
    ]
    for p, lab in targets:
        r = probe(p, lab)
        if r["status"] == "MISSING":
            print("%-30s MISSING" % lab)
        else:
            print("%-30s ch=%2d %2db %6.1fs frames=%-9d peak=%7.2f rms=%7.2f  %s"
                  % (lab, r["ch"], r["bits"], r["total_frames"] / r["sr"],
                     r["total_frames"], r["peak_db"], r["rms_db"], r["status"]))
