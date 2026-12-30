# 価格の定期取得の要約

`scripts/fetch_prices.py` が定期取得のたびに自動で書き換える（手で編集しない）。

- 「今日取れた」：その日に調べた機種のうち、価格が取れた機種。価格が取れていない機種は週1回だけ調べるため、日によって調べる機種が違う
- 「価格あり」：全機種のうち、7日以内の価格がある機種（サイトに価格が載る機種）
- 「最近あった機種」：調べる前の時点で14日以内の価格があった機種。ここが下がったら、照合や API の不調を疑う

## 2026-12-30

- 今日取れた：2,746/3,550（77%）
- 価格あり：6,165/11,153（55%）
- 所要時間：227分／429（利用制限）：58回／エラーで調べられなかった機種：0

### 前回から大きく変わった点

前回は 2026-12-29。

- 調べる機種が多いため、価格が取れている機種も2日おきに調べた（調べた機種数が前回より減る）
- 価格の急変（直前の価格から30%以上）：10機種

| ジャンル | 型番 | 直前の価格 | 今日 | 変化 | 今日の商品名 |
|---|---|---|---|---|---|
| 電子レンジ | ER-M17Y | 17,000円（2026-12-27） | 31,240円 | +84% | 【代引不可】東芝 電子レンジ ER-M17Y(W) [ホワイト] |
| エアコン | MSZ-ZY4026S | 202,426円（2026-12-27） | 370,480円 | +83% | 【無料長期保証】三菱電機 エアコン 14畳 霧ヶ峰ZYシリーズ ムーブアイ お掃除簡単 さらっと除湿冷房 MSZ-ZY4 |
| テレビ | 85C55R | 173,980円（2026-12-27） | 291,341円 | +67% | Hisense ハイセンス 85V型4K液晶テレビ C55Rシリーズ 85C55R 1台（直送品） |
| 洗濯機 | NA-FA8H5 | 85,800円（2026-12-27） | 130,000円 | +52% | NA-FA8H5-W パナソニック 洗濯8kg 縦型全自動洗濯機 ホワイト FAシリーズ スゴ落ち泡洗浄 |
| シーリングライト | HLDC08411SG | 12,892円（2026-12-27） | 18,479円 | +43% | ホタルクス NEC HLDC08411SG LEDシーリングライト 8畳 調色調光 日本製 5年保証 おやすみタイマー  |
| 洗濯機 | ES-GE5J | 64,800円（2026-12-28） | 42,000円 | -35% | シャープ 洗濯機 ES-GE5J-W |
| シーリングライト | HLDC12701SG | 7,532円（2026-12-27） | 10,099円 | +34% | ホタルクス LEDシーリングライト 12畳 調色 5499lm ホタルック機能搭載 かんたん留守タイマー HLDC127 |
| シーリングライト | DXL-81512 | 10,423円（2026-12-27） | 13,800円 | +32% | 大光電機 LED照明 シーリングライト 8畳 調光 調色 リモコン付属 ペールグレー DXL-81512 |
| シーリングライト | DXL-81514 | 10,423円（2026-12-27） | 13,800円 | +32% | 大光電機 LED照明 シーリングライト 8畳 調光 調色 リモコン付属 ビリヤードグリーン DXL-81514 |
| シーリングライト | HLDC12411SG | 15,220円（2026-12-27） | 19,799円 | +30% | ホタルクス NEC HLDC12411SG LEDシーリングライト 12畳 調色調光 日本製 5年保証 おやすみタイマー |

### ジャンル別

| ジャンル | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|
| 冷蔵庫 | 215/369（58%） | 212/234（91%） | 470/1,387（34%） |
| エアコン | 759/1,000（76%） | 759/779（97%） | 1,714/3,284（52%） |
| テレビ | 255/370（69%） | 251/279（90%） | 571/1,260（45%） |
| 冷凍庫 | 88/118（75%） | 88/93（95%） | 179/318（56%） |
| 炊飯器 | 133/160（83%） | 133/136（98%） | 282/405（70%） |
| 電子レンジ | 108/136（79%） | 107/110（97%） | 240/421（57%） |
| 温水洗浄便座 | 71/81（88%） | 71/72（99%） | 151/211（72%） |
| シーリングライト | 492/616（80%） | 489/495（99%） | 1,170/2,015（58%） |
| 食洗機 | 10/15（67%） | 10/10（100%） | 13/30（43%） |
| 洗濯機 | 83/107（78%） | 83/90（92%） | 198/313（63%） |
| 衣類乾燥除湿機 | 20/22（91%） | 20/20（100%） | 26/36（72%） |
| エコキュート | 236/255（93%） | 236/237（100%） | 521/665（78%） |
| LED電球 | 233/255（91%） | 233/235（99%） | 542/682（79%） |
| ガステーブル | 43/46（93%） | 43/43（100%） | 88/126（70%） |

### 区分別

