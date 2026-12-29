"""ART2 textures: find every copy on the disc, dump them as PNG, put redrawn ones back.

    python -X utf8 tools/art2.py dump       work/gfx/jp/<key>.png and .art2, work/gfx/index.tsv

A key is <archive>_<member>[_<subfile>]_<name>. Textures that are equal byte for byte share the first one's key, and
`apply` writes the English into all of them. Size, depth and palette of the original stay, so every edit is in place.
"""
import hashlib
import re
import sys
from pathlib import Path
from struct import unpack_from

import numpy as np
from PIL import Image

import writes
from stcm import require, subfiles
from uni import ENTRY, HEADER_SIZE, SECTOR

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT/'work/re/tree/files/union'
JP = ROOT/'work/gfx/jp'
INDEX = ROOT/'work/gfx/index.tsv'
# UNI file -> members holding interface art, and pictures, battle stages and sound effects with lettering.
# The rest of CG, all of CG_STAND and DOT is character art without text.
ARCHIVES = {
    '01_minku.uni': None,
    '06_taka.uni': set(range(10, 25)),
    '07_fuzzy.uni': None,
    'memory.uni': None,
    'cg.uni': (set(range(3601, 3629)) | set(range(3917, 3941))
               | {3203, 3301, 3308, 3314, 3315, 3319, 3324, 3329, 3340}),
    '04_model.uni': {1, 4, 5, 7, 8, 9, 13},
    '11effect.uni': None,
}


def size_of(data, p):
    bpp, w, h = unpack_from('<3I', data, p+4)
    require(bpp in (4, 8), f'bpp {bpp}')
    return 32 + w*h*bpp//8 + (64 if bpp == 4 else 1024)


def textures(data):
    """(offset, size, subfile number or None) of each ART2 in a member."""
    if data[:4] == b'ART2':
        yield 0, size_of(data, 0), None
        return
    listed = [(offset, n) for n, (offset, _) in enumerate(subfiles(data)) if data[offset:offset+4] == b'ART2']
    if not listed:      # models and effects: textures lie between other data
        listed = [(m.start(), n) for n, m in enumerate(re.finditer(b'ART2', data))]
    for offset, n in listed:
        yield offset, size_of(data, offset), n


def members(source, wanted):
    """(member, file offset, data) of the wanted members only."""
    source.seek(0)
    header = source.read(HEADER_SIZE)
    position = HEADER_SIZE
    for at in range(0, HEADER_SIZE, ENTRY.size):
        member, sectors = ENTRY.unpack_from(header, at)
        if not sectors:
            return
        if wanted is None or member in wanted:
            source.seek(position)
            yield member, position, source.read(sectors*SECTOR)
        position += sectors*SECTOR


def swap(clut):
    """8bpp palettes are stored in CSM1 order."""
    if len(clut) == 16:
        return clut
    out = clut.copy()
    for block in range(0, 256, 32):
        out[block+8:block+16], out[block+16:block+24] = clut[block+16:block+24], clut[block+8:block+16]
    return out


