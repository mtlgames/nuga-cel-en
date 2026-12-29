# Translator brief - NUGA-CEL! Nurture Garment Celebration (PS2, 2009)

You translate part of the Japanese script into English for a fan patch. The game is a CERO C slapstick strategy RPG: an army of girls conquers the 23 wards of "Tokyo 23" in costumes that give them power, and everyone knows they are in a video game. The player is the silent "Master" (male).
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md`, rulings at its top).
3. `docs/synopsis.md` - plot, routes, who is who and the late reveals. Read "Who is who" and the chapters your events belong to (ids are `event_NNN_...`). Don't give a reveal away early.
4. `docs/phrases.tsv` - agreed English for puns, parodies and running gags. Grep it for the Japanese of your batch.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. Lines are in story order: use neighbours for context. The speaker is a hint taken from portrait slots and can be wrong around choices and interruptions; judge by the voice.
Lines repeated word for word elsewhere by the same speaker are listed only once and copied by the tool, so a gap in the ids is normal. `work/story/NNN.txt` has event NNN whole.
`limit` is about how many letters fit: `3x38` = 3 rows of 38, `23` = one row. The checker measures real pixels.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII, plus `♪` and `★` where the Japanese has them. Straight quotes, `...`, `--`.
- **Write each box as flowing text on one line, no line breaks:** `#n` in the Japanese is only its line wrap, and the build wraps the English. Write `#n` yourself only where a break must fall (two separate statements in a message or list, a title over a line).
- Copy every other code exactly (`#Kn[1,9999]`, `#Color[3]..#Color[0]`, `#Speed[4.0]`, `#Scale[1.0]`, `%s`, `%d`), in the same order and place in the sentence.
- Never write a bare `#`. No single-character strings outside dialogue.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id ID`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the joke still lands (no translator notes).
- It should read like a funny English script, not like subtitles: contractions, natural word order, comic timing. If a box reads "I will do my best", ask what this girl would really say.
- Keep the speaker audible. Register markers carry voice and must turn into English devices from the voice table, not vanish. A line any speaker could have said is a mistake.
- Innuendo stays exactly as mild as in the Japanese, never racier. Piyo and Palette read as childlike: keep their lines innocent or plain silly.
- Names and terms exactly as in the glossary. Never abbreviate to fit. If a line can't fit without losing meaning, keep the meaning, get as close as you can and report `LONG: id`.
- Honorifics are kept with a hyphen (Selena-san, Maya-chan); a bare name stays bare.
- Before a `%s` or `#Swap[..]` name: no a/an, no suffix glued on; the name is replaced at run time.
- Menus and system messages: short, standard console wording, Title Case for menu items and names, sentence case for messages. Descriptions keep their jokes.
- Name tables (`OriginRandName`, `OriginChara`: at most 10 letters; `OriginHeroRandomName`: at most 6): given names in Hepburn or the obvious Western spelling; keep the joke of a joke name.
- Item, monster, building and skill names: a natural, evocative English name rather than a transliteration, unless it is a proper name. Colour or size series use one pattern for the whole series. Many are spoofs of real shops, places or anime: keep the spoof recognisable.

## Consistency
Never edit `glossary.md`, `script/` or `tools/`. For a recurring name or term not in the glossary, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