| ジャンル | 区分 | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 〜200L（一人暮らし） | 78/116（67%） | 78/85（92%） | 173/425（41%） |
| 冷蔵庫 | 201〜350L（1〜2人） | 38/62（61%） | 38/42（90%） | 89/244（36%） |
| 冷蔵庫 | 351〜450L（2〜3人） | 36/66（55%） | 35/38（92%） | 75/210（36%） |
| 冷蔵庫 | 451〜550L（3〜4人） | 46/98（47%） | 44/52（85%） | 98/364（27%） |
| 冷蔵庫 | 551L〜（4人以上） | 17/27（63%） | 17/17（100%） | 35/144（24%） |
| エアコン | 2.2kW（おもに6畳用） | 108/143（76%） | 108/113（96%） | 240/478（50%） |
| エアコン | 2.5kW（おもに8畳用） | 84/117（72%） | 84/88（95%） | 229/461（50%） |
| エアコン | 2.8kW（おもに10畳用） | 112/155（72%） | 112/116（97%） | 263/526（50%） |
| エアコン | 3.6kW（おもに12畳用） | 68/88（77%） | 68/70（97%） | 151/284（53%） |
| エアコン | 4.0kW（おもに14畳用） | 139/191（73%） | 139/141（99%） | 262/502（52%） |
| エアコン | 5.6kW（おもに18畳用） | 102/126（81%） | 102/103（99%） | 230/429（54%） |
| エアコン | 6.3kW以上（おもに20畳以上） | 146/180（81%） | 146/148（99%） | 339/604（56%） |
| テレビ | 24V型以下 | 13/18（72%） | 13/14（93%） | 26/57（46%） |
| テレビ | 32V型前後 | 16/28（57%） | 16/17（94%） | 33/90（37%） |
| テレビ | 40〜45V型 | 29/41（71%） | 28/30（93%） | 76/180（42%） |
| テレビ | 48〜52V型 | 29/46（63%） | 29/36（81%） | 65/157（41%） |
| テレビ | 55V型前後 | 50/73（68%） | 49/53（92%） | 112/217（52%） |
| テレビ | 65V型前後 | 49/65（75%） | 47/53（89%） | 117/235（50%） |
| テレビ | 70V型以上 | 69/99（70%） | 69/76（91%） | 142/324（44%） |
| 冷凍庫 | 〜60L | 14/19（74%） | 14/14（100%） | 26/41（63%） |
| 冷凍庫 | 61〜120L | 35/48（73%） | 35/36（97%） | 71/137（52%） |
| 冷凍庫 | 121〜200L | 26/35（74%） | 26/29（90%） | 57/105（54%） |
| 冷凍庫 | 201〜300L | 8/10（80%） | 8/9（89%） | 17/23（74%） |
| 冷凍庫 | 301L〜 | 5/6（83%） | 5/5（100%） | 8/12（67%） |
| 炊飯器 | 3合炊き前後（〜0.72L） | 40/48（83%） | 40/42（95%） | 67/117（57%） |
| 炊飯器 | 5.5合炊き前後（0.8〜1.0L） | 64/77（83%） | 64/65（98%） | 147/202（73%） |
| 炊飯器 | 1升炊き前後（1.3L〜） | 29/35（83%） | 29/29（100%） | 68/86（79%） |
| 電子レンジ | 20L以下 | 47/70（67%） | 46/48（96%） | 110/243（45%） |
| 電子レンジ | 21〜29L | 38/41（93%） | 38/38（100%） | 80/118（68%） |
| 電子レンジ | 30L以上 | 23/25（92%） | 23/24（96%） | 50/60（83%） |
| 温水洗浄便座 | 貯湯式 | 32/35（91%） | 32/32（100%） | 78/105（74%） |
| 温水洗浄便座 | 瞬間式 | 39/46（85%） | 39/40（98%） | 73/106（69%） |
| シーリングライト | 6〜8畳 | 230/300（77%） | 229/232（99%） | 556/1,023（54%） |
| シーリングライト | 〜10畳 | 34/41（83%） | 34/35（97%） | 74/106（70%） |
| シーリングライト | 〜12畳 | 98/126（78%） | 98/99（99%） | 217/420（52%） |
| シーリングライト | 〜14畳 | 29/31（94%） | 28/28（100%） | 60/88（68%） |
| シーリングライト | 16畳以上 | 7/7（100%） | 7/7（100%） | 13/24（54%） |
| シーリングライト | 小型（4.5畳以下・廊下など） | 94/111（85%） | 93/94（99%） | 250/354（71%） |
| 食洗機 | 小型（〜30点） | 6/7（86%） | 6/6（100%） | 9/15（60%） |
| 食洗機 | 約5人分（31点〜） | 4/8（50%） | 4/4（100%） | 4/15（27%） |
| 洗濯機 | 縦型 7kg以下 | 31/42（74%） | 31/34（91%） | 60/97（62%） |
| 洗濯機 | 縦型 7.5〜9kg | 17/25（68%） | 17/20（85%） | 41/71（58%） |
| 洗濯機 | 縦型 10kg以上 | 11/14（79%） | 11/11（100%） | 43/75（57%） |
| 洗濯機 | ドラム式 | 24/26（92%） | 24/25（96%） | 54/70（77%） |
| 衣類乾燥除湿機 | 小型（〜8L/日） | 9/9（100%） | 9/9（100%） | 13/17（76%） |
| 衣類乾燥除湿機 | 中型（8〜15L/日） | 6/7（86%） | 6/6（100%） | 7/10（70%） |
| 衣類乾燥除湿機 | 大型（15L/日〜） | 5/6（83%） | 5/5（100%） | 6/9（67%） |
| エコキュート | 340L以下（一般地用） | 6/6（100%） | 6/6（100%） | 19/24（79%） |
| エコキュート | 370L（一般地用） | 98/104（94%） | 98/99（99%） | 193/251（77%） |
| エコキュート | 430〜470L（一般地用） | 76/83（92%） | 76/76（100%） | 188/235（80%） |
| エコキュート | 550L以上（一般地用） | 4/5（80%） | 4/4（100%） | 5/7（71%） |
| エコキュート | 370L以下（寒冷地用） | 28/30（93%） | 28/28（100%） | 59/76（78%） |
| エコキュート | 430L以上（寒冷地用） | 24/27（89%） | 24/24（100%） | 57/72（79%） |
| LED電球 | E26 40W形より暗い（485lm未満、ボール電球は400lm未満） | 5/5（100%） | 5/5（100%） | 16/19（84%） |
| LED電球 | E26 40W形相当（485〜809lm、ボール電球は400〜699lm） | 45/55（82%） | 45/45（100%） | 136/173（79%） |
| LED電球 | E26 60W形相当（810〜1,519lm、ボール電球は700〜1,339lm） | 70/73（96%） | 70/71（99%） | 143/186（77%） |
| LED電球 | E26 100W形相当以上（1,520lm以上、ボール電球は1,340lm以上） | 26/31（84%） | 26/26（100%） | 63/86（73%） |
| LED電球 | E17 40W形より暗い（440lm未満、ボール電球は400lm未満） | 15/15（100%） | 15/15（100%） | 32/37（86%） |
| LED電球 | E17 40W形相当（440〜759lm、ボール電球は400〜699lm） | 34/35（97%） | 34/34（100%） | 77/95（81%） |
| LED電球 | E17 60W形相当以上（760lm以上、ボール電球は700lm以上） | 38/41（93%） | 38/39（97%） | 75/86（87%） |
| ガステーブル | 水なし両面焼き | 18/19（95%） | 18/18（100%） | 38/50（76%） |
| ガステーブル | 水なし片面焼き | 21/23（91%） | 21/21（100%） | 44/67（66%） |
| ガステーブル | そのほか（グリルなし・水あり） | 4/4（100%） | 4/4（100%） | 6/9（67%） |

