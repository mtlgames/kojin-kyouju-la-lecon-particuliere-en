# Glossary - Kojin Kyouju: La Leçon Particulière

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`batches.py check` enforces every table row: where the JP term appears, one of the EN forms (split by `/`) must too.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Haruka-san, Haruka-chan). Name order: Western (given name first).
- Romanisation source: Hepburn without macrons (no official English names or earlier patch found).
- Credits: English.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.
- Content: the pupils are high-school students. Lines that sexualise them are not translated: a neutral line takes
  their place (docs/translator-brief.md, Content) and the id goes on the list in docs/content-flags.md.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?, ー/～ at a word's end -> a stretched word (Okaaay)
- Forms of address carry character: 先生 to the player is `Sensei`, Sae's センセ is `Teach`, Haruka's おにいちゃん is
  `Onii-chan`. A schoolteacher in general is `teacher`.
- Years, prices and counts in digits: 3200 yen, 6 o'clock, April 5.

## Characters
Readings from the Japanese Wikipedia article on the game.

| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 遥 | Haruka | | Haruka Hodaka, the player's cousin and first pupil, swimming club; calls him おにいちゃん | |
| ちひろ | Chihiro | | Chihiro Chiba, Haruka's best friend, track club, aims for law | |
| 菜々子 | Nanako | | Nanako Nishimura, tea ceremony club, works at the convenience store | |
| 有希 | Yuki | | Yuki Yamashiro (ゆうき), tomboy, boxing fan, shogi club, aikido dojo family | Yuuki |
| 麗美 | Remi | | Remi Ryuguji (れみ), rich, haughty, photography club | Reimi, Lemi |
| 沙絵 | Sae | | Sae Sumeragi, mischievous, rhythmic gymnastics club; calls him センセ | Saye |
| 沙耶 | Saya | | Saya Sumeragi, Sae's elder sister, university student | |
| 亘 | Wataru | | Wataru Ryuguji, Remi's younger brother | |
| 亜弓 | Ayumi | | Ayumi Onuki, a classmate and possible girlfriend, quiet | |
| 由美子 | Yumiko | | Yumiko Yoshimura, a classmate and possible girlfriend, feisty | |
| 博美 | Hiromi | | Hiromi Hodaka, Haruka's mother, the player's aunt | |
| 有理巳 | Arimi | | Arimi Chiba, Chihiro's young stepmother | |
| 愛子 | Aiko | | Aiko Nishimura, Nanako's grandmother | |
| 惣角 | Sokaku | | Sokaku Yamashiro, Yuki's father, runs an aikido dojo | Soukaku |
| 穂高 | Hodaka | | surname | |
| 西村 | Nishimura | | surname | |
| 山代 | Yamashiro | | surname | |
| 龍宮寺 | Ryuguji | | surname | Ryuuguuji, Ryuguuji |
| 大貫 | Onuki | | surname | Oonuki, Ohnuki |
| 吉村 | Yoshimura | | surname | |
| 高坂 | Kosaka | | Takeshi Kosaka, drinking friend with niche hobbies | Kousaka |
| 山本 | Yamamoto | | Yorihisa Yamamoto, always looking for a mahjong player | |
| 仲居 | Nakai | | Mitsuya Nakai, playboy who runs the mixers and lends his car | |
| 松田 | Matsuda | | Akira Matsuda, eighth-year senior who lectures the player at night | |
| 真鍋 | Manabe | | default surname of the player | |
| 大石 | Oishi | | Emi Oishi (恵美) | |
| 田沼 | Tanuma | | Ryoko Tanuma (涼子) | |

