# Synopsis - NUGA-CEL! Nurture Garment Celebration

Tokyo 23 (トーキョー２３) is a chaotic city of 23 warring wards, each ruled by a Master. The player is the Master of Minato Ward and its Red Lance Army, a near-penniless force of girls who fight in magic costumes. Clothes are their armour and their power, and they burst off when they take too much damage. With the strategist Selena and the talking cat Kurette, the Master sets out to unify the wards and to collect the three pieces of the Fragmented Apocrypha (『欠落たる異聞書』), said to make whoever solves them ruler of the world.

The tone is slapstick. Characters know they are in a game: "service episode", "my route", "second playthrough", "which would be copyright trouble". The war plot turns serious in short bursts (Ota, Chiyoda, Lost Village), then drops back into comedy. The late twist: Kurette serves the demon king Zambi, who is sealed inside the Master himself.

Spellings below are proposals; `glossary.md` wins once an entry exists. Notes and alternatives: `work/story/names.tsv`.

## Who is who

**Minato Ward, Red Lance Army (レッドランス)**
- **Master (マスター)**: the player, Master (区長) of Minato. Name typed by the player (`#Swap[0]`). Male (064 この男), never speaks except through choices. Everyone in Minato says "Master"; Ruu/Rule says "Master of Minato" (ミナトのマスター). REVEAL (062): the demon king Zambi is sealed in his bloodline; he is the third piece of the Apocrypha. Hint: 013, his ancestor "defeated" the demon king.
- **Maya (マヤ)**, F, sword, near range. Earnest, polite, "normal", worries about being plain. Loves Minato Tower to a frightening degree (026, 029, 073). In love with the Master, always interrupted. Says Selena-san, Piyo-chan, Rule-san; bare Rayre, Murasaki, Kurette, Ann.
- **Rayre (レイア)**, F, spear, mid range. Tsundere, hot-tempered, the group's straight man. Former commander of Ota's Blue Sail (007). Bare names for everyone except Selena-san. Murasaki is her confidante; Piyo is her tormentor.
- **Piyo (ピヨ)**, F, hammer, mid range. Childlike, always hungry, lives for Piyoko Manju. Calls herself Piyo. Puts -chan on every girl (Kurette usually bare). Best friend of Ruu.
- **Selena (セレナ)**, F, staff, long range. Army strategist, calm, polite, elegant, frightening when she smiles. Hopeless at knitting and sewing and does not know it (084). Raised with Lamyu, not related by blood (012). Early on says Kurette-san, later bare Kurette; -san to outsiders; Piyo-chan; bare Maya, Rayre, Murasaki.
- **Murasaki Shigure (ムラサキ・シグレ)**, F, staff, long range. Frail, soft-spoken, coughs, trips over nothing; quietly sharp and teasing. Friend of Chiyo. REVEAL (091): not dying at all. She has "klutz syndrome" and swallows spit the wrong way.
- **Kurette (クレット)**, F, talking, flying cat; the Master's aide and tutorial voice. Bossy, vain, wasteful with money, jealous of anyone near the Master. Cat slips (にゃ). Bare names for all. REVEAL (036/041/046/051/056/061): claims to be Zambi. REVEAL (062): only his stand-in; she is his loyal servant. REVEAL (064): his fiancee. Human form exists (212; sd_01 calls it 人型クレット).

**Shibuya Ward, White Tail (ホワイトテール)**
- **Cats Ruu (キャッツ・ルゥ)**, F, Master of Shibuya. Proud young lady (ですわ), mangles every proverb, soft-hearted. Best friend of Piyo (bare "Piyo"). Ally from 006.
- **Mutel Rule (ミューテル・ルール)**, F, "magical girl", hammer: Ruu in a disguise that fools nobody but herself (014, 015). NOT a reveal to the reader: everyone knows, she keeps denying it. Speaker tag ルール when disguised, ルゥ when not. She "confesses" in 057.

