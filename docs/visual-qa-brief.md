# Visual-QA reviewer brief - NUGA-CEL! Nurture Garment Celebration (PS2)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything: no
edits to the repo, no git, no subagents.

## Judge
Look at every tile and read every line letter by letter. An `issue` is any of:
- Japanese still visible, as text or drawn into a label, sign or banner;
- text overflowing a box, clipped by a frame, running off screen, or crossing the heart, price or icon beside it;
- text off-centre where the box is centred: an option in its selection bar, a caption, a yes/no pair;
- garbage tiles, wrong or missing glyphs, stray pixels across letters, control codes shown as text (`#n`, `#Color`);
- broken line breaks: a word split mid-line, a one-word last line, words run together or a missing space;
- an empty box or bubble where text belongs, a name plate that doesn't match the character who speaks;
- a spelling or grammar mistake, or a line cut off in mid-sentence;
- text left over from the previous line or screen;
- a name that differs from the glossary.
A defect that repeats across tiles or sheets is an `issue` on every sheet it shows on. "Minor" or "looks systematic" is
never a reason for `ok`. Name the tile (row and column) and quote the text.

What the sheets are:
- `evNNN/lines_*`: story dialogue in order, two text boxes per row, cut from the screen (characters show from the waist
  down). A bubble with a tail, or a flat band across the screen, plus a gold name plate.
- `evNNN/frames_*`: whole screens with a choice, a caption, a tutorial or a fight.
- `view_*`: menu windows filled with the game's own strings one after another by a test script. The rest of such a
  screen (stats, the other panel, the highlighted row, what a price or number is) does NOT belong to the strings: judge
  only whether each string is whole, readable, inside its window and spelled right. Names of the test's lists can be
  notes for developers ("Dummy", "HP Recovery (Fixed)").
- `scene_*`, `flow_*`: whole screens of menus, battle and story flow.
- An image with two halves is EN on the left and the Japanese original on the right, for comparison.

Standing non-bugs, `ok`:
- anything the Japanese half shows too (layout, an empty list, a cursor over a row);
- the pink heart in or beside a bubble is the "press a button" sign: squeezed flat or missing while it spins;
- a character, bubble or screen in mid-fade or mid-slide; a bubble drawn over another character's body;
- a line that ends in "..." or "-" because the next box goes on, and a line that starts in lower case after it;
- "~", "♪", "★" and comic spellings (baaack, didja, Nya) are the characters' voices; Cats speak in "mutter";
- a line of dashes for an empty slot; "?" for things not found yet;
- red, green, blue or grey text: the game's own colours for changed stats, worn or unavailable things;
- names drawn vertically in the narrow strips of the battle and formation screens, one or two letters per row: the
  strips are a few pixels wide and hard to read at sheet scale, and some are cut by the card above them;
- captions in the flat band (tutorials, "Obtained ...", narration) sit about 20 pixels left of the middle: the script
  shifts them, the Japanese ones too. The lines of one caption start at the same x: a line that starts elsewhere IS an
  issue;
- `ev002/frames_*`: the test script jumps from line to line, so a tutorial caption can show over the schoolroom, with
  Kurette's "Nyaaaaaah!!" still in the bubble behind it;
- two lines the test script jumps to before the portrait changes, so the plate still names the speaker before (checked in
  the script: the game sets the right one): `ev001/lines_09` "I'm begging y--" (Murasaki, shown as Selena) and
  `ev022/lines_02` "One smoke screen." (Wel, shown as Palette);
- "会" (student council) on the armband of Maya's school costume: part of the painted character, which stays as it is;
- `ev213`: the choice window lies over the "???" name plate (a leftover test script, the same in Japanese);
- a red arrow of the tutorial that touches the last letter of the row it points at;
- white entries over a pale picture in `flow_debug_*`: the developers' own menu, no player sees it;
- pictures and signs in the scenery that run off the screen or behind the frame: half a word at the edge, "Somewhere"
  over two rows of a road sign, tiny street banners;
- the large faint lettering in the background of a menu ("Innate Skills" behind the text);
- the name entry: an empty cell between ABC and Kana, and pages with full-width digits, kana and kanji (kept on purpose);
- items and spoils that differ from the Japanese half: drops are random;
- lettering of several hits stacked over each other while a skill plays ("WHAMMMM", "ZAP", "GUSH");
- "SMASH", "BOOM" and other effect lettering at an angle or cut by the screen edge in a fight;
- the name cards painted into the opening movie stay Japanese with an English caption;
- the full-width digits of prices and stats; "G" for money;
- loose spoken grammar ("There's way too many", "You know what they say, it's..."), comma splices, stammering and short
  forms of names ("MinaDream") are how these characters talk, and match the Japanese; a real typo is still an issue;
- the same line twice in a row on an `evNNN` sheet: the test script plays some lines again;
- `flow_plates_*`, `flow_armies`, `flow_stage_*`, `flow_dungeon_*`, `flow_scenery_*`, `flow_tutorial_*`, `flow_result_*`,
  `flow_hit_*` and `flow_effect_*`: the test script swaps in one picture after the other (place names, armies, banners,
  backgrounds, tutorial pages). The picture need not match the rest of the screen or the fight. A tutorial page shown in
  place of a background may be cut at the edges and dimmed;
- `view_item_effects`: the texts are swapped into the skill window, which is one line shorter than the item window they
  belong to, so a third line ("& Attack Up") hangs below it. The real window (`flow_items_some`) has room for it;
- "1 Turns" and other counts in `flow_debug_*`: the developers' hidden menu glues any number to one fixed label;
- the red fretwork (square spirals) around the "Synthesis Workshop" sign is the sign's own ornament, not lettering;
- trap events (`ev146`, `ev149`, `ev150`, `ev154`, `ev158`, `ev162`, `ev166`): the second shot has no text, only the
  cursor; the Japanese game draws that message after its window has closed too;
- `view_map_help`: on every second tile the panel is closed and only its text is swapped in, straight onto the map;
- `view_names`, last sheets: names of effect types ("Costume Attack +/- (Upgrade Item)"), a developers' list no player's
  menu shows; the test puts them into the character list, which is narrower;
- `view_notices`: the test puts the longest name of the game in front of every message. Messages about money ("Gained",
  "Spent") have no name in the game, and a number or word alone on the second line ("restored") comes from that name;
- a greyed special move at the bottom of the battle's skill list ("★ Big Ol' Revolution"): not ready yet, pale on purpose;
- "Gaem Ovar" is a deliberate misspelling: the Japanese title is the joke spelling ガメオベラ;
- `flow_effect_*`: the tiles are small; the skill's name in the bar at the top ("Devoted Love Blade")
  is read at full size by the text check, and tiles that end above the command window cut it off;
- "Buy" and "Cancel" under the shop list stand a few pixels right of the middle of their bar; the Japanese labels do too;
- "Master..." alone on the last line of a tip is a line of its own in the Japanese;
- tutorial pages (`flow_tutorial_39NN`): the empty bubble is part of the picture, the script writes into it later; labels
  cut off by the wooden bar at the top or bottom are cut in the original too;
- company logos in the credits (`movie_0004`, `movie_0005`) and the armband 脱 in `movie_0003`, which has an English
  caption: painted pictures, left as they are by a ruling;
- fighters with 999 HP or Attack on `evNNN` sheets: the test script's cheat to win the fight;
- unreadable scribbles meant as decoration (tiny lines on departure boards, chalk doodles, runes on stones).

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
