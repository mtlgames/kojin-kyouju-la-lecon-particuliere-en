# Graphics Formats & Graphics-Text Survey

Per `docs/decisions.md` **D5** and **D3**: all Japanese graphics text (menus, labels, banners, shop lists, status screens, movie marquees, and ending credits) is **in scope**; the main calligraphy title logo (`個人教授` + `La Leçon Particulière`) stays Japanese (no official English version).

## Graphics Formats (**verified** via `0x801B763C`, `0x801B8BB8`, `0x801B0000`, and test renders)

### 1. `PTI\x1a` Texture Image (`.BG`, `A8X16RK.FN`, and streams 1+ of `.SP`)
16-byte header + raw VRAM pixel data (`w_bytes * h` bytes), uploaded directly via `LoadImage` (`0x801B76D0`):
- `+0x00`: `"PTI\x1a"` (4 B)
- `+0x04`: `uint32 flags`
- `+0x08`: `uint16 vram_x_bytes` (`VRAM X halfword = vram_x_bytes >> 1`)
- `+0x0A`: `uint16 vram_y`
- `+0x0C`: `uint16 w_bytes` (`VRAM W halfwords = w_bytes >> 1`)
- `+0x0E`: `uint16 h`
- **`.BG` files** (810 files): single `PLZ` → `PTI\x1a` `512 × 240` 16-bit PS1 RGB555 (`w_bytes = 0x400`, `h = 0xF0`, 245,776 B).

### 2. `Ptx` Sprite Pack (`.SP` files, 969 files)
Concatenated 4-byte-aligned `PLZ\x1a` streams (`#separateAdditional` at `0x801B5E08`):
- **Stream 0 (`Ptx\x01` or `Ptx\x02`)**: sprite definitions
  - `+0x00..0x03`: `"Ptx"` + version (`1` or `2`)
  - `+0x04..0x07`: `b4, b5, b6, b7` (extra table counts / VRAM page info)
  - `+0x08`: `uint16 start_id`, `+0x0A`: `uint16 n_sprites`
  - `+0x0C + b5*8`: `uint32 sizes[n_sprites]`, followed immediately by `n_sprites` sprite blobs.
  - Each sprite blob: 16-byte header (`flags, R, G, B, attr, int16 bx, by, bw, bh`) + 1 or more strip groups (`uint16 count_and_end_bit, uint8 tpage_idx, uint8 clut_idx`), each containing `count` quads (`int16 x<<1|tiled, int16 y<<1|semi, uint8 u, v, w-1, h-1`, plus 4 extra bytes if `tiled`).
  - Exact fields (phase 6, `tools/ptx.py`: every in-scope pack re-encodes byte for byte):
    - group: `uint16 count` (bit 15 = last group), `uint8 page`, `uint8 clut`. Texture byte x = `256 * (page // 4 + 1) + u`; `page % 4` is the blend mode. Palette row = CLUT row `2 * (clut - header[6])`.
    - quad: `int16 x*2+extended`, `int16 y*2+semitransparent`, `u, v, w-1, h-1`. An extended quad has 4 more bytes: a `uint32 n` that repeats the tile n more times to the **left**, or, with a last byte of 1, a flat fill: `uint16 width, height` in place of `u, v, w, h`, then `R, G, B, 1`.
  - Quads are 8×8 multiples, deduplicated over the file, so a sprite's texture is scattered: edit rendered sprites, then let `ptx.py` repack (`replace` for text on transparency, `patch` for text on a plate). Texture memory keeps its size and place.
- **Stream 1**: `PTI\x1a` CLUT (`w_bytes = 0x200` = 256 RGB555 colors/row, `h = 2..12` rows).
- **Stream 2 (and 3 in `COMMON.SP`)**: `PTI\x1a` 8bpp/4bpp pixel atlas (`w_bytes = 0x80..0x400`, `h = 32..256`).

## Graphics-Text Survey (**verified** by static sweep + `ocr_jp.py` + `Ptx` compositing + boot tour)

### In-Scope Japanese Graphics (33 `.SP` files)