**Ota Ward, Blue Sail (ブルーセイル)**
- **Riel (リール), full name Rielray Pheles (リールレイ・フェレス)**, F, Master of Ota, magimedicine expert. Cold, masculine speech, pursues peace by force. Rayre's former superior. Reconciles in 011, saves Chiyo in 020, medic from then on.

**Toshima Ward, Green Seeds (グリーンシーズ)**
- **Lamyu Belias (ラミュウ・ベリアス)**, F, Master of Toshima, schemer. Smoky older-sister swagger, possessive love for Selena, who calls her Onee-sama. Flees in 014, uses Chiyoda in 020, joins the Zambi Army in 030, comes back mutated in 049 (Selena route only) and holds off the Zambi soldiers so that Selena can escape.

**Chiyoda Ward, Orange Nail (オレンジネイル)**
- **Chiyo Nagase (流瀬千代)**, F, gentle girl who loves smiles. Murasaki's friend, says Murasaki-san. REVEAL (020): Master of Chiyoda, one body with the magiscience monster labelled マスター in 019-020. Survives.

**Shinjuku Ward, Purple Mace (パープルメイス)**
- **Wel (ウェル), full name Weldy (ウェルディ)**, F, airheaded and polite Master of Shinjuku. REVEAL (031): a robot; blows herself up.
- **Palette (パレット)**, F, "staff officer of the Pocket Knights". Bubbly, mocking villain, flat-chested and furious about it (016). REVEAL (014 end): works for Zambi. She nearly says it in 011 (ザ…っおっとっと).

**Others**
- **Ann (アン), full name Anglet (アングレット)**, F, lone agent, once of Red Lance. Terse and cool. Hunts the truth of the Apocrypha. REVEAL (062): she left in order to stop Zambi's return.
- **Zambi (ザンビ), full name Zambi Zamba**, demon king who wants "Chaos Culture". Kurette says in 062 that she was his stand-in (影武者) until then.
- **Narrator (ナレーション)**, an agency hire who is bullied by Kurette in 001.
- **Shopkeeper (店員)**, F, the Red Spear shop (赤槍). **Soldiers (兵士)**, clipped military politeness, -sama for their own Master.

## Prologue: Minato takes the field
scripts: event_001.json event_002.json event_003.json
- 001: Kurette interrupts the solemn Narrator: this is not a serious game, there are no handsome men in it, and no, it is not an eroge. The Narrator worries about the fee. Then the real opening: 23 wards at war, the legend of the Fragmented Apocrypha.
- Selena and Kurette announce the first offensive. Choices that refuse just loop back ("you're joking, right?"). Shibuya is the suggested target.
- Introductions: Maya's vow, Rayre denying that she wants encouragement while choking Piyo unconscious, Murasaki begging to fight and then tripping.
- 001 end: two ??? voices watch Minato and say "the king" need not be told yet. Do not identify them.
- 002: tutorial battle. Winning makes Kurette suspect a "second playthrough" (callback 212). Losing reveals the costumes cost 10,000G EACH from the ward treasury; Selena drags Kurette off to "a good job" for her fine fur. Callbacks: 006, 085, 087, 204.
- 002 second half: long battle tutorial in Kurette's voice (narration box).
- 003: shopping at the Red Spear; Piyo runs off for Piyoko Manju Z.

## Shibuya: Ruu and White Tail
scripts: event_004.json event_005.json event_006.json
- 004: flashback. Ruu tells Piyo they are enemies now; Piyo only hears "you're a Master, cool!". Before battle Ruu says 飛んで日にいる夏みかん, the first of her mangled proverbs (more in 057, 094, 112, 113).
- 005: Maya sees Piyo with a book and treats it as a medical emergency (callback 010).
- 006: Ruu will not surrender. Piyo explains that Shibuya was starving, and asks the Master to share food. Shibuya becomes an ally, not a conquest: "allied ward" matters later (092, 093).
- The party teases Kurette about 10,000G again. A soldier approaches Selena privately (setup for 014).

