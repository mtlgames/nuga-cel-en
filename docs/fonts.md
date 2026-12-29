# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|

| `tools/insert.py` PUNCT | Original project bitmaps | Repository licence | Yes | 13 missing ASCII symbols | Five by seven bit patterns expanded and outlined in HalfFont cells 62–74 |

The remaining glyphs come from the player's verified disc. The build modifies the existing palette-indexed HalfFont in memory. No external font file or extracted font sheet is distributed. See [engine measurements](re/marker.md).