| Asset(s) | Count | Screen / Use | Layer / Format | Japanese Elements Observed | Action (Phase 6–7) |
|---|---:|---|---|---|---|
| `SHOP9.SP` | 1 | Title screen & startup logos | `Ptx` sprites + 8bpp `PTI` (10 sprites) | Title menu (normal & selected): `つづきから`, `はじめから`, `オプション` (`PRESS START BUTTON`, `SCIO`, `Stingray` already EN; `MYCOM 毎日コミュニケーションズ` publisher logo) | **Translate** the 3 menu buttons (normal + selected); keep publisher logos |
| `SHOP1.SP` | 1 | Options & Extras (Omake) menus | `Ptx` sprites + 8bpp `PTI` (37 sprites) | Normal & dimmed states: `サウンド`, `音声`, `BGM`, `アジャスト`, `おまけ`, `EXIT`, `???`, `ステレオ`, `モノラル`, `ON`, `OFF`, `イベントビジュアル`, `サウンドルーム`, `合格発表`, `カラオケボックス`, `オールグラフィック` | **Translate** all Japanese menu labels (normal + dimmed) |
| `SHOP5.SP` | 1 | Shop item list (page 1: food, gifts, goods) | `Ptx` sprites + 8bpp `PTI` (512×240, 53 sprites) | Full list of item names with icons & prices (`ワッフル`, `カヌレ`, `香水`, `みたらし団子`, `テディベア`, `室内用プラネタリウム`, `色鉛筆`, `英構文読解`, etc.) | **Translate** all item names matching `glossary.md` / `KOJIN10.IM` |
| `SHOP6.SP` | 1 | Shop item list (page 2: study guides, luxury gifts) | `Ptx` sprites + 8bpp `PTI` (512×240, 37 sprites) | Full list of item names (`国語入試問題・必勝虎の巻`, `小型天体望遠鏡`, `マンガで読む名作`, `赤縞メノウのカフスボタン`, `限定版スイス製ウォッチ`, `イギリス製革ハンドバッグ`, `イタリア製万年筆`, `壁掛けオルゴール時計`, etc.) | **Translate** all item names matching `glossary.md` / `KOJIN10.IM` |
| `SHOP7.SP` | 1 | Karaoke song list menus (6 genres) | `Ptx` sprites + 8bpp `PTI` (6 sprites) | `ソングリスト`, genre headers (`最新ポップス`, `ポップス`, `洋楽`, `演歌`, `アニメ`, `特撮`), and 18 parody song titles (`今宵の星のように`, `愛しのサリー`, `17歳の地図帳`, `残酷な女神のベーゼ`, `戦え！仮面サンダーV三`, `個性戦隊タイヘンジャー`, etc.) | **Translate** header, genre names, and song titles |
| `SHOP8.SP` | 1 | Unused rental car / vehicle selection menu (0 references in `KOJIN10.IM`; final game uses text choice menu `Player>>#車を借りる`) | `Ptx` sprites + 8bpp `PTI` (11 sprites) | `レンタル` badge + vehicle names (`リベンジャー`, `スカイライト GTR`, `スカーレット`, `セドロック`, `BWM 535`, `カムイ`, `スーパーオイチョカブ`, `ママチャリ`, `ローラーツルーゴーゴー`) | **Unused (verified 0 refs in `KOJIN10.IM`)**; skip unless referenced |
| `STAT1.SP` – `STAT6.SP` | 6 | 6 pupils' status/parameter screens | `Ptx` sprites + 8bpp `PTI` (59 sprites each) | Pupil nameplate (`穂高 遥`, etc.), target university (`中庸大学 文学部`, etc.), subject & graph labels (`国語`, `数学`, `英語`, `理科`, `社会`, `合格ライン`, `偏差値`) | **Translate** all text sprites across all 6 files |
| `ALT4.SP` – `ALT14.SP` | 11 | Monthly movie theater marquee banners (Apr–Feb) | `Ptx` sprites + 8bpp `PTI` (5+ banners/file, 328×40) | Parody movie title banners (e.g., `ALT4.SP`: `マーズ・クラッシュ！`, `クレパスじんちゃん`, `ブルックリンの恋人たち`, `ゴンギツネ物語`) | **Translate** all movie marquee banners across all 11 files |
| `PAGE1.SP` – `PAGE8.SP` | 8 | Ending staff & cast credits scroll | `Ptx` sprites + 8bpp `PTI` (512×1024 per page) | Full Japanese cast (`PAGE1`: 18 characters + voice actors) and staff credits (`PAGE2..8`: 企画, キャラクターデザイン, 音声編集, 制作協力, etc.) | **Translate** all 8 pages into English (per **D3**) |
| `COMMON.SP` | 1 | Shared HUD, schedule, calendar, and popups | `Ptx\x02` (180 sprites) + 4bpp/8bpp `PTI` (`t0` 1024×32, `t1` 256×256) | Subject cards & stat labels (`体力`, `国語`, `数学`, `英語`, `理科`, `社会`, `魅力`, `学力`), gift popups (`チョコ`, `プレゼント`, `義理チョコ`), schedule/calendar icons (`学祭`, `試験`, `講義`, `バイト`, `サークル`, `決定`, etc.), date suffix `月`/`日` (`SUN..SAT` and `SAVE` are already English) | **Translate** every Japanese HUD/schedule/popup sprite |