## Ota: Riel and Blue Sail
scripts: event_007.json event_008.json event_009.json event_010.json event_011.json
- 007: Ota claims to fight for peace. Rayre asks to command, and tells Murasaki that Riel studies the dark arts (邪法) through human experiments. Pun: 越えるべき存在 heard by Piyo as 肥えるべき (fat). "Piyo-level brain" is an insult to Piyo; cut to Piyo sneezing.
- 008: Palette supplies Riel with dark power on "that person's" orders. Ann offers Riel news of the Apocrypha.
- 010: Piyo summarises the fairy tale "The Goddess and the Demon King" in five lines (quiet foreshadowing).
- 011: Riel takes a drug, loses, and admits she traded soldiers to Shinjuku for a piece of the Apocrypha. Palette appears and is beaten off. Riel hands over the first piece and returns to medicine. Piyo's 急がばネコも棒に当たる.
- Selena murmurs about the "ideal nation"; Ann watches.

## Toshima: Lamyu and the false betrayal
scripts: event_012.json event_013.json event_014.json
- 012: the book will not open. Selena proposes a sneak attack and says deception is a tactic, "remember that" (quoted word for word in 014_00BFA0; keep both identical). Murasaki reveals that Selena and Lamyu are sisters by upbringing. Piyo bursts in: Ruu took her bikini bottoms (payoff 014: Rule trips and is wearing them).
- 013: why Bunkyo is empty: the old war with the demons, the Lost Village, the Master's ancestor. Kurette corrects "defeated" to "sealed" (foreshadowing).
- 014: ambush. Selena seems to betray them. Prison: Piyo quotes Kamen Rider Blade, magical girl Rule arrives, botches her spell twice and hammers at the lock. Kurette explains swimsuits-not-underwear as "grown-up reasons".
- Lamyu threatens to blow up Minato Tower; Selena turns the sword on her. Ann has the second piece, a gem. The meeting from 006 is shown in full.
- Lamyu flees. Palette reports to Zambi (first appearance).

## Interlude: Rule joins, the beach, Chiyo
scripts: event_015.json event_016.json event_017.json event_018.json
- 015: Rule signs on. "Both names even start with 'Ru'." Kurette has been wandering off lately (foreshadowing).
- 016: beach. Piyo calls it the service episode. Talk about figures and crushes. Murasaki and Chiyo collide and become friends; Piyo narrates it as girls' romance.
- 016: Palette arrives, is told she is flat, cries, accepts it, then snaps. "Flat power" and "flat alien" (ぺたんこ星人) return in 065. Keep this as silly insult comedy, no racier than the lines.
- 017-018: Murasaki and Chiyo swap mail and laugh about Minato life. Chiyo: "maybe such a ward should unify the world" (setup for 020).

## Chiyoda: Orange Nail and the monster
scripts: event_019.json event_020.json
- 019: target Chiyoda, about which nothing is known. Murasaki gets a mail that shocks her. Lamyu has taken over the ward's magiscience and commands a "Master" that is a monster.
- 020: the monster and Chiyo are one being. Chiyo's farewell mail is read out. She throws herself in to stop it; Lamyu calls her a test subject; Murasaki's only real rage (許さない). Play this straight.
- Lamyu escapes again. Riel arrives and saves Chiyo with magimedicine: "being thanked feels good".

## Shinjuku: Purple Mace and the shelling of Minato Tower
scripts: event_021.json event_022.json event_023.json event_024.json event_025.json event_026.json event_027.json event_028.json event_029.json event_030.json event_031.json
- 021: Palette whispers もにょもにょ and Wel complains that she only said "mumble mumble".
- 022: Wel and Palette walk in by the front door and steal both pieces. 023: Wel sincerely worries about "becoming a thief". 024: Selena deduces another mastermind.
- 025-027: the Tocho building shells Minato Tower on a countdown. Maya falls apart; Rayre explains the tower lamps and ornaments. 027 is the game over.
- 028-029: Shinjuku falls. Maya, not Selena, runs the interrogation, and only about the tower.
- 030: Ann learns the truth, then is attacked by Lamyu, now with the Zambi Army.
- 031: Piyo plays the thug interrogator (manga quote). Selena names the Zambi Army. Wel, revealed as a machine, self-destructs with a countdown she skips through while talking.