### メーカー別（収録機種の多い10社）

| ジャンル | メーカー | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 東芝 | 22/47（47%） | 22/24（92%） | 49/258（19%） |
| 冷蔵庫 | 三菱電機 | 18/40（45%） | 18/20（90%） | 51/211（24%） |
| 冷蔵庫 | シャープ | 29/50（58%） | 29/30（97%） | 53/157（34%） |
| 冷蔵庫 | AQUA | 14/32（44%） | 14/16（88%） | 46/121（38%） |
| 冷蔵庫 | パナソニック | 18/26（69%） | 17/18（94%） | 42/82（51%） |
| 冷蔵庫 | 日立 | 19/27（70%） | 19/21（90%） | 33/78（42%） |
| 冷蔵庫 | ハイセンス | 18/27（67%） | 18/19（95%） | 29/74（39%） |
| 冷蔵庫 | Haier | 14/22（64%） | 14/19（74%） | 36/67（54%） |
| 冷蔵庫 | アイリスオーヤマ | 24/24（100%） | 22/22（100%） | 50/62（81%） |
| 冷蔵庫 | COMFEE | 4/12（33%） | 4/5（80%） | 4/35（11%） |
| 冷蔵庫 | ほか25社 | 35/62（56%） | 35/40（88%） | 77/242（32%） |
| エアコン | 日立 | 109/188（58%） | 109/111（98%） | 233/741（31%） |
| エアコン | パナソニック | 125/154（81%） | 125/125（100%） | 286/525（54%） |
| エアコン | ダイキン工業 | 125/155（81%） | 125/125（100%） | 272/495（55%） |
| エアコン | 三菱電機 | 133/157（85%） | 133/135（99%） | 319/473（67%） |
| エアコン | ゼネラル | 81/94（86%） | 81/87（93%） | 190/262（73%） |
| エアコン | 東芝 | 40/72（56%） | 40/44（91%） | 97/250（39%） |
| エアコン | シャープ | 44/58（76%） | 44/46（96%） | 94/182（52%） |
| エアコン | コロナ | 37/39（95%） | 37/37（100%） | 87/108（81%） |
| エアコン | 三菱重工 | 17/24（71%） | 17/19（89%） | 30/61（49%） |
| エアコン | Haier | 7/10（70%） | 7/7（100%） | 15/44（34%） |
| エアコン | ほか7社 | 41/49（84%） | 41/43（95%） | 91/143（64%） |
| テレビ | TCL | 39/58（67%） | 38/40（95%） | 75/262（29%） |
| テレビ | ハイセンス | 34/60（57%） | 34/43（79%） | 74/212（35%） |
| テレビ | 東芝 | 60/73（82%） | 59/66（89%） | 118/148（80%） |
| テレビ | シャープ | 41/45（91%） | 39/42（93%） | 95/119（80%） |
| テレビ | パナソニック | 19/28（68%） | 19/20（95%） | 58/116（50%） |
| テレビ | ＬＧ | 8/21（38%） | 8/9（89%） | 22/97（23%） |
| テレビ | ソニー | 29/31（94%） | 29/31（94%） | 71/72（99%） |
| テレビ | APEX、QUALL | 3/7（43%） | 3/5（60%） | 9/34（26%） |
| テレビ | ORION | 5/8（62%） | 5/5（100%） | 11/34（32%） |
| テレビ | iFFALCON | 0/5（0%） | — | 0/30（0%） |
| テレビ | ほか21社 | 17/34（50%） | 17/18（94%） | 38/136（28%） |
| 冷凍庫 | Haier | 15/21（71%） | 15/18（83%） | 32/49（65%） |
| 冷凍庫 | アイリスオーヤマ | 21/23（91%） | 21/21（100%） | 30/41（73%） |
| 冷凍庫 | ＡＱＵＡ | 8/10（80%） | 8/9（89%） | 19/38（50%） |
| 冷凍庫 | MAXZEN | 9/13（69%） | 9/10（90%） | 14/26（54%） |
| 冷凍庫 | 三ツ星貿易 | 4/4（100%） | 4/4（100%） | 12/19（63%） |
| 冷凍庫 | 山善 | 2/5（40%） | 2/2（100%） | 7/16（44%） |
| 冷凍庫 | COMFEE | 0/1（0%） | — | 0/14（0%） |
| 冷凍庫 | Abitelax / Elabitax | 3/4（75%） | 3/3（100%） | 8/11（73%） |
| 冷凍庫 | ウィンコド | 0/2（0%） | — | 5/11（45%） |
| 冷凍庫 | NAFCO | 0/2（0%） | — | 0/10（0%） |
| 冷凍庫 | ほか21社 | 26/33（79%） | 26/26（100%） | 52/83（63%） |
| 炊飯器 | アイリスオーヤマ | 15/33（45%） | 15/16（94%） | 33/101（33%） |
| 炊飯器 | タイガー魔法瓶 | 33/39（85%） | 33/34（97%） | 64/91（70%） |
| 炊飯器 | ZOJIRUSHI | 34/34（100%） | 34/34（100%） | 64/69（93%） |
| 炊飯器 | 東芝 | 12/12（100%） | 12/12（100%） | 39/40（98%） |
| 炊飯器 | パナソニック | 12/13（92%） | 12/12（100%） | 23/26（88%） |
| 炊飯器 | 山善 | 4/5（80%） | 4/4（100%） | 11/22（50%） |
| 炊飯器 | 三菱電機 | 6/6（100%） | 6/6（100%） | 18/18（100%） |
| 炊飯器 | ニトリ | 2/2（100%） | 2/2（100%） | 3/8（38%） |
| 炊飯器 | シャープ | 4/4（100%） | 4/4（100%） | 6/6（100%） |
| 炊飯器 | ツインバード | 3/3（100%） | 3/3（100%） | 5/6（83%） |
| 炊飯器 | ほか8社 | 8/9（89%） | 8/9（89%） | 16/18（89%） |
| 電子レンジ | アイリスオーヤマ | 16/24（67%） | 16/16（100%） | 27/94（29%） |
| 電子レンジ | 東芝 | 22/23（96%） | 21/22（95%） | 49/57（86%） |
| 電子レンジ | シャープ | 19/20（95%） | 19/20（95%） | 42/49（86%） |
| 電子レンジ | 山善 | 3/7（43%） | 3/3（100%） | 21/49（43%） |
| 電子レンジ | パナソニック | 15/16（94%） | 15/15（100%） | 24/35（69%） |
| 電子レンジ | ニトリ | 0/3（0%） | — | 4/27（15%） |
| 電子レンジ | 日立 | 8/9（89%） | 8/9（89%） | 17/21（81%） |
| 電子レンジ | Haier | 2/2（100%） | 2/2（100%） | 14/14（100%） |
| 電子レンジ | ツインバード | 2/5（40%） | 2/2（100%） | 3/13（23%） |
| 電子レンジ | MAXZEN | 3/6（50%） | 3/3（100%） | 5/11（45%） |
| 電子レンジ | ほか14社 | 18/21（86%） | 18/18（100%） | 34/51（67%） |
| 温水洗浄便座 | TOTO | 21/25（84%） | 21/22（95%） | 39/66（59%） |
| 温水洗浄便座 | ＬＩＸＩＬ | 15/17（88%） | 15/15（100%） | 36/41（88%） |
| 温水洗浄便座 | パナソニック | 8/11（73%） | 8/8（100%） | 23/30（77%） |
| 温水洗浄便座 | 東芝 | 9/10（90%） | 9/9（100%） | 17/28（61%） |
| 温水洗浄便座 | アサヒ衛陶 | 5/5（100%） | 5/5（100%） | 11/14（79%） |
| 温水洗浄便座 | ジャニス | 5/5（100%） | 5/5（100%） | 10/14（71%） |
| 温水洗浄便座 | Haier | 1/1（100%） | 1/1（100%） | 5/7（71%） |
| 温水洗浄便座 | SANEI | 5/5（100%） | 5/5（100%） | 7/7（100%） |
| 温水洗浄便座 | さつき株式会社 | 1/1（100%） | 1/1（100%） | 2/2（100%） |
| 温水洗浄便座 | Kirei PLUS | 1/1（100%） | 1/1（100%） | 1/1（100%） |
| 温水洗浄便座 | ほか1社 | — | — | 0/1（0%） |
| シーリングライト | ドウシシャ | 30/63（48%） | 30/30（100%） | 77/322（24%） |
| シーリングライト | パナソニック | 110/116（95%） | 110/110（100%） | 262/293（89%） |
| シーリングライト | アイリスオーヤマ | 72/83（87%） | 71/74（96%） | 164/218（75%） |
| シーリングライト | 東芝 | 57/73（78%） | 57/58（98%） | 128/214（60%） |
| シーリングライト | ホタルクス | 55/63（87%） | 55/56（98%） | 100/166（60%） |
| シーリングライト | TAKIZUMI | 39/47（83%） | 38/39（97%） | 93/133（70%） |
| シーリングライト | OHM | 38/40（95%） | 38/38（100%） | 88/113（78%） |
| シーリングライト | 日立 | 0/14（0%） | — | 1/103（1%） |
| シーリングライト | オーデリック | 20/25（80%） | 20/20（100%） | 64/91（70%） |
| シーリングライト | 大光電機 | 22/24（92%） | 22/22（100%） | 60/81（74%） |
| シーリングライト | ほか18社 | 49/68（72%） | 48/48（100%） | 133/281（47%） |
| 食洗機 | パナソニック | 8/11（73%） | 8/8（100%） | 10/23（43%） |
| 食洗機 | AQUA | 2/4（50%） | 2/2（100%） | 3/7（43%） |
| 洗濯機 | AQUA | 13/19（68%） | 13/13（100%） | 45/107（42%） |
| 洗濯機 | パナソニック | 20/26（77%） | 20/21（95%） | 39/53（74%） |
| 洗濯機 | 東芝 | 16/21（76%） | 16/19（84%） | 36/50（72%） |
| 洗濯機 | シャープ | 17/17（100%） | 17/17（100%） | 38/45（84%） |
| 洗濯機 | ハイアール | 8/12（67%） | 8/9（89%） | 23/35（66%） |
| 洗濯機 | ハイセンス | 9/12（75%） | 9/11（82%） | 17/23（74%） |
| 衣類乾燥除湿機 | シャープ | 11/13（85%） | 11/11（100%） | 13/18（72%） |
| 衣類乾燥除湿機 | コロナ | 4/4（100%） | 4/4（100%） | 7/9（78%） |
| 衣類乾燥除湿機 | パナソニック | 5/5（100%） | 5/5（100%） | 6/9（67%） |
| エコキュート | ダイキン工業 | 71/72（99%） | 71/71（100%） | 166/179（93%） |
| エコキュート | パナソニック | 55/56（98%） | 55/55（100%） | 127/143（89%） |
| エコキュート | 三菱電機 | 42/45（93%） | 42/43（98%） | 73/99（74%） |
| エコキュート | コロナ | 25/25（100%） | 25/25（100%） | 63/76（83%） |
| エコキュート | 日立 | 28/28（100%） | 28/28（100%） | 56/64（88%） |
| エコキュート | 長府製作所 | 13/20（65%） | 13/13（100%） | 32/64（50%） |
| エコキュート | セキスイ | 0/1（0%） | — | 0/12（0%） |
| エコキュート | ハウステック | 0/4（0%） | — | 0/10（0%） |
| エコキュート | ユノカ | 0/1（0%） | — | 0/8（0%） |
| エコキュート | Takara standard | 0/1（0%） | — | 0/6（0%） |
| エコキュート | ほか1社 | 2/2（100%） | 2/2（100%） | 4/4（100%） |
| LED電球 | OHM | 66/70（94%） | 66/67（99%） | 195/223（87%） |
| LED電球 | アイリスオーヤマ | 63/63（100%） | 63/63（100%） | 125/125（100%） |
| LED電球 | 東芝 | 37/38（97%） | 37/37（100%） | 78/87（90%） |
| LED電球 | NVC | 28/28（100%） | 28/28（100%） | 52/63（83%） |
| LED電球 | パナソニック | 23/23（100%） | 23/23（100%） | 57/57（100%） |
| LED電球 | ニトリ | 7/14（50%） | 7/8（88%） | 11/45（24%） |
| LED電球 | MAXZEN | 0/5（0%） | — | 0/25（0%） |
| LED電球 | LightBank | — | — | 0/14（0%） |
| LED電球 | STYLED | 7/7（100%） | 7/7（100%） | 10/10（100%） |
| LED電球 | Abitelax / Elabitax | 0/3（0%） | — | 0/9（0%） |
| LED電球 | ほか7社 | 2/4（50%） | 2/2（100%） | 14/24（58%） |
| ガステーブル | リンナイ | 35/36（97%） | 35/35（100%） | 76/102（75%） |
| ガステーブル | パロマ | 8/10（80%） | 8/8（100%） | 12/24（50%） |