## Places
Full names in dialogue; menus may shorten to "Tojo, Science" where 24 cells don't hold the whole.
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 東上大学 | Tojo University | | | |
| 羽根田大学 | Haneda University | | | |
| 立法大学 | Rippo University | | | |
| 中庸大学 | Chuyo University | | | |
| 西条大学 | Saijo University | | | |
| 研修大学 | Kenshu University | | | |
| 東西大学 | Tozai University | | | |
| 芸能義塾大学 | Geino University | | | |
| 愛蘭学院大学 | Airan Gakuin University | | | |
| 攻撃大学校 | National Offense Academy | | | |
| 攻撃大学 | National Offense Academy | | | |
| 日陽大学 | Nichiyo University | | | |
| 日山体育大学 | Hiyama Sports University / Hiyama Sports | | | |
| 国利館大学 | Kokurikan University | | | |
| 良知大学 | Ryochi University | | | |
| ファミール女子大学 | Famille Women's University | | | |
| 縞百合女子大学 | Shimayuri Women's University | | | |
| 縞百合女子大 | Shimayuri Women's University / Shimayuri | | | |
| 麗心女子大学 | Reishin Women's University | | | |
| 麗心女子大 | Reishin Women's University / Reishin | | | |
| 一ツ波大学 | Hitotsunami University | | | |
| 東洋共立大学 | Toyo Kyoritsu University | | | |
| 芳賀美術大学 | Haga Art University | | | |
| 学署院大学 | Gakushoin University | | | |
| 裁定大学 | Saitei University | | | |
| 良政大学 | Ryosei University | | | |
| マボロシ大学 | Phantom University | | | |
| 私立毎日高校 | Private Mainichi High / Mainichi High | | | |
| 私立聖皇学園高等部 | Seio Academy High School / Seio Academy | | | |
| 聖皇学園 | Seio Academy | | | |
| 都立脚立東高校 | Metropolitan Kyatatsu East High / Kyatatsu East High | | | |
| 井ノ頭公園 | Inokashira Park | | | |
| 自然公園 | nature park / Nature Park | | | |
| 海浜公園 | seaside park / Seaside Park | | | |
| 科学館 | science museum / Science Museum | | | |
| 水族館 | aquarium / Aquarium | | | |
| 遊園地 | amusement park / Amusement Park | | | |
| 美術館 | art museum / Art Museum / gallery | | | |
| パスタハウス | Pasta House / pasta house / pasta place | | | |
| 居酒屋 | izakaya / Izakaya | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 先生 | Sensei / teacher / tutor / doctor / Doctor | | Sensei when a pupil or parent means the player | |
| センセ | Teach | | Sae only | |
| おにいちゃん | Onii-chan | | Haruka only | |
| 家庭教師 | tutor / Tutor / lesson / Lesson | | tutoring, tutor | |
| 合コン | mixer / Mixer | | | |
| 学園祭 | school festival / School Festival / campus festival / Campus Festival | | | |
| 学祭 | school festival / School Festival / campus festival / Campus Festival | | | |
| 志望校 | school / School / university / choice / Choice | | the university she aims for | |
| 偏差値 | deviation score / Deviation Score / score | | | |
| 模試 | mock exam / Mock Exam | | | |
| 浪人 | ronin / retake / year off / another year | | studying a year to retake entrance exams | |
| 水泳部 | swim club / swimming club / Swim Club / swim team / Swimming | | | |
| 陸上部 | track club / Track Club / track team / Track | | | |
| ボクシング部 | boxing club / Boxing Club / Boxing | | | |
| 茶道部 | tea ceremony club / Tea Ceremony Club / Tea Ceremony | | | |
| 新体操部 | rhythmic gymnastics club / Rhythmic Gymnastics | | | |
| 写真部 | photography club / Photography Club / Photography | | | |
| 将棋部 | shogi club / Shogi Club / Shogi | | | |
| 将棋同好会 | shogi club / Shogi Club | | | |
| 合気道部 | aikido club / Aikido Club / Aikido | | | |
| ダジェロ | Dajero | | | |
| カリム | Carmy | | | |
| ハインラインＧＴＲ | Heinlein GTR | | | |
| グロリック | Gloric | | | |
| レットスター | Letstar | | | |
| 期末テスト | final exams / finals / Final Exams / Finals | | | |
| 中間テスト | midterms / midterm exams / Midterms / Midterm Exams | | | |
| センター試験 | Center Test | |  | |
| 本試験 | main exams / real entrance exams / real exams / real exam / main exam / real thing | | the universities' own exams after the Center Test | |
| 龍之介 | Ryunosuke | | Chihiro's old dog | |
| 演歌 | enka / Enka | |  | |
| お化け屋敷 | haunted house / Haunted House | |  | |
| 千葉 | Chiba | | surname | |
| 有里巳 | Arimi | | the script's other spelling | |
| 初詣 | shrine visit / shrine | | first shrine visit of the year | |
| ホワイトデー | White Day | |  | |
| 先輩 | Senpai / senior | |  | |
| 品朋女学院 | Hinpo Girls' Academy | | reading guessed | |
| 民俗舞踊研究会 | Folk Dance Society | |  | |
| 亜村奈美絵 | Namie Amura | |  | |
| 末広亮子 | Ryoko Suehiro | |  | |
| ミスリル | Mithril | | a band | |
| カラスの仮面 | Grass Mask | | a manga, parody of Glass Mask | |
| ＭＨＫ | MHK | |  | |
| 私立祥艶女子校 | Shoen Girls' High / Private Shoen Girls' High | | Remi's school, reading guessed | |
| カナちゃん | Cana-chan | | Nanako's canary | |
| トロちゃん | Slowpoke | | Nanako's nickname at school | |
| 悪魔の内臓 | The Devil's Innards | | a film | |
| 大恐竜博 | Great Dinosaur Expo | |  | |
| 丸星商事 | Maruboshi Trading | |  | |
| アンディ | Andy | | Remi's iguana | |
| 義理チョコ | courtesy chocolate / courtesy chocolates | | the picture card reads Courtesy | |
| お年玉 | New Year's money | |  | |
| 章子 | Akiko | | Yuki's mother, reading guessed | |
| 新歓コンパ | welcome party for new members | |  | |