## Maya route and ending
scripts: event_032.json event_033.json event_034.json event_035.json event_036.json event_066.json event_196.json
- ALTERNATIVE ROUTE, one of six (032-061); each opens with its heroine shielding the Master from the explosion. The ending 066 plays after the finale (062, 065).
- Shared across all six routes, so the English must be IDENTICAL wherever the Japanese is: Palette and Zambi over the ruins, waking at Shibuya with Ruu, Chiyo and Riel, "the Zambi Army is attacking", Kurette's "Lost Village" advice, Ann's arrival, Kurette's "Silent earth, silent wind" speech. Only the name of the missing heroine and who reacts change. The six routes also share choices (Pretend to sleep / Wake up).
- 032: alone with the Master, Maya thanks him and asks if there is a woman he likes. 034: Kurette leads them to the Lost Village. 036: Kurette reveals herself and has all the Apocrypha.
- 066: married, morning in bed. Everyone barges in and she hides under the futon. 196 repeats 066 without the save prompts; copy the text.

## Rayre route and ending
scripts: event_037.json event_038.json event_039.json event_040.json event_041.json event_067.json event_197.json
- ALTERNATIVE ROUTE. Same skeleton as the Maya route.
- 037: Rayre blames her shouting on the Master oversleeping, offers and withdraws her hand, and admits how lost she felt when she joined Minato. Hears her friends out in one line each.
- 067: as a wife she lectures the Master about mixing public and private, gives in "just a little", and shouts that she loves him. 197 repeats 067.

## Piyo route and ending
scripts: event_042.json event_043.json event_044.json event_045.json event_046.json event_068.json event_198.json
- ALTERNATIVE ROUTE. Same skeleton.
- 042: Piyo treats wounds with spit (ツバつけてあげる), starts the Dragon Quest corpse line, then turns unusually serious: she hates fighting and hoped to be friends with Wel. 046: she thinks Kurette is playing demon king.
- 068: the innocent ending. Piyo tries a "ladylike" line that Ruu taught her, says she is growing and studying, wants to become a fine lady so that the Master will go on playing with her, and runs off for a new manju flavour. No romance beyond a childlike crush; keep it chaste. 198 repeats 068.

## Selena route and ending
scripts: event_047.json event_048.json event_049.json event_050.json event_051.json event_069.json event_199.json
- ALTERNATIVE ROUTE. Same skeleton, but 049 is unique.
- 047: Selena checks his pulse, apologises over and over, reasons out survival steps.
- 049: Lamyu, mutated and half mad, smells her sister. Beaten, she comes to her senses, says she hates Selena so that she will leave, and holds the road alone. Play straight.
- 069: queen of the unified state of Minato. Allows herself one hug, then reads the day's schedule, including lovey-dovey time. Last line to Onee-sama. 199 repeats 069.

## Murasaki route and ending
scripts: event_052.json event_053.json event_054.json event_055.json event_056.json event_070.json event_200.json
- ALTERNATIVE ROUTE. Same skeleton.
- 052: she lets slip that the others are noisy and begs him to keep it secret; trips; thanks him for letting her fight (001) because it led her to Chiyo.
- 070: floating half asleep, she wakes up leaning on the Master, is mortified at having dozed off "partway", and resolves to try her best now. What they were doing is never said; keep it exactly that vague. 200 repeats 070.

## Rule route and ending
scripts: event_057.json event_058.json event_059.json event_060.json event_061.json event_071.json event_201.json
- ALTERNATIVE ROUTE. Same skeleton, with Selena in Ruu's part as the one awake in Shibuya.
- 057: 早起きは３Ｇの毒. Rule suspects the Master's intentions, is offended when he has none, and solemnly confesses that she is Cats Ruu (choice: Surprised / Already knew). The others call her Ruu throughout.
- 071 (tag ルゥ): married, she bats Piyo's ball a hundred million light years to be alone. Piyo returns with a sewer splash ball and it becomes a war. 201 repeats 071.