## 推移（新しい順、30回分）

| 日付 | 今日取れた | 価格あり | 429 | 所要時間 |
|---|---|---|---|---|
| 2026-12-30 | 2,746/3,550（77%） | 6,165/11,153（55%） | 58 | 227分 |
| 2026-12-29 | 2,807/3,585（78%） | 6,164/11,153（55%） | 64 | 220分 |
| 2026-12-28 | 2,809/3,619（78%） | 6,139/11,153（55%） | 68 | 240分 |
| 2026-12-27 | 2,715/3,515（77%） | 6,122/11,153（55%） | 55 | 213分 |
| 2026-12-26 | 2,752/3,533（78%） | 6,065/11,153（54%） | 23 | 194分 |
| 2026-12-25 | 2,926/3,704（79%） | 5,919/11,153（53%） | 25 | 194分 |
| 2026-12-24 | 2,553/3,316（77%） | 5,708/11,214（51%） | 44 | 197分 |
| 2026-12-22 | 2,496/3,248（77%） | 5,439/11,174（49%） | 35 | 185分 |
| 2026-12-21 | 2,410/3,122（77%） | 5,111/11,017（46%） | 46 | 191分 |
| 2026-12-20 | 2,778/3,505（79%） | 4,555/10,897（42%） | 111 | 274分 |
| 2026-12-19 | 2,409/3,146（77%） | 3,775/10,783（35%） | 69 | 221分 |
| 2026-12-18 | 3,020/3,738（81%） | 3,048/10,016（30%） | 43 | 223分 |
| 2026-12-17 | 2,391/3,065（78%） | 2,399/8,915（27%） | 54 | 253分 |
| 2026-12-16 | 1,799/2,449（73%） | 1,806/8,718（21%） | 22 | 138分 |