## Songs (the same words as the karaoke pages, gfx/songs.tsv)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 今宵の星のように | Like Tonight's Stars | | | |
| 愛しのサリー | Sally My Love | | | |
| カスタネット | Castanet | | | |
| １７歳の地図帳 | Seventeen's Atlas | | | |
| アイスティ | Honest Tea / iced tea / Iced Tea | | | |
| 酒へ | Dear Sake | | | |
| 冬のカポエラ | Winter Capoeira | | | |
| よこすかたそがれ | Yokosuka Twilight | | | |
| 残酷な女神のベーゼ | A Cruel Goddess's Kiss | | | |
| はじめてのキュン | First Crush | | | |
| 猛者王誕生 | Birth of the King of Brutes | | | |

## Films (the same words as the cinema marquees, gfx/films.tsv)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| マーズ・クラッシュ | Mars Crash! | | | |
| クレパスじんちゃん | Pastel Jin-chan | | | |
| ブルックリンの恋人たち | Lovers in Brooklyn | | | |
| ゴンギツネ物語 | A Fox Named Gon | | | |
| イングリッシュページェント | The English Pageant | | | |
| １３日の金曜日の悪夢 | Friday 13th Nightmare | | | |
| セカンド・コンタクト | Second Contact | | | |
| 愛の診察券 | Love's Patient Card | | | |
| ミッション・ポッシブル | Mission: Possible | | | |
| 復讐の大捜査線 | Dragnet of Revenge | | | |
| ダンス・ウィズ・ドッグス | Dances with Dogs | | | |
| モルジブ珍道中 | Road to the Maldives | | | |
| 男たちの哀歌２ | A Bitter Tomorrow II | | | |
| ラスト・ワールド | The Last World | | | |
| 新生児ゲヴァンエリオン | Neonatal Gevangelion | | | |
| もものけ姫 | Princess Momonoke | | | |
| 学園の怪談 | School Ghost Stories | | | |
| 誘拐者 | The Kidnapper | | | |
| どきどきハイスクール | Heart-Throb High School | | | |
| プロヴァンスに燃えて | Ablaze in Provence | | | |
| 暴走超特急 | Runaway Express | | | |
| 恋につまずいて | Stumbling into Love | | | |
| 殺しのジャッジ | Judge of Death | | | |
| サバンナに生きる | Life on the Savanna | | | |
| フォレスト・ダンプ | Forrest Dump | | | |
| 狼たちの沈黙 | The Silence of the Wolves | | | |
| じゃじゃ馬わらしべ長者 | The Shrew Who Traded Up | | | |
| ロミオがジュリエット | Romeo Is Juliet | | | |
| アフリカン・グラフィティ | African Graffiti | | | |
| ヘルゾンビ | Hell Zombie | | | |
| 裸の機関銃を持つ男 | The Naked Machine Gun | | | |
| 世界残酷一人旅 | Mondo Cruelty: Solo Trip | | | |
| ライオン・クィーン | The Lion Queen | | | |
| エイリアン・リターンズ | Alien Returns | | | |
| 燃えよカンフー用心棒 | Enter the Kung Fu Yojimbo | | | |
| 愛と青春の果てに | Beyond Love and Youth | | | |
| 小さな恋のラブソング | A Little Love Song | | | |
| マーダー・ファイル | Murder Files | | | |

## Decisions from earlier batches
Chosen in the system text (wave 0); use the same words when dialogue names these things.
- Subjects: Japanese, math, English, science, social studies. Faculties: Literature, Science, Law, Economics, Education,
  Athletics, Foreign Languages, Fine Arts, Home Economics. 文系/理系: the arts / the sciences.
- 沢の水大学 Sawanomizu University (also 沢の水女子大, Sawanomizu Women's University). 文化祭 culture festival, 体育祭 sports festival.
- Date places read after "to" or "at" with their article: the movies, the local park, the seaside park, the nature park,
  the shops, the zoo, the science museum, the amusement park, karaoke, the art museum, the museum, the aquarium, the ski
  slopes, the skating rink, the pool, the beach, my campus festival. So write "go to [DATE_SPOT]", "at [MEET_PLACE]".
- [MEET_TIME] reads "6 o'clock", [LESSON_TIME] reads "18:00", [FREE_DAYS] reads "tomorrow from 18:00 on" (no "on" before it).
- Restaurants: Ramen Shop, Set-Meal Diner, Fast Food, Western Restaurant, Pasta House, All-You-Can-Eat, Family Restaurant,
  Chinese Food, Yakiniku Grill, Conveyor-Belt Sushi, Sushi Restaurant, French Cuisine, Kaiseki Cuisine.
- Cars: Letstar, Gloric, BWM 512, CBZ400 (a motorbike), Dajero, Heinlein GTR, Carmy, リベンジャー Revenger, スカイライトＧＴＲ Skylight GTR, スカーレット Scarlet, セドロック Cedrock, ＢＷＭ５３５ BWM 535, カムイ Kamui, ＶＲＴアイスストーム VRT Ice Storm (Kosaka's motorbike).
- Profile card (O?_11_0000 to 0006): label, then the value from column 11: `Birthday  12/15`, `Blood     Type AB`,
  `Height    162 cm`, `Sizes     It's a secret`, `School    Private Mainichi High`, `Club      Track`, `Hobby     Karaoke`.
- Answers the player picks from a list (their questions in IM.json) come back as quoted rows in the pupils' banks: use the
  same words where the Japanese is the same.