## Finale: the Zambi revelation and the three outcomes
scripts: event_062.json event_063.json event_064.json event_065.json event_202.json event_203.json
- 062: Kurette's quiz show. She is not Zambi; the Master is. Ann explains the Transference Seal: reader, book and gem together undo it. Choice: break the seal (063 or 064, apparently by winning or losing the battle that follows) or not (065).
- 063 (menu name 弱肉強食ED): the seal is broken and the Master rules. Kurette gets her long-awaited cuddle, Palette objects, and they settle it with a 500-year contest over who can raise more healthy humans.
- 064 (menu name バッドED): the freed Master is beaten. Selena goes to strike; Kurette takes the blow and dies beside him. Ann names her "the demon king's fiancee". No jokes.
- 065: the seal is refused, Kurette is defeated, Palette flees the "flat alien" hunter, everyone goes home. Leads to a heroine ending (066-071).
- 202 and 203 repeat 063 and 064 without the save prompts. The clear-data prompts are the same in 063, 064 and 066-071: translate once and copy.

## Maya side events
scripts: event_072.json event_073.json event_074.json event_075.json event_096.json event_097.json event_098.json
- Optional heart events, any time in the war. Running gag: she is interrupted just before confessing.
- 072: buying a vase that Piyo broke; Kurette walks in. 073: cleaning, with named tower ornaments (ミナトタワー君１号, ４９号); Rayre walks in looking for her broom.
- 074: lunch with a mandragora love potion she did not mean to add; Piyo eats it and raves in Gundam quotes. Kurette is unaffected.
- 075: Rule advises "settle it in the forest"; the others think it is suicide and drag her home. Comedy of misunderstanding, keep the word light.
- 096-098: weekend visits, one or two lines each.

## Rayre side events
scripts: event_076.json event_077.json event_078.json event_079.json event_099.json event_100.json event_101.json
- 076: wins a pair ticket to Minato Dreamland in the Red Spear lottery, cannot ask, gives it to Piyo. 077: Selena slips her cinema tickets; she fails again.
- 078: Murasaki cheers her up by imitating a tsundere. Rayre manages a thank-you. Refers to the Ota battle.
- 079: Murasaki and Selena arrange a festival date. Piyo ruins the confession, then she shouts it anyway.
- 099-101: weekend visits.

## Piyo side events
scripts: event_080.json event_081.json event_082.json event_083.json event_102.json event_103.json event_104.json
- 080: detective Selena accuses Piyo of eating her manju; one footprint. Culprit: Kurette, who flies.
- 081: the friends feed Piyo and then want to eat her, sauce and all. A cannibal nightmare played as horror parody, nothing else.
- 082: Ruu wins the Master for a day (as a bag carrier). Murasaki talks about marriage and alliances; Piyo panics. Movie and manga training jokes (Rocky, The Karate Kid, JoJo).
- 083: Piyo collapses from eating "only" three meals a day. "This is my route now!" Rule hears a rumour about her own marriage and must deny being Ruu.
- 102-104: weekend visits.

## Selena side events
scripts: event_084.json event_085.json event_086.json event_087.json event_105.json event_106.json event_107.json
- 084: she knits something. It is a scarf. Murasaki comments in horror. The three choices are three wrong ways to wear it.
- 085: ward politics, then a small request: the Master's back to lean on. Kurette's fur has grown back quickly (002).
- 086: overworked after Toshima lost its Master, she faints; memories of Lamyu nursing her. Piyo's choco-durian-tomato manju fells the others.
- 087: Kurette stands guard; the shamisen association calls for her (shamisen are made of cat skin). Selena flirts with a line from a novel, then panics alone. Rayre was in the room.
- 105-107: weekend visits.