<!-- data: [{"date":"2026-12-30","minutes":227,"n429":58,"timeout":false,"rotated":"2026-12-29","thin":3,"genres":{"reizouko":{"checked":369,"found":215,"error":0,"recent":234,"recent_found":212,"total":1387,"fresh":470},"aircon":{"checked":1000,"found":759,"error":0,"recent":779,"recent_found":759,"total":3284,"fresh":1714},"tv":{"checked":370,"found":255,"error":0,"recent":279,"recent_found":251,"total":1260,"fresh":571},"freezer":{"checked":118,"found":88,"error":0,"recent":93,"recent_found":88,"total":318,"fresh":179},"rice":{"checked":160,"found":133,"error":0,"recent":136,"recent_found":133,"total":405,"fresh":282},"microwave":{"checked":136,"found":108,"error":0,"recent":110,"recent_found":107,"total":421,"fresh":240},"toilet":{"checked":81,"found":71,"error":0,"recent":72,"recent_found":71,"total":211,"fresh":151},"light":{"checked":616,"found":492,"error":0,"recent":495,"recent_found":489,"total":2015,"fresh":1170},"dishwasher":{"checked":15,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":107,"found":83,"error":0,"recent":90,"recent_found":83,"total":313,"fresh":198},"dehumidifier":{"checked":22,"found":20,"error":0,"recent":20,"recent_found":20,"total":36,"fresh":26},"ecocute":{"checked":255,"found":236,"error":0,"recent":237,"recent_found":236,"total":665,"fresh":521},"bulb":{"checked":255,"found":233,"error":0,"recent":235,"recent_found":233,"total":682,"fresh":542},"gasstove":{"checked":46,"found":43,"error":0,"recent":43,"recent_found":43,"total":126,"fresh":88}}},{"date":"2026-12-29","minutes":220,"n429":64,"timeout":false,"rotated":"2026-12-28","thin":3,"genres":{"reizouko":{"checked":355,"found":206,"error":0,"recent":223,"recent_found":202,"total":1387,"fresh":469},"aircon":{"checked":1010,"found":774,"error":0,"recent":795,"recent_found":772,"total":3284,"fresh":1716},"tv":{"checked":370,"found":253,"error":0,"recent":275,"recent_found":250,"total":1260,"fresh":570},"freezer":{"checked":118,"found":93,"error":0,"recent":97,"recent_found":92,"total":318,"fresh":181},"rice":{"checked":152,"found":133,"error":0,"recent":134,"recent_found":130,"total":405,"fresh":281},"microwave":{"checked":146,"found":114,"error":0,"recent":113,"recent_found":109,"total":421,"fresh":240},"toilet":{"checked":82,"found":74,"error":0,"recent":72,"recent_found":71,"total":211,"fresh":151},"light":{"checked":645,"found":525,"error":0,"recent":525,"recent_found":518,"total":2015,"fresh":1165},"dishwasher":{"checked":11,"found":9,"error":0,"recent":9,"recent_found":9,"total":30,"fresh":13},"washer":{"checked":118,"found":98,"error":0,"recent":103,"recent_found":97,"total":313,"fresh":200},"dehumidifier":{"checked":21,"found":20,"error":0,"recent":19,"recent_found":19,"total":36,"fresh":26},"ecocute":{"checked":270,"found":239,"error":0,"recent":240,"recent_found":239,"total":665,"fresh":522},"bulb":{"checked":236,"found":223,"error":0,"recent":224,"recent_found":222,"total":682,"fresh":542},"gasstove":{"checked":51,"found":46,"error":0,"recent":37,"recent_found":37,"total":126,"fresh":88}}},{"date":"2026-12-28","minutes":240,"n429":68,"timeout":false,"rotated":"2026-12-27","thin":3,"genres":{"reizouko":{"checked":366,"found":217,"error":0,"recent":238,"recent_found":217,"total":1387,"fresh":471},"aircon":{"checked":978,"found":739,"error":0,"recent":759,"recent_found":737,"total":3284,"fresh":1718},"tv":{"checked":411,"found":281,"error":0,"recent":305,"recent_found":280,"total":1260,"fresh":570},"freezer":{"checked":112,"found":90,"error":0,"recent":95,"recent_found":90,"total":318,"fresh":181},"rice":{"checked":142,"found":118,"error":0,"recent":124,"recent_found":117,"total":405,"fresh":278},"microwave":{"checked":148,"found":112,"error":0,"recent":120,"recent_found":112,"total":421,"fresh":235},"toilet":{"checked":76,"found":69,"error":0,"recent":69,"recent_found":68,"total":211,"fresh":148},"light":{"checked":640,"found":516,"error":0,"recent":503,"recent_found":495,"total":2015,"fresh":1158},"dishwasher":{"checked":15,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":112,"found":95,"error":0,"recent":101,"recent_found":95,"total":313,"fresh":200},"dehumidifier":{"checked":18,"found":15,"error":0,"recent":17,"recent_found":15,"total":36,"fresh":24},"ecocute":{"checked":257,"found":235,"error":0,"recent":236,"recent_found":235,"total":665,"fresh":522},"bulb":{"checked":295,"found":268,"error":0,"recent":270,"recent_found":268,"total":682,"fresh":542},"gasstove":{"checked":49,"found":42,"error":0,"recent":34,"recent_found":34,"total":126,"fresh":79}}},{"date":"2026-12-27","minutes":213,"n429":55,"timeout":false,"rotated":"2026-12-26","thin":3,"genres":{"reizouko":{"checked":367,"found":217,"error":0,"recent":234,"recent_found":217,"total":1387,"fresh":475},"aircon":{"checked":1000,"found":766,"error":0,"recent":775,"recent_found":755,"total":3284,"fresh":1720},"tv":{"checked":371,"found":256,"error":0,"recent":274,"recent_found":253,"total":1260,"fresh":575},"freezer":{"checked":115,"found":91,"error":0,"recent":91,"recent_found":89,"total":318,"fresh":181},"rice":{"checked":153,"found":132,"error":0,"recent":134,"recent_found":129,"total":405,"fresh":278},"microwave":{"checked":118,"found":92,"error":0,"recent":98,"recent_found":92,"total":421,"fresh":235},"toilet":{"checked":82,"found":69,"error":0,"recent":70,"recent_found":69,"total":211,"fresh":147},"light":{"checked":614,"found":476,"error":0,"recent":451,"recent_found":446,"total":2015,"fresh":1137},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":120,"found":98,"error":0,"recent":103,"recent_found":98,"total":313,"fresh":200},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":19,"recent_found":18,"total":36,"fresh":24},"ecocute":{"checked":254,"found":232,"error":0,"recent":231,"recent_found":231,"total":665,"fresh":522},"bulb":{"checked":239,"found":216,"error":0,"recent":217,"recent_found":215,"total":682,"fresh":543},"gasstove":{"checked":48,"found":41,"error":0,"recent":27,"recent_found":27,"total":126,"fresh":72}}},{"date":"2026-12-26","minutes":194,"n429":23,"timeout":false,"rotated":"2026-12-25","thin":3,"genres":{"reizouko":{"checked":348,"found":211,"error":0,"recent":225,"recent_found":210,"total":1387,"fresh":475},"aircon":{"checked":999,"found":749,"error":0,"recent":752,"recent_found":736,"total":3284,"fresh":1711},"tv":{"checked":362,"found":249,"error":0,"recent":261,"recent_found":244,"total":1260,"fresh":574},"freezer":{"checked":107,"found":84,"error":0,"recent":87,"recent_found":84,"total":318,"fresh":179},"rice":{"checked":151,"found":135,"error":0,"recent":135,"recent_found":131,"total":405,"fresh":275},"microwave":{"checked":130,"found":103,"error":0,"recent":105,"recent_found":103,"total":421,"fresh":236},"toilet":{"checked":90,"found":78,"error":0,"recent":77,"recent_found":76,"total":211,"fresh":148},"light":{"checked":639,"found":514,"error":0,"recent":490,"recent_found":485,"total":2015,"fresh":1108},"dishwasher":{"checked":16,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":121,"found":102,"error":0,"recent":106,"recent_found":102,"total":313,"fresh":201},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":24},"ecocute":{"checked":233,"found":216,"error":0,"recent":206,"recent_found":205,"total":665,"fresh":521},"bulb":{"checked":277,"found":247,"error":0,"recent":168,"recent_found":167,"total":682,"fresh":542},"gasstove":{"checked":38,"found":34,"error":0,"recent":24,"recent_found":24,"total":126,"fresh":58}}},{"date":"2026-12-25","minutes":194,"n429":25,"timeout":false,"rotated":"2026-12-24","thin":3,"genres":{"reizouko":{"checked":379,"found":232,"error":0,"recent":240,"recent_found":227,"total":1387,"fresh":474},"aircon":{"checked":1035,"found":799,"error":0,"recent":762,"recent_found":749,"total":3284,"fresh":1702},"tv":{"checked":405,"found":285,"error":0,"recent":288,"recent_found":269,"total":1260,"fresh":571},"freezer":{"checked":118,"found":98,"error":0,"recent":96,"recent_found":91,"total":318,"fresh":179},"rice":{"checked":157,"found":133,"error":0,"recent":137,"recent_found":133,"total":405,"fresh":272},"microwave":{"checked":156,"found":126,"error":0,"recent":129,"recent_found":124,"total":421,"fresh":236},"toilet":{"checked":77,"found":72,"error":0,"recent":70,"recent_found":70,"total":211,"fresh":146},"light":{"checked":655,"found":529,"error":0,"recent":501,"recent_found":494,"total":2015,"fresh":1079},"dishwasher":{"checked":14,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":137,"found":114,"error":0,"recent":118,"recent_found":113,"total":313,"fresh":202},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":270,"found":251,"error":0,"recent":181,"recent_found":181,"total":665,"fresh":510},"bulb":{"checked":239,"found":222,"error":0,"recent":157,"recent_found":157,"total":682,"fresh":462},"gasstove":{"checked":40,"found":34,"error":0,"recent":26,"recent_found":26,"total":126,"fresh":48}}},{"date":"2026-12-24","minutes":197,"n429":44,"timeout":false,"rotated":"2026-12-23","thin":3,"genres":{"reizouko":{"checked":343,"found":207,"error":0,"recent":214,"recent_found":201,"total":1408,"fresh":486},"aircon":{"checked":984,"found":744,"error":0,"recent":705,"recent_found":694,"total":3284,"fresh":1654},"tv":{"checked":350,"found":241,"error":0,"recent":242,"recent_found":226,"total":1260,"fresh":559},"freezer":{"checked":95,"found":74,"error":0,"recent":74,"recent_found":70,"total":328,"fresh":174},"rice":{"checked":161,"found":135,"error":0,"recent":134,"recent_found":130,"total":433,"fresh":290},"microwave":{"checked":130,"found":99,"error":0,"recent":95,"recent_found":91,"total":423,"fresh":235},"toilet":{"checked":75,"found":66,"error":0,"recent":64,"recent_found":64,"total":211,"fresh":144},"light":{"checked":578,"found":449,"error":0,"recent":418,"recent_found":411,"total":2015,"fresh":1049},"dishwasher":{"checked":13,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":107,"found":88,"error":0,"recent":86,"recent_found":84,"total":313,"fresh":202},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":227,"found":210,"error":0,"recent":137,"recent_found":137,"total":665,"fresh":440},"bulb":{"checked":196,"found":180,"error":0,"recent":105,"recent_found":104,"total":682,"fresh":397},"gasstove":{"checked":36,"found":31,"error":0,"recent":16,"recent_found":16,"total":126,"fresh":40}}},{"date":"2026-12-22","minutes":185,"n429":35,"timeout":false,"rotated":"2026-12-22","thin":3,"genres":{"reizouko":{"checked":344,"found":205,"error":0,"recent":206,"recent_found":200,"total":1402,"fresh":481},"aircon":{"checked":923,"found":695,"error":0,"recent":635,"recent_found":628,"total":3284,"fresh":1606},"tv":{"checked":361,"found":264,"error":0,"recent":261,"recent_found":251,"total":1240,"fresh":545},"freezer":{"checked":127,"found":98,"error":0,"recent":95,"recent_found":92,"total":328,"fresh":173},"rice":{"checked":148,"found":120,"error":0,"recent":112,"recent_found":109,"total":430,"fresh":287},"microwave":{"checked":144,"found":117,"error":0,"recent":112,"recent_found":111,"total":417,"fresh":227},"toilet":{"checked":70,"found":60,"error":0,"recent":57,"recent_found":56,"total":211,"fresh":143},"light":{"checked":574,"found":448,"error":0,"recent":412,"recent_found":406,"total":2012,"fresh":1027},"dishwasher":{"checked":17,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":116,"found":97,"error":0,"recent":95,"recent_found":93,"total":313,"fresh":198},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":25},"ecocute":{"checked":190,"found":172,"error":0,"recent":110,"recent_found":110,"total":664,"fresh":368},"bulb":{"checked":184,"found":164,"error":0,"recent":77,"recent_found":77,"total":681,"fresh":321},"gasstove":{"checked":28,"found":25,"error":0,"recent":0,"recent_found":0,"total":126,"fresh":25}}},{"date":"2026-12-21","minutes":191,"n429":46,"timeout":false,"rotated":"2026-12-21","thin":3,"genres":{"reizouko":{"checked":353,"found":219,"error":0,"recent":211,"recent_found":207,"total":1402,"fresh":477},"aircon":{"checked":925,"found":706,"error":0,"recent":640,"recent_found":636,"total":3277,"fresh":1539},"tv":{"checked":332,"found":233,"error":0,"recent":218,"recent_found":211,"total":1240,"fresh":532},"freezer":{"checked":102,"found":78,"error":0,"recent":75,"recent_found":74,"total":328,"fresh":168},"rice":{"checked":144,"found":125,"error":0,"recent":94,"recent_found":92,"total":421,"fresh":276},"microwave":{"checked":132,"found":102,"error":0,"recent":67,"recent_found":67,"total":417,"fresh":222},"toilet":{"checked":76,"found":68,"error":0,"recent":46,"recent_found":46,"total":211,"fresh":141},"light":{"checked":570,"found":452,"error":0,"recent":279,"recent_found":275,"total":2002,"fresh":985},"dishwasher":{"checked":12,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":106,"found":90,"error":0,"recent":70,"recent_found":69,"total":313,"fresh":195},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":17,"recent_found":17,"total":36,"fresh":23},"ecocute":{"checked":211,"found":182,"error":0,"recent":89,"recent_found":89,"total":659,"fresh":306},"bulb":{"checked":139,"found":127,"error":0,"recent":61,"recent_found":61,"total":681,"fresh":234}}},{"date":"2026-12-20","minutes":274,"n429":111,"timeout":false,"rotated":"2026-12-20","thin":true,"genres":{"reizouko":{"checked":413,"found":279,"error":0,"recent":260,"recent_found":255,"total":1402,"fresh":465},"aircon":{"checked":1069,"found":847,"error":0,"recent":612,"recent_found":607,"total":3277,"fresh":1469},"tv":{"checked":426,"found":314,"error":0,"recent":242,"recent_found":234,"total":1240,"fresh":510},"freezer":{"checked":128,"found":108,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":164},"rice":{"checked":175,"found":155,"error":0,"recent":118,"recent_found":116,"total":421,"fresh":243},"microwave":{"checked":145,"found":115,"error":0,"recent":90,"recent_found":88,"total":417,"fresh":187},"toilet":{"checked":77,"found":70,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":119},"light":{"checked":592,"found":472,"error":0,"recent":329,"recent_found":325,"total":1882,"fresh":808},"dishwasher":{"checked":14,"found":11,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":122,"found":111,"error":0,"recent":89,"recent_found":88,"total":313,"fresh":174},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":22},"ecocute":{"checked":170,"found":149,"error":0,"recent":76,"recent_found":76,"total":659,"fresh":213},"bulb":{"checked":154,"found":129,"error":0,"recent":35,"recent_found":35,"total":681,"fresh":168}}},{"date":"2026-12-19","minutes":221,"n429":69,"timeout":false,"rotated":"2026-12-19","thin":true,"genres":{"reizouko":{"checked":412,"found":271,"error":0,"recent":251,"recent_found":245,"total":1402,"fresh":441},"aircon":{"checked":984,"found":766,"error":0,"recent":537,"recent_found":533,"total":3216,"fresh":1230},"tv":{"checked":361,"found":258,"error":0,"recent":192,"recent_found":186,"total":1229,"fresh":430},"freezer":{"checked":117,"found":93,"error":0,"recent":65,"recent_found":64,"total":328,"fresh":150},"rice":{"checked":139,"found":119,"error":0,"recent":92,"recent_found":90,"total":420,"fresh":204},"microwave":{"checked":117,"found":97,"error":0,"recent":76,"recent_found":76,"total":417,"fresh":160},"toilet":{"checked":83,"found":72,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":99},"light":{"checked":552,"found":418,"error":0,"recent":299,"recent_found":297,"total":1841,"fresh":662},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":118,"found":100,"error":0,"recent":64,"recent_found":63,"total":313,"fresh":151},"dehumidifier":{"checked":19,"found":17,"error":0,"recent":16,"recent_found":15,"total":36,"fresh":21},"ecocute":{"checked":134,"found":112,"error":0,"recent":44,"recent_found":44,"total":659,"fresh":140},"bulb":{"checked":96,"found":75,"error":0,"recent":0,"recent_found":0,"total":681,"fresh":75}}},{"date":"2026-12-18","minutes":223,"n429":43,"timeout":false,"rotated":"2026-12-18","genres":{"reizouko":{"checked":539,"found":409,"error":0,"recent":398,"recent_found":392,"total":1402,"fresh":415},"aircon":{"checked":1233,"found":994,"error":0,"recent":782,"recent_found":778,"total":3216,"fresh":998},"tv":{"checked":457,"found":353,"error":0,"recent":281,"recent_found":275,"total":1217,"fresh":359},"freezer":{"checked":144,"found":119,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":121},"rice":{"checked":191,"found":172,"error":0,"recent":132,"recent_found":129,"total":415,"fresh":175},"microwave":{"checked":164,"found":138,"error":0,"recent":116,"recent_found":115,"total":417,"fresh":139},"toilet":{"checked":90,"found":78,"error":0,"recent":55,"recent_found":55,"total":211,"fresh":78},"light":{"checked":663,"found":537,"error":0,"recent":403,"recent_found":398,"total":1839,"fresh":542},"dishwasher":{"checked":17,"found":12,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":129,"found":115,"error":0,"recent":90,"recent_found":89,"total":313,"fresh":116},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":18,"recent_found":18,"total":36,"fresh":19},"ecocute":{"checked":90,"found":74,"error":0,"recent":0,"recent_found":0,"total":592,"fresh":74}}},{"date":"2026-12-17","minutes":253,"n429":54,"timeout":false,"rotated":"2026-12-17","genres":{"reizouko":{"checked":545,"found":408,"error":0,"recent":395,"recent_found":394,"total":1375,"fresh":409},"aircon":{"checked":1007,"found":782,"error":0,"recent":586,"recent_found":584,"total":2930,"fresh":784},"tv":{"checked":384,"found":280,"error":0,"recent":211,"recent_found":209,"total":1170,"fresh":282},"freezer":{"checked":112,"found":94,"error":0,"recent":73,"recent_found":71,"total":296,"fresh":96},"rice":{"checked":152,"found":131,"error":0,"recent":81,"recent_found":80,"total":404,"fresh":132},"microwave":{"checked":138,"found":116,"error":0,"recent":74,"recent_found":74,"total":384,"fresh":116},"toilet":{"checked":62,"found":57,"error":0,"recent":38,"recent_found":38,"total":200,"fresh":57},"light":{"checked":522,"found":404,"error":0,"recent":256,"recent_found":256,"total":1777,"fresh":404},"dishwasher":{"checked":13,"found":11,"error":0,"recent":9,"recent_found":9,"total":30,"fresh":11},"washer":{"checked":109,"found":90,"error":0,"recent":55,"recent_found":55,"total":313,"fresh":90},"dehumidifier":{"checked":21,"found":18,"error":0,"recent":10,"recent_found":10,"total":36,"fresh":18}}},{"date":"2026-12-16","minutes":138,"n429":22,"timeout":false,"genres":{"reizouko":{"checked":517,"found":393,"error":0,"recent":380,"recent_found":378,"total":1369,"fresh":395},"aircon":{"checked":825,"found":599,"error":0,"recent":368,"recent_found":368,"total":2923,"fresh":599},"tv":{"checked":301,"found":209,"error":0,"recent":125,"recent_found":123,"total":1159,"fresh":211},"freezer":{"checked":91,"found":72,"error":0,"recent":47,"recent_found":45,"total":286,"fresh":74},"rice":{"checked":104,"found":81,"error":0,"recent":30,"recent_found":29,"total":388,"fresh":82},"microwave":{"checked":101,"found":74,"error":0,"recent":34,"recent_found":34,"total":378,"fresh":74},"toilet":{"checked":47,"found":39,"error":0,"recent":15,"recent_found":15,"total":191,"fresh":39},"light":{"checked":381,"found":258,"error":0,"recent":112,"recent_found":112,"total":1756,"fresh":258},"dishwasher":{"checked":12,"found":9,"error":0,"recent":1,"recent_found":1,"total":30,"fresh":9},"washer":{"checked":59,"found":55,"error":0,"recent":15,"recent_found":15,"total":209,"fresh":55},"dehumidifier":{"checked":11,"found":10,"error":0,"recent":0,"recent_found":0,"total":29,"fresh":10}}}] -->