### Kept Japanese / Already English / Unused / Confirmed Text-Free

| Asset(s) | Count | Status & Reason |
|---|---:|---|
| `LOGO.BG`, `LOGO_BEG.BG`, `LOGO_NC.BG` | 3 | **Keep Japanese (D5)**: Main title calligraphy `個人教授` + French subtitle `La Leçon Particulière` + English copyright. No official English logo exists. |
| `LAST_C.BG` | 1 | **Already English**: `©1998 MAINICHI COMMUNICATIONS,Inc. / SCIO / Stingray`. |
| `0133A/B.BG` .. `0935A/B.BG` | 14 | **Numbers only**: Exam pass-list boards (4-digit examinee numbers, no Japanese text). |
| `DEMOBG.BG`, `DEMOBACK.BG`, `LOGO_NOT.BG` | 3 | **Unused**: Demo-disc disclaimer (`体験版`) and `1998年4月発売予定` promo card; 0 references in `KOJIN10.IM`. |
| `CHR_MAK.BG`, `KIHON_BG.BG`, `STC_NEWB.BG`, `WHITE.BG` | 4 | **No text**: Plain backdrop patterns/frames. (Name-entry buttons `仮名`/`英数字`/`記号`/`漢字`/`決定` and headers `名字`/`名前` are drawn via `PsxFontWindow` from `KOJIN10.IM` `Symbol`s!) |
| `SHOP2.SP`, `SHOP3.SP`, `SHOP4.SP` | 3 | **No text**: Character portrait thumbnails & selection frame only. |
| `SVICONS.BI` | 1 | **No text**: 9 animated 16×16 character-head memory card icons. |
| `OH_EP_*.BG` .. `OY_EP_*.BG` (12), `OP_01_1.BG`, `ED_01/03_1.BG`, `GA/GY/HS_T*.BG` | 28+ | **No text**: Photo/CG scenes and epilogue corkboard collages. |
| Remaining scene `.BG`s (~740) & character `.SP`s (934) | ~1,674 | **No UI text (guess for ~740 location BGs; verified `n_spr=23` portrait sheets for `.SP`s)**: Photographic backgrounds and character standing sprites. Any missed screen-drawn Japanese will be caught by the Phase 5 marker tour and Phase 8 `ocr_jp.py` tour. |
| `OPENING.STR` | 1 | **FMV (320×240 @ 15 fps, ~95 s, stereo XA audio)**: Animated opening with no Japanese staff credits (ends on `La Leçon Particulière` logo). Check audio track in Phase 6 for sung vocals (per `translation.md` §Voiced FMV; note `platform-ps1.md` `patchaudit.py` carry limit if subtitling). |

## Redraws (phase 6)

`python -X utf8 tools/gfx.py [NAME ...] --compare` redraws the English sheets in memory from the player's disc and writes Japanese/English pairs, decoded again from the repacked bytes, to `work/gfx/en/`. `gfx.changes(archive)` gives the archive rebuild its streams; phase 7 wires it into `build.py`. No picture is committed: words are in `gfx/*.tsv`, fonts in `fonts/`.

| Asset | Words | How | State |
|---|---|---|---|
| `SHOP1.SP`, `SHOP9.SP` | `gfx/menus.tsv` | Fredoka with outline; PT Serif slanted | English. EXIT, ???, ON, OFF and the logos untouched |
| `SHOP5.SP`, `SHOP6.SP` | `gfx/items.tsv` (same names as the IM shop rows) | Arimo 12px packed with `ptx.Pack.patch_bars` (keeps each pack inside its 2×4 KB slot budget) | English, 89 bars |
| `SHOP7.SP` | `gfx/songs.tsv` (same names as PL_12) | Arimo | English, 6 pages |
| `STAT1.SP` to `STAT6.SP` | `gfx/plates.tsv`, `gfx/labels.tsv` | Arimo, PT Sans Narrow | English: name plate, two university plates, subject and score labels |
| `ALT4.SP` to `ALT14.SP` | `gfx/films.tsv` (sprite number = film number, same titles as PL_19) | one font and colour per title | English, 38 titles |
| `PAGE1.SP` to `PAGE8.SP` | `gfx/credits.tsv` | PT Serif (with `'r'` +1px baseline fix), packed word by word to stay within 1×4 KB slot per page | English. Staff names are best-guess Hepburn readings |
| `COMMON.SP` | `gfx/labels.tsv` | PT Sans Narrow, Anton | English: 2 (12月25日 becomes 12/25), 102 to 104, 106, 139, 162 to 166, 168, 175 to 177 |
| `LOGO*.BG` | | | kept Japanese (D5) |
| `OPENING.STR` | | | no Japanese lettering. The credits name a sung opening theme; see D12 |