## Murasaki side events
scripts: event_088.json event_089.json event_090.json event_091.json event_108.json event_109.json event_110.json
- Titles are four-character idioms. The story builds a false tragedy, so translate 088-090 straight and let 091 break it.
- 088: sick visit, tea, nosebleed. 089: she keeps falling; Selena fears blindness. Being fed by the Master embarrasses her.
- 090: teased about it, she is about to explain herself, collapses; "let her live as usual to the end".
- 091: the report is read out: klutz syndrome (ドジっ子症候群), "extremely moe". Rayre chases her.
- 108-110: weekend visits.

## Rule side events
scripts: event_092.json event_093.json event_094.json event_095.json event_111.json event_112.json event_113.json
- 092: unrest in Shibuya over independence. She arrives as Ruu, sounds like a real Master, then loses her temper.
- 093: a soldier finds her with the Ruu dress in hand. Rumour: the Master of Minato has seduced her. She invents "coexistence" on the spot.
- 094: lunch in Minato, stolen manju, and why does she want to stay? 君子危きに豹変す.
- 095: Maya gasps out half words; Rule hears "attacked" (襲われ) where Maya means "shared" (おすそわけ) ice cream. The mishearing needs an English equivalent across 095_002884 to 095_003F74. She admits to herself that she loves him.
- 111-113: weekend visits, with two more mangled proverbs.

## Tutorials, dungeon finds, traps and idle scenes
scripts: event_114.json event_120.json event_126.json event_131.json event_136.json event_141.json event_146.json event_149.json event_150.json event_154.json event_158.json event_162.json event_166.json event_170.json event_174.json event_178.json event_182.json event_186.json event_190.json event_194.json event_195.json event_204.json event_205.json event_206.json event_207.json event_208.json event_209.json event_210.json event_211.json event_212.json
- 114-190: item found, trap sprung, nothing here. One line per heroine in her own voice; the system lines under them are shared.
- 194-195: if the player idles, Palette starts a countdown and talks to the player ("get on with the game"); her subordinate wonders who she is speaking to.
- 204: Kurette, back from her punishment in 002, explains the main menu and dungeons. 205: crafting tutorial, polite voice.
- 206-211: each heroine finds a better weapon, or a friend finds it for her. Puns: いやされない杖 against いやしの杖, 祝い杖 against 呪い杖.
- 212: Kurette returns in human form to avenge the tutorial beating (002), loses, and is taken away by Selena again.

## Debug costume viewer
scripts: event_213.json
- Developer menu that shows every costume and facial expression; not part of the story. Lists of costume names with LV1-LV3 and expression names (真顔, 笑い, 驚き...), repeated for each heroine.
- Costume families must match `sd_01.json`: shrine maiden, armour, ninja, yukata, school swimsuit, dress shirt, sailor uniform, nurse, maid, military, bondage, cowboy, dress, hero, monster.

## System tables and menus
scripts: minku_*.json sd_*.json elf.json keyboard.json
- `sd_00` characters, `sd_01` costumes, `sd_02` armies, `sd_03` traits, `sd_04` items, `sd_05` weapons, `sd_06` effects, `sd_07` wards, `sd_08` buildings, `sd_09` and `sd_12` random soldier names, `sd_10` dungeons, `sd_11` battle skills, `sd_13` event titles, `sd_14` shop news, `sd_19` heroine names.
- `sd_18` is voiced help text: each block of menu help is spoken by Maya, Rayre, Piyo, Selena, Murasaki and Rule in that order, so use the voice table. It has a second, gloomier set for the time when the Master is missing, where the shop is the White Spear (白槍) instead of the Red Spear. It also holds the shop and clinic staff's lines and the sewing comments: Maya stitches towers, Piyo makes three sleeves, Selena is terrible at it without noticing (084), Murasaki pricks her finger.
- Costume and item descriptions carry jokes (red is three times faster; "it does not have a horn"). Keep them.
- `elf.json` mixes real menus and memory card messages with debug strings. `minku_*` are mostly script names and debug menus.
