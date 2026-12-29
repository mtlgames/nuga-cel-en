# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/Fredoka.ttf` | https://github.com/hafontia/Fredoka-One, variable font (weight 300–700, width 75–125) | SIL OFL 1.1 (`fonts/Fredoka-OFL.txt`) | Yes, as part of the redrawn textures | All English text (`tools/vwf.py`), every redrawn label (`tools/gfx.py`) and the movie text | Drawn into the game's 16×28 HalfFont cells with a halo; labels rendered at build time |
| `tools/insert.py` PUNCT | Original project bitmaps | Repository licence | Yes | 13 missing ASCII symbols | Five by seven bit patterns expanded and outlined in HalfFont cells 62–74 |

PUNCT is only used by the marker build. In the English build Fredoka replaces every one-byte letter; the Japanese two-byte glyphs come from the player's own disc. No font file is distributed. See [the proportional font](re/font.md).