def decode(blob):
    """(index array h x w, palette n x 4 with alpha 0..255)."""
    bpp, w, h = unpack_from('<3I', blob, 4)
    n = w*h*bpp//8
    raw = np.frombuffer(blob, np.uint8, n, 32)
    if bpp == 4:
        raw = np.stack([raw & 15, raw >> 4], 1).reshape(-1)
    clut = swap(np.frombuffer(blob, np.uint8, 64 if bpp == 4 else 1024, 32+n).reshape(-1, 4)).astype(np.int32)
    clut[:, 3] = np.minimum(255, (clut[:, 3]*255 + 64)//128)
    return raw.reshape(h, w), clut


def rgba(blob):
    index, clut = decode(blob)
    return clut[index].astype(np.uint8)


def premultiplied(colors):
    c = colors.astype(np.float32)
    a = c[:, 3:]/255
    return np.concatenate([c[:, :3]*a, c[:, 3:]*1.5], 1)


def encode(blob, image):
    """The texture with `image` (RGBA array) in its own palette; unchanged pixels keep their index. (bytes, error)"""
    index, clut = decode(blob)
    old = clut[index].astype(np.uint8)
    require(image.shape == old.shape, f'size {image.shape} is not {old.shape}')
    changed = (image != old).any(2) & ~((image[..., 3] == 0) & (old[..., 3] == 0))
    out = index.copy()
    worst = 0.0
    if changed.any():
        pixels, back = np.unique(image[changed], axis=0, return_inverse=True)
        want, have = premultiplied(pixels), premultiplied(clut)
        best = np.empty(len(pixels), np.uint8)
        for i in range(0, len(pixels), 4096):
            d = ((want[i:i+4096, None] - have[None])**2).sum(2)
            best[i:i+4096] = d.argmin(1)
            worst = max(worst, float(np.sqrt(d.min(1)).max()))
        out[changed] = best[back.reshape(-1)]
    raw = out.reshape(-1)
    if len(clut) == 16:
        raw = raw[::2] | raw[1::2] << 4
    data = bytearray(blob)
    data[32:32+len(raw)] = raw.tobytes()
    return bytes(data), worst


def digest(blob):
    return hashlib.sha1(blob[:16] + blob[32:]).hexdigest()


def dump(folder=TREE):
    JP.mkdir(parents=True, exist_ok=True)
    seen = {}
    for name, wanted in ARCHIVES.items():
        with (folder/name).open('rb') as source:
            for member, _, data in members(source, wanted):
                for offset, size, sub in textures(data):
                    blob = data[offset:offset+size]
                    place = f"{name[:-4]}:{member}" + ('' if sub is None else f'.{sub}')
                    d = digest(blob)
                    if d in seen:
                        seen[d][-1].append(place)
                        continue
                    title = blob[16:32].split(b'\0')[0].decode('cp932', 'replace')
                    key = '_'.join(filter(None, [
                        re.sub(r'^\d\d_', '', name[:-4]), str(member), '' if sub is None else str(100+sub),
                        re.sub(r'[^A-Za-z0-9]+', '', title)]))
                    bpp, w, h = unpack_from('<3I', blob, 4)
                    seen[d] = [key, title, bpp, w, h, [place]]
                    (JP/f'{key}.art2').write_bytes(blob)
                    Image.fromarray(rgba(blob)).save(JP/f'{key}.png')
    require(len({v[0] for v in seen.values()}) == len(seen), 'duplicate key')
    INDEX.write_text(''.join('\t'.join(map(str, [k, d, t, b, w, h, ' '.join(p)])) + '\n'
                             for d, (k, t, b, w, h, p) in seen.items()), encoding='utf8')
    print(f'{len(seen)} textures in {JP}', flush=True)


def apply(folder, blobs):
    """Write {key: new ART2 bytes} over every copy in an unpacked UNION folder. Returns the number of copies."""
    keys = {row[1]: row[0] for row in (r.split('\t') for r in INDEX.read_text(encoding='utf8').splitlines())}
    require(set(blobs) <= set(keys.values()), f'unknown textures {set(blobs) - set(keys.values())}')
    used, count = set(), 0
    for name, wanted in ARCHIVES.items():
        with (folder/name).open('r+b') as archive:
            for member, start, data in members(archive, wanted):
                for offset, size, _ in textures(data):
                    key = keys.get(digest(data[offset:offset+size]))
                    if key in blobs:
                        require(len(blobs[key]) == size, f'{key} changed size')
                        with writes.to(f'union/{name.lower()}#{member}'):
                            writes.record(offset, data[offset:offset+size], blobs[key])
                        archive.seek(start+offset)
                        archive.write(blobs[key])
                        used.add(key)
                        count += 1
    require(used == set(blobs), f'not on the disc: {set(blobs) - used}')
    return count


if __name__ == '__main__':
    if sys.argv[1:] != ['dump']:
        sys.exit(__doc__)
    dump()
