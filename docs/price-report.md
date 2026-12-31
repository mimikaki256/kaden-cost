# 価格の定期取得の要約

`scripts/fetch_prices.py` が定期取得のたびに自動で書き換える（手で編集しない）。

- 「今日取れた」：その日に調べた機種のうち、価格が取れた機種。価格が取れていない機種は週1回だけ調べるため、日によって調べる機種が違う
- 「価格あり」：全機種のうち、7日以内の価格がある機種（サイトに価格が載る機種）
- 「最近あった機種」：調べる前の時点で14日以内の価格があった機種。ここが下がったら、照合や API の不調を疑う

## 2026-12-31

- 今日取れた：2,781/3,572（78%）
- 価格あり：6,179/11,151（55%）
- 所要時間：219分／429（利用制限）：54回／エラーで調べられなかった機種：0

### 前回から大きく変わった点

前回は 2026-12-30。

- 調べる機種が多いため、価格が取れている機種も2日おきに調べた（調べた機種数が前回より減る）
- 価格の急変（直前の価格から30%以上）：6機種

| ジャンル | 型番 | 直前の価格 | 今日 | 変化 | 今日の商品名 |
|---|---|---|---|---|---|
| エアコン | MSZ-ZY2526 | 166,051円（2026-12-28） | 326,480円 | +97% | 【無料長期保証】三菱電機 エアコン 8畳 霧ヶ峰ZYシリーズ ムーブアイ お掃除簡単 さらっと除湿冷房 MSZ-ZY25 |
| エアコン | MSZ-ZY5626S | 221,890円（2026-12-28） | 397,980円 | +79% | 【無料長期保証】三菱電機 エアコン 18畳 霧ヶ峰ZYシリーズ ムーブアイ お掃除簡単 さらっと除湿冷房 MSZ-ZY5 |
| LED電球 | LDA4D-GAG27 | 279円（2026-12-28） | 413円 | +48% | オーム電機 LED電球 E26 40形相当 全方向 昼光色 [品番]06-4342 LDA4D-G AG27 |
| テレビ | 4T-C70EN1 | 153,000円（2026-12-28） | 223,000円 | +46% | 【生産終了品・新品】シャープ 70V型 4K 液晶 テレビ AQUOS 4T-C70EN1 N-Blackパネル 倍速液 |
| 食洗機 | NP-TH4 | 88,220円（2026-12-30） | 121,828円 | +38% | パナソニック(Panasonic) NP-TH4-C（サンディベージュ）食器洗い乾燥機 5人用 食洗機 |
| テレビ | 4T-C55GN2 | 124,950円（2026-12-28） | 166,270円 | +33% | シャープ テレビ51型〜55型 4T-C55GN2 AQUOS 4K テレビ TV |

### ジャンル別

| ジャンル | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|
| 冷蔵庫 | 204/347（59%） | 202/225（90%） | 472/1,387（34%） |
| エアコン | 723/974（74%） | 723/744（97%） | 1,715/3,284（52%） |
| テレビ | 279/396（70%） | 275/303（91%） | 575/1,260（46%） |
| 冷凍庫 | 86/108（80%） | 85/91（93%） | 180/318（57%） |
| 炊飯器 | 120/140（86%） | 119/122（98%） | 283/405（70%） |
| 電子レンジ | 116/148（78%） | 115/121（95%） | 242/421（57%） |
| 温水洗浄便座 | 64/73（88%） | 63/64（98%） | 152/211（72%） |
| シーリングライト | 535/661（81%） | 532/539（99%） | 1,172/2,013（58%） |
| 食洗機 | 11/14（79%） | 11/11（100%） | 13/30（43%） |
| 洗濯機 | 97/122（80%） | 97/105（92%） | 198/313（63%） |
| 衣類乾燥除湿機 | 16/19（84%） | 16/18（89%） | 26/36（72%） |
| エコキュート | 232/250（93%） | 232/233（100%） | 521/665（78%） |
| LED電球 | 249/266（94%） | 249/251（99%） | 542/682（79%） |
| ガステーブル | 49/54（91%） | 49/49（100%） | 88/126（70%） |

### 区分別

| ジャンル | 区分 | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 〜200L（一人暮らし） | 65/112（58%） | 65/73（89%） | 173/425（41%） |
| 冷蔵庫 | 201〜350L（1〜2人） | 45/69（65%） | 44/47（94%） | 90/244（37%） |
| 冷蔵庫 | 351〜450L（2〜3人） | 35/55（64%） | 35/37（95%） | 75/210（36%） |
| 冷蔵庫 | 451〜550L（3〜4人） | 42/82（51%） | 41/51（80%） | 99/364（27%） |
| 冷蔵庫 | 551L〜（4人以上） | 17/29（59%） | 17/17（100%） | 35/144（24%） |
| エアコン | 2.2kW（おもに6畳用） | 98/142（69%） | 98/104（94%） | 240/478（50%） |
| エアコン | 2.5kW（おもに8畳用） | 114/155（74%） | 114/117（97%） | 230/461（50%） |
| エアコン | 2.8kW（おもに10畳用） | 111/152（73%） | 111/115（97%） | 263/526（50%） |
| エアコン | 3.6kW（おもに12畳用） | 63/85（74%） | 63/65（97%） | 151/284（53%） |
| エアコン | 4.0kW（おもに14畳用） | 103/128（80%） | 103/106（97%） | 262/502（52%） |
| エアコン | 5.6kW（おもに18畳用） | 98/129（76%） | 98/99（99%） | 230/429（54%） |
| エアコン | 6.3kW以上（おもに20畳以上） | 136/183（74%） | 136/138（99%） | 339/604（56%） |
| テレビ | 24V型以下 | 14/18（78%） | 13/15（87%） | 27/57（47%） |
| テレビ | 32V型前後 | 16/22（73%） | 15/15（100%） | 34/90（38%） |
| テレビ | 40〜45V型 | 50/64（78%） | 49/51（96%） | 77/180（43%） |
| テレビ | 48〜52V型 | 31/53（58%） | 31/36（86%） | 65/157（41%） |
| テレビ | 55V型前後 | 52/69（75%） | 51/55（93%） | 113/217（52%） |
| テレビ | 65V型前後 | 54/76（71%） | 54/62（87%） | 117/235（50%） |
| テレビ | 70V型以上 | 62/94（66%） | 62/69（90%） | 142/324（44%） |
| 冷凍庫 | 〜60L | 14/15（93%） | 14/14（100%） | 26/41（63%） |
| 冷凍庫 | 61〜120L | 33/43（77%） | 32/33（97%） | 72/137（53%） |
| 冷凍庫 | 121〜200L | 25/35（71%） | 25/29（86%） | 57/105（54%） |
| 冷凍庫 | 201〜300L | 11/12（92%） | 11/12（92%） | 17/23（74%） |
| 冷凍庫 | 301L〜 | 3/3（100%） | 3/3（100%） | 8/12（67%） |
| 炊飯器 | 3合炊き前後（〜0.72L） | 20/27（74%） | 20/22（91%） | 67/117（57%） |
| 炊飯器 | 5.5合炊き前後（0.8〜1.0L） | 62/72（86%） | 61/62（98%） | 148/202（73%） |
| 炊飯器 | 1升炊き前後（1.3L〜） | 38/41（93%） | 38/38（100%） | 68/86（79%） |
| 電子レンジ | 20L以下 | 52/69（75%） | 51/54（94%） | 112/243（46%） |
| 電子レンジ | 21〜29L | 40/52（77%） | 40/42（95%） | 80/118（68%） |
| 電子レンジ | 30L以上 | 24/27（89%） | 24/25（96%） | 50/60（83%） |
| 温水洗浄便座 | 貯湯式 | 32/38（84%） | 32/32（100%） | 78/105（74%） |
| 温水洗浄便座 | 瞬間式 | 32/35（91%） | 31/32（97%） | 74/106（70%） |
| シーリングライト | 6〜8畳 | 247/319（77%） | 247/252（98%） | 556/1,023（54%） |
| シーリングライト | 〜10畳 | 33/35（94%） | 33/33（100%） | 74/106（70%） |
| シーリングライト | 〜12畳 | 106/135（79%） | 104/106（98%） | 219/420（52%） |
| シーリングライト | 〜14畳 | 29/34（85%） | 29/29（100%） | 60/88（68%） |
| シーリングライト | 16畳以上 | 9/10（90%） | 9/9（100%） | 13/24（54%） |
| シーリングライト | 小型（4.5畳以下・廊下など） | 111/128（87%） | 110/110（100%） | 250/352（71%） |
| 食洗機 | 小型（〜30点） | 7/8（88%） | 7/7（100%） | 9/15（60%） |
| 食洗機 | 約5人分（31点〜） | 4/6（67%） | 4/4（100%） | 4/15（27%） |
| 洗濯機 | 縦型 7kg以下 | 23/29（79%） | 23/26（88%） | 60/97（62%） |
| 洗濯機 | 縦型 7.5〜9kg | 19/29（66%） | 19/22（86%） | 41/71（58%） |
| 洗濯機 | 縦型 10kg以上 | 30/36（83%） | 30/30（100%） | 43/75（57%） |
| 洗濯機 | ドラム式 | 25/28（89%） | 25/27（93%） | 54/70（77%） |
| 衣類乾燥除湿機 | 小型（〜8L/日） | 8/9（89%） | 8/9（89%） | 13/17（76%） |
| 衣類乾燥除湿機 | 中型（8〜15L/日） | 3/3（100%） | 3/3（100%） | 7/10（70%） |
| 衣類乾燥除湿機 | 大型（15L/日〜） | 5/7（71%） | 5/6（83%） | 6/9（67%） |
| エコキュート | 340L以下（一般地用） | 12/12（100%） | 12/12（100%） | 19/24（79%） |
| エコキュート | 370L（一般地用） | 86/91（95%） | 86/87（99%） | 193/251（77%） |
| エコキュート | 430〜470L（一般地用） | 82/91（90%） | 82/82（100%） | 188/235（80%） |
| エコキュート | 550L以上（一般地用） | 2/2（100%） | 2/2（100%） | 5/7（71%） |
| エコキュート | 370L以下（寒冷地用） | 27/30（90%） | 27/27（100%） | 59/76（78%） |
| エコキュート | 430L以上（寒冷地用） | 23/24（96%） | 23/23（100%） | 57/72（79%） |
| LED電球 | E26 40W形より暗い（485lm未満、ボール電球は400lm未満） | 7/8（88%） | 7/7（100%） | 16/19（84%） |
| LED電球 | E26 40W形相当（485〜809lm、ボール電球は400〜699lm） | 73/77（95%） | 73/73（100%） | 136/173（79%） |
| LED電球 | E26 60W形相当（810〜1,519lm、ボール電球は700〜1,339lm） | 58/63（92%） | 58/59（98%） | 143/186（77%） |
| LED電球 | E26 100W形相当以上（1,520lm以上、ボール電球は1,340lm以上） | 30/32（94%） | 30/30（100%） | 63/86（73%） |
| LED電球 | E17 40W形より暗い（440lm未満、ボール電球は400lm未満） | 14/15（93%） | 14/14（100%） | 32/37（86%） |
| LED電球 | E17 40W形相当（440〜759lm、ボール電球は400〜699lm） | 30/32（94%） | 30/30（100%） | 77/95（81%） |
| LED電球 | E17 60W形相当以上（760lm以上、ボール電球は700lm以上） | 37/39（95%） | 37/38（97%） | 75/86（87%） |
| ガステーブル | 水なし両面焼き | 24/26（92%） | 24/24（100%） | 38/50（76%） |
| ガステーブル | 水なし片面焼き | 20/23（87%） | 20/20（100%） | 44/67（66%） |
| ガステーブル | そのほか（グリルなし・水あり） | 5/5（100%） | 5/5（100%） | 6/9（67%） |

### メーカー別（収録機種の多い10社）

| ジャンル | メーカー | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 東芝 | 23/52（44%） | 22/26（85%） | 50/258（19%） |
| 冷蔵庫 | 三菱電機 | 22/43（51%） | 22/24（92%） | 51/211（24%） |
| 冷蔵庫 | シャープ | 26/41（63%） | 26/28（93%） | 53/157（34%） |
| 冷蔵庫 | AQUA | 22/36（61%） | 22/24（92%） | 46/121（38%） |
| 冷蔵庫 | パナソニック | 22/23（96%） | 22/23（96%） | 42/82（51%） |
| 冷蔵庫 | 日立 | 14/22（64%） | 13/15（87%） | 34/78（44%） |
| 冷蔵庫 | ハイセンス | 12/20（60%） | 12/13（92%） | 29/74（39%） |
| 冷蔵庫 | Haier | 13/22（59%） | 13/17（76%） | 36/67（54%） |
| 冷蔵庫 | アイリスオーヤマ | 20/25（80%） | 20/20（100%） | 50/62（81%） |
| 冷蔵庫 | COMFEE | 1/6（17%） | 1/2（50%） | 4/35（11%） |
| 冷蔵庫 | ほか25社 | 29/57（51%） | 29/33（88%） | 77/242（32%） |
| エアコン | 日立 | 109/182（60%） | 109/111（98%） | 233/741（31%） |
| エアコン | パナソニック | 124/162（77%） | 124/124（100%） | 286/525（54%） |
| エアコン | ダイキン工業 | 102/138（74%） | 102/103（99%） | 272/495（55%） |
| エアコン | 三菱電機 | 121/141（86%） | 121/123（98%） | 319/473（67%） |
| エアコン | ゼネラル | 84/100（84%） | 84/90（93%） | 190/262（73%） |
| エアコン | 東芝 | 44/71（62%） | 44/49（90%） | 97/250（39%） |
| エアコン | シャープ | 43/67（64%） | 43/45（96%） | 94/182（52%） |
| エアコン | コロナ | 36/38（95%） | 36/36（100%） | 87/108（81%） |
| エアコン | 三菱重工 | 12/18（67%） | 12/14（86%） | 30/61（49%） |
| エアコン | Haier | 5/6（83%） | 5/5（100%） | 15/44（34%） |
| エアコン | ほか7社 | 43/51（84%） | 43/44（98%） | 92/143（64%） |
| テレビ | TCL | 39/79（49%） | 38/40（95%） | 76/262（29%） |
| テレビ | ハイセンス | 45/67（67%） | 44/53（83%） | 75/212（35%） |
| テレビ | 東芝 | 52/61（85%） | 52/58（90%） | 118/148（80%） |
| テレビ | シャープ | 40/49（82%） | 40/43（93%） | 95/119（80%） |
| テレビ | パナソニック | 27/34（79%） | 26/27（96%） | 59/116（51%） |
| テレビ | ＬＧ | 8/16（50%） | 8/10（80%） | 22/97（23%） |
| テレビ | ソニー | 40/41（98%） | 40/41（98%） | 71/72（99%） |
| テレビ | APEX、QUALL | 4/9（44%） | 4/6（67%） | 9/34（26%） |
| テレビ | ORION | 6/10（60%） | 6/6（100%） | 11/34（32%） |
| テレビ | iFFALCON | — | — | 0/30（0%） |
| テレビ | ほか21社 | 18/30（60%） | 17/19（89%） | 39/136（29%） |
| 冷凍庫 | Haier | 15/21（71%） | 15/19（79%） | 32/49（65%） |
| 冷凍庫 | アイリスオーヤマ | 7/7（100%） | 7/7（100%） | 30/41（73%） |
| 冷凍庫 | ＡＱＵＡ | 9/13（69%） | 9/10（90%） | 19/38（50%） |
| 冷凍庫 | MAXZEN | 10/11（91%） | 10/10（100%） | 14/26（54%） |
| 冷凍庫 | 三ツ星貿易 | 6/7（86%） | 6/6（100%） | 12/19（63%） |
| 冷凍庫 | 山善 | 6/8（75%） | 6/6（100%） | 7/16（44%） |
| 冷凍庫 | COMFEE | 0/1（0%） | — | 0/14（0%） |
| 冷凍庫 | Abitelax / Elabitax | 4/4（100%） | 4/4（100%） | 8/11（73%） |
| 冷凍庫 | ウィンコド | 3/3（100%） | 3/3（100%） | 5/11（45%） |
| 冷凍庫 | NAFCO | 0/2（0%） | — | 0/10（0%） |
| 冷凍庫 | ほか21社 | 26/31（84%） | 25/26（96%） | 53/83（64%） |
| 炊飯器 | アイリスオーヤマ | 16/23（70%） | 16/17（94%） | 33/101（33%） |
| 炊飯器 | タイガー魔法瓶 | 33/42（79%） | 33/34（97%） | 64/91（70%） |
| 炊飯器 | ZOJIRUSHI | 30/31（97%） | 29/29（100%） | 65/69（94%） |
| 炊飯器 | 東芝 | 12/12（100%） | 12/12（100%） | 39/40（98%） |
| 炊飯器 | パナソニック | 7/8（88%） | 7/7（100%） | 23/26（88%） |
| 炊飯器 | 山善 | 7/7（100%） | 7/7（100%） | 11/22（50%） |
| 炊飯器 | 三菱電機 | 5/5（100%） | 5/5（100%） | 18/18（100%） |
| 炊飯器 | ニトリ | — | — | 3/8（38%） |
| 炊飯器 | シャープ | 2/2（100%） | 2/2（100%） | 6/6（100%） |
| 炊飯器 | ツインバード | 1/2（50%） | 1/1（100%） | 5/6（83%） |
| 炊飯器 | ほか8社 | 7/8（88%） | 7/8（88%） | 16/18（89%） |
| 電子レンジ | アイリスオーヤマ | 8/18（44%） | 8/8（100%） | 27/94（29%） |
| 電子レンジ | 東芝 | 20/22（91%） | 20/21（95%） | 50/57（88%） |
| 電子レンジ | シャープ | 22/26（85%） | 22/24（92%） | 42/49（86%） |
| 電子レンジ | 山善 | 13/17（76%） | 13/13（100%） | 21/49（43%） |
| 電子レンジ | パナソニック | 8/12（67%） | 8/8（100%） | 24/35（69%） |
| 電子レンジ | ニトリ | 1/4（25%） | 1/2（50%） | 4/27（15%） |
| 電子レンジ | 日立 | 14/15（93%） | 14/15（93%） | 17/21（81%） |
| 電子レンジ | Haier | 9/9（100%） | 9/9（100%） | 14/14（100%） |
| 電子レンジ | ツインバード | 1/4（25%） | 1/2（50%） | 3/13（23%） |
| 電子レンジ | MAXZEN | 5/5（100%） | 5/5（100%） | 5/11（45%） |
| 電子レンジ | ほか14社 | 15/16（94%） | 14/14（100%） | 35/51（69%） |
| 温水洗浄便座 | TOTO | 17/21（81%） | 16/17（94%） | 40/66（61%） |
| 温水洗浄便座 | ＬＩＸＩＬ | 15/15（100%） | 15/15（100%） | 36/41（88%） |
| 温水洗浄便座 | パナソニック | 12/12（100%） | 12/12（100%） | 23/30（77%） |
| 温水洗浄便座 | 東芝 | 7/8（88%） | 7/7（100%） | 17/28（61%） |
| 温水洗浄便座 | アサヒ衛陶 | 5/7（71%） | 5/5（100%） | 11/14（79%） |
| 温水洗浄便座 | ジャニス | 3/4（75%） | 3/3（100%） | 10/14（71%） |
| 温水洗浄便座 | Haier | 2/3（67%） | 2/2（100%） | 5/7（71%） |
| 温水洗浄便座 | SANEI | 2/2（100%） | 2/2（100%） | 7/7（100%） |
| 温水洗浄便座 | さつき株式会社 | — | — | 2/2（100%） |
| 温水洗浄便座 | Kirei PLUS | 1/1（100%） | 1/1（100%） | 1/1（100%） |
| 温水洗浄便座 | ほか1社 | — | — | 0/1（0%） |
| シーリングライト | ドウシシャ | 39/72（54%） | 39/39（100%） | 77/322（24%） |
| シーリングライト | パナソニック | 113/116（97%） | 113/113（100%） | 262/293（89%） |
| シーリングライト | アイリスオーヤマ | 78/87（90%） | 77/80（96%） | 165/218（76%） |
| シーリングライト | 東芝 | 56/74（76%） | 55/58（95%） | 129/214（60%） |
| シーリングライト | ホタルクス | 35/43（81%） | 35/35（100%） | 100/166（60%） |
| シーリングライト | TAKIZUMI | 47/50（94%） | 47/48（98%） | 93/133（70%） |
| シーリングライト | OHM | 35/38（92%） | 35/35（100%） | 88/113（78%） |
| シーリングライト | 日立 | 0/12（0%） | — | 1/103（1%） |
| シーリングライト | オーデリック | 33/37（89%） | 33/33（100%） | 64/91（70%） |
| シーリングライト | 大光電機 | 34/40（85%） | 34/34（100%） | 60/81（74%） |
| シーリングライト | ほか18社 | 65/92（71%） | 64/64（100%） | 133/279（48%） |
| 食洗機 | パナソニック | 10/12（83%） | 10/10（100%） | 10/23（43%） |
| 食洗機 | AQUA | 1/2（50%） | 1/1（100%） | 3/7（43%） |
| 洗濯機 | AQUA | 23/35（66%） | 23/23（100%） | 45/107（42%） |
| 洗濯機 | パナソニック | 20/23（87%） | 20/22（91%） | 39/53（74%） |
| 洗濯機 | 東芝 | 17/22（77%） | 17/20（85%） | 36/50（72%） |
| 洗濯機 | シャープ | 21/22（95%） | 21/21（100%） | 38/45（84%） |
| 洗濯機 | ハイアール | 8/10（80%） | 8/9（89%） | 23/35（66%） |
| 洗濯機 | ハイセンス | 8/10（80%） | 8/10（80%） | 17/23（74%） |
| 衣類乾燥除湿機 | シャープ | 8/8（100%） | 8/8（100%） | 13/18（72%） |
| 衣類乾燥除湿機 | コロナ | 5/6（83%） | 5/6（83%） | 7/9（78%） |
| 衣類乾燥除湿機 | パナソニック | 3/5（60%） | 3/4（75%） | 6/9（67%） |
| エコキュート | ダイキン工業 | 75/76（99%） | 75/75（100%） | 166/179（93%） |
| エコキュート | パナソニック | 68/73（93%） | 68/68（100%） | 127/143（89%） |
| エコキュート | 三菱電機 | 29/30（97%） | 29/30（97%） | 73/99（74%） |
| エコキュート | コロナ | 28/29（97%） | 28/28（100%） | 63/76（83%） |
| エコキュート | 日立 | 20/20（100%） | 20/20（100%） | 56/64（88%） |
| エコキュート | 長府製作所 | 11/14（79%） | 11/11（100%） | 32/64（50%） |
| エコキュート | セキスイ | 0/2（0%） | — | 0/12（0%） |
| エコキュート | ハウステック | 0/1（0%） | — | 0/10（0%） |
| エコキュート | ユノカ | 0/4（0%） | — | 0/8（0%） |
| エコキュート | Takara standard | — | — | 0/6（0%） |
| エコキュート | ほか1社 | 1/1（100%） | 1/1（100%） | 4/4（100%） |
| LED電球 | OHM | 99/105（94%） | 99/100（99%） | 195/223（87%） |
| LED電球 | アイリスオーヤマ | 52/52（100%） | 52/52（100%） | 125/125（100%） |
| LED電球 | 東芝 | 32/33（97%） | 32/32（100%） | 78/87（90%） |
| LED電球 | NVC | 24/25（96%） | 24/24（100%） | 52/63（83%） |
| LED電球 | パナソニック | 28/28（100%） | 28/28（100%） | 57/57（100%） |
| LED電球 | ニトリ | 3/7（43%） | 3/4（75%） | 11/45（24%） |
| LED電球 | MAXZEN | 0/1（0%） | — | 0/25（0%） |
| LED電球 | LightBank | 0/2（0%） | — | 0/14（0%） |
| LED電球 | STYLED | 3/3（100%） | 3/3（100%） | 10/10（100%） |
| LED電球 | Abitelax / Elabitax | 0/1（0%） | — | 0/9（0%） |
| LED電球 | ほか7社 | 8/9（89%） | 8/8（100%） | 14/24（58%） |
| ガステーブル | リンナイ | 39/43（91%） | 39/39（100%） | 76/102（75%） |
| ガステーブル | パロマ | 10/11（91%） | 10/10（100%） | 12/24（50%） |

## 推移（新しい順、30回分）

| 日付 | 今日取れた | 価格あり | 429 | 所要時間 |
|---|---|---|---|---|
| 2026-12-31 | 2,781/3,572（78%） | 6,179/11,151（55%） | 54 | 219分 |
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

<!-- data: [{"date":"2026-12-31","minutes":219,"n429":54,"timeout":false,"rotated":"2026-12-30","thin":3,"genres":{"reizouko":{"checked":347,"found":204,"error":0,"recent":225,"recent_found":202,"total":1387,"fresh":472},"aircon":{"checked":974,"found":723,"error":0,"recent":744,"recent_found":723,"total":3284,"fresh":1715},"tv":{"checked":396,"found":279,"error":0,"recent":303,"recent_found":275,"total":1260,"fresh":575},"freezer":{"checked":108,"found":86,"error":0,"recent":91,"recent_found":85,"total":318,"fresh":180},"rice":{"checked":140,"found":120,"error":0,"recent":122,"recent_found":119,"total":405,"fresh":283},"microwave":{"checked":148,"found":116,"error":0,"recent":121,"recent_found":115,"total":421,"fresh":242},"toilet":{"checked":73,"found":64,"error":0,"recent":64,"recent_found":63,"total":211,"fresh":152},"light":{"checked":661,"found":535,"error":0,"recent":539,"recent_found":532,"total":2013,"fresh":1172},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":122,"found":97,"error":0,"recent":105,"recent_found":97,"total":313,"fresh":198},"dehumidifier":{"checked":19,"found":16,"error":0,"recent":18,"recent_found":16,"total":36,"fresh":26},"ecocute":{"checked":250,"found":232,"error":0,"recent":233,"recent_found":232,"total":665,"fresh":521},"bulb":{"checked":266,"found":249,"error":0,"recent":251,"recent_found":249,"total":682,"fresh":542},"gasstove":{"checked":54,"found":49,"error":0,"recent":49,"recent_found":49,"total":126,"fresh":88}}},{"date":"2026-12-30","minutes":227,"n429":58,"timeout":false,"rotated":"2026-12-29","thin":3,"genres":{"reizouko":{"checked":369,"found":215,"error":0,"recent":234,"recent_found":212,"total":1387,"fresh":470},"aircon":{"checked":1000,"found":759,"error":0,"recent":779,"recent_found":759,"total":3284,"fresh":1714},"tv":{"checked":370,"found":255,"error":0,"recent":279,"recent_found":251,"total":1260,"fresh":571},"freezer":{"checked":118,"found":88,"error":0,"recent":93,"recent_found":88,"total":318,"fresh":179},"rice":{"checked":160,"found":133,"error":0,"recent":136,"recent_found":133,"total":405,"fresh":282},"microwave":{"checked":136,"found":108,"error":0,"recent":110,"recent_found":107,"total":421,"fresh":240},"toilet":{"checked":81,"found":71,"error":0,"recent":72,"recent_found":71,"total":211,"fresh":151},"light":{"checked":616,"found":492,"error":0,"recent":495,"recent_found":489,"total":2015,"fresh":1170},"dishwasher":{"checked":15,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":107,"found":83,"error":0,"recent":90,"recent_found":83,"total":313,"fresh":198},"dehumidifier":{"checked":22,"found":20,"error":0,"recent":20,"recent_found":20,"total":36,"fresh":26},"ecocute":{"checked":255,"found":236,"error":0,"recent":237,"recent_found":236,"total":665,"fresh":521},"bulb":{"checked":255,"found":233,"error":0,"recent":235,"recent_found":233,"total":682,"fresh":542},"gasstove":{"checked":46,"found":43,"error":0,"recent":43,"recent_found":43,"total":126,"fresh":88}}},{"date":"2026-12-29","minutes":220,"n429":64,"timeout":false,"rotated":"2026-12-28","thin":3,"genres":{"reizouko":{"checked":355,"found":206,"error":0,"recent":223,"recent_found":202,"total":1387,"fresh":469},"aircon":{"checked":1010,"found":774,"error":0,"recent":795,"recent_found":772,"total":3284,"fresh":1716},"tv":{"checked":370,"found":253,"error":0,"recent":275,"recent_found":250,"total":1260,"fresh":570},"freezer":{"checked":118,"found":93,"error":0,"recent":97,"recent_found":92,"total":318,"fresh":181},"rice":{"checked":152,"found":133,"error":0,"recent":134,"recent_found":130,"total":405,"fresh":281},"microwave":{"checked":146,"found":114,"error":0,"recent":113,"recent_found":109,"total":421,"fresh":240},"toilet":{"checked":82,"found":74,"error":0,"recent":72,"recent_found":71,"total":211,"fresh":151},"light":{"checked":645,"found":525,"error":0,"recent":525,"recent_found":518,"total":2015,"fresh":1165},"dishwasher":{"checked":11,"found":9,"error":0,"recent":9,"recent_found":9,"total":30,"fresh":13},"washer":{"checked":118,"found":98,"error":0,"recent":103,"recent_found":97,"total":313,"fresh":200},"dehumidifier":{"checked":21,"found":20,"error":0,"recent":19,"recent_found":19,"total":36,"fresh":26},"ecocute":{"checked":270,"found":239,"error":0,"recent":240,"recent_found":239,"total":665,"fresh":522},"bulb":{"checked":236,"found":223,"error":0,"recent":224,"recent_found":222,"total":682,"fresh":542},"gasstove":{"checked":51,"found":46,"error":0,"recent":37,"recent_found":37,"total":126,"fresh":88}}},{"date":"2026-12-28","minutes":240,"n429":68,"timeout":false,"rotated":"2026-12-27","thin":3,"genres":{"reizouko":{"checked":366,"found":217,"error":0,"recent":238,"recent_found":217,"total":1387,"fresh":471},"aircon":{"checked":978,"found":739,"error":0,"recent":759,"recent_found":737,"total":3284,"fresh":1718},"tv":{"checked":411,"found":281,"error":0,"recent":305,"recent_found":280,"total":1260,"fresh":570},"freezer":{"checked":112,"found":90,"error":0,"recent":95,"recent_found":90,"total":318,"fresh":181},"rice":{"checked":142,"found":118,"error":0,"recent":124,"recent_found":117,"total":405,"fresh":278},"microwave":{"checked":148,"found":112,"error":0,"recent":120,"recent_found":112,"total":421,"fresh":235},"toilet":{"checked":76,"found":69,"error":0,"recent":69,"recent_found":68,"total":211,"fresh":148},"light":{"checked":640,"found":516,"error":0,"recent":503,"recent_found":495,"total":2015,"fresh":1158},"dishwasher":{"checked":15,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":112,"found":95,"error":0,"recent":101,"recent_found":95,"total":313,"fresh":200},"dehumidifier":{"checked":18,"found":15,"error":0,"recent":17,"recent_found":15,"total":36,"fresh":24},"ecocute":{"checked":257,"found":235,"error":0,"recent":236,"recent_found":235,"total":665,"fresh":522},"bulb":{"checked":295,"found":268,"error":0,"recent":270,"recent_found":268,"total":682,"fresh":542},"gasstove":{"checked":49,"found":42,"error":0,"recent":34,"recent_found":34,"total":126,"fresh":79}}},{"date":"2026-12-27","minutes":213,"n429":55,"timeout":false,"rotated":"2026-12-26","thin":3,"genres":{"reizouko":{"checked":367,"found":217,"error":0,"recent":234,"recent_found":217,"total":1387,"fresh":475},"aircon":{"checked":1000,"found":766,"error":0,"recent":775,"recent_found":755,"total":3284,"fresh":1720},"tv":{"checked":371,"found":256,"error":0,"recent":274,"recent_found":253,"total":1260,"fresh":575},"freezer":{"checked":115,"found":91,"error":0,"recent":91,"recent_found":89,"total":318,"fresh":181},"rice":{"checked":153,"found":132,"error":0,"recent":134,"recent_found":129,"total":405,"fresh":278},"microwave":{"checked":118,"found":92,"error":0,"recent":98,"recent_found":92,"total":421,"fresh":235},"toilet":{"checked":82,"found":69,"error":0,"recent":70,"recent_found":69,"total":211,"fresh":147},"light":{"checked":614,"found":476,"error":0,"recent":451,"recent_found":446,"total":2015,"fresh":1137},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":120,"found":98,"error":0,"recent":103,"recent_found":98,"total":313,"fresh":200},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":19,"recent_found":18,"total":36,"fresh":24},"ecocute":{"checked":254,"found":232,"error":0,"recent":231,"recent_found":231,"total":665,"fresh":522},"bulb":{"checked":239,"found":216,"error":0,"recent":217,"recent_found":215,"total":682,"fresh":543},"gasstove":{"checked":48,"found":41,"error":0,"recent":27,"recent_found":27,"total":126,"fresh":72}}},{"date":"2026-12-26","minutes":194,"n429":23,"timeout":false,"rotated":"2026-12-25","thin":3,"genres":{"reizouko":{"checked":348,"found":211,"error":0,"recent":225,"recent_found":210,"total":1387,"fresh":475},"aircon":{"checked":999,"found":749,"error":0,"recent":752,"recent_found":736,"total":3284,"fresh":1711},"tv":{"checked":362,"found":249,"error":0,"recent":261,"recent_found":244,"total":1260,"fresh":574},"freezer":{"checked":107,"found":84,"error":0,"recent":87,"recent_found":84,"total":318,"fresh":179},"rice":{"checked":151,"found":135,"error":0,"recent":135,"recent_found":131,"total":405,"fresh":275},"microwave":{"checked":130,"found":103,"error":0,"recent":105,"recent_found":103,"total":421,"fresh":236},"toilet":{"checked":90,"found":78,"error":0,"recent":77,"recent_found":76,"total":211,"fresh":148},"light":{"checked":639,"found":514,"error":0,"recent":490,"recent_found":485,"total":2015,"fresh":1108},"dishwasher":{"checked":16,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":121,"found":102,"error":0,"recent":106,"recent_found":102,"total":313,"fresh":201},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":24},"ecocute":{"checked":233,"found":216,"error":0,"recent":206,"recent_found":205,"total":665,"fresh":521},"bulb":{"checked":277,"found":247,"error":0,"recent":168,"recent_found":167,"total":682,"fresh":542},"gasstove":{"checked":38,"found":34,"error":0,"recent":24,"recent_found":24,"total":126,"fresh":58}}},{"date":"2026-12-25","minutes":194,"n429":25,"timeout":false,"rotated":"2026-12-24","thin":3,"genres":{"reizouko":{"checked":379,"found":232,"error":0,"recent":240,"recent_found":227,"total":1387,"fresh":474},"aircon":{"checked":1035,"found":799,"error":0,"recent":762,"recent_found":749,"total":3284,"fresh":1702},"tv":{"checked":405,"found":285,"error":0,"recent":288,"recent_found":269,"total":1260,"fresh":571},"freezer":{"checked":118,"found":98,"error":0,"recent":96,"recent_found":91,"total":318,"fresh":179},"rice":{"checked":157,"found":133,"error":0,"recent":137,"recent_found":133,"total":405,"fresh":272},"microwave":{"checked":156,"found":126,"error":0,"recent":129,"recent_found":124,"total":421,"fresh":236},"toilet":{"checked":77,"found":72,"error":0,"recent":70,"recent_found":70,"total":211,"fresh":146},"light":{"checked":655,"found":529,"error":0,"recent":501,"recent_found":494,"total":2015,"fresh":1079},"dishwasher":{"checked":14,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":137,"found":114,"error":0,"recent":118,"recent_found":113,"total":313,"fresh":202},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":270,"found":251,"error":0,"recent":181,"recent_found":181,"total":665,"fresh":510},"bulb":{"checked":239,"found":222,"error":0,"recent":157,"recent_found":157,"total":682,"fresh":462},"gasstove":{"checked":40,"found":34,"error":0,"recent":26,"recent_found":26,"total":126,"fresh":48}}},{"date":"2026-12-24","minutes":197,"n429":44,"timeout":false,"rotated":"2026-12-23","thin":3,"genres":{"reizouko":{"checked":343,"found":207,"error":0,"recent":214,"recent_found":201,"total":1408,"fresh":486},"aircon":{"checked":984,"found":744,"error":0,"recent":705,"recent_found":694,"total":3284,"fresh":1654},"tv":{"checked":350,"found":241,"error":0,"recent":242,"recent_found":226,"total":1260,"fresh":559},"freezer":{"checked":95,"found":74,"error":0,"recent":74,"recent_found":70,"total":328,"fresh":174},"rice":{"checked":161,"found":135,"error":0,"recent":134,"recent_found":130,"total":433,"fresh":290},"microwave":{"checked":130,"found":99,"error":0,"recent":95,"recent_found":91,"total":423,"fresh":235},"toilet":{"checked":75,"found":66,"error":0,"recent":64,"recent_found":64,"total":211,"fresh":144},"light":{"checked":578,"found":449,"error":0,"recent":418,"recent_found":411,"total":2015,"fresh":1049},"dishwasher":{"checked":13,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":107,"found":88,"error":0,"recent":86,"recent_found":84,"total":313,"fresh":202},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":227,"found":210,"error":0,"recent":137,"recent_found":137,"total":665,"fresh":440},"bulb":{"checked":196,"found":180,"error":0,"recent":105,"recent_found":104,"total":682,"fresh":397},"gasstove":{"checked":36,"found":31,"error":0,"recent":16,"recent_found":16,"total":126,"fresh":40}}},{"date":"2026-12-22","minutes":185,"n429":35,"timeout":false,"rotated":"2026-12-22","thin":3,"genres":{"reizouko":{"checked":344,"found":205,"error":0,"recent":206,"recent_found":200,"total":1402,"fresh":481},"aircon":{"checked":923,"found":695,"error":0,"recent":635,"recent_found":628,"total":3284,"fresh":1606},"tv":{"checked":361,"found":264,"error":0,"recent":261,"recent_found":251,"total":1240,"fresh":545},"freezer":{"checked":127,"found":98,"error":0,"recent":95,"recent_found":92,"total":328,"fresh":173},"rice":{"checked":148,"found":120,"error":0,"recent":112,"recent_found":109,"total":430,"fresh":287},"microwave":{"checked":144,"found":117,"error":0,"recent":112,"recent_found":111,"total":417,"fresh":227},"toilet":{"checked":70,"found":60,"error":0,"recent":57,"recent_found":56,"total":211,"fresh":143},"light":{"checked":574,"found":448,"error":0,"recent":412,"recent_found":406,"total":2012,"fresh":1027},"dishwasher":{"checked":17,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":116,"found":97,"error":0,"recent":95,"recent_found":93,"total":313,"fresh":198},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":25},"ecocute":{"checked":190,"found":172,"error":0,"recent":110,"recent_found":110,"total":664,"fresh":368},"bulb":{"checked":184,"found":164,"error":0,"recent":77,"recent_found":77,"total":681,"fresh":321},"gasstove":{"checked":28,"found":25,"error":0,"recent":0,"recent_found":0,"total":126,"fresh":25}}},{"date":"2026-12-21","minutes":191,"n429":46,"timeout":false,"rotated":"2026-12-21","thin":3,"genres":{"reizouko":{"checked":353,"found":219,"error":0,"recent":211,"recent_found":207,"total":1402,"fresh":477},"aircon":{"checked":925,"found":706,"error":0,"recent":640,"recent_found":636,"total":3277,"fresh":1539},"tv":{"checked":332,"found":233,"error":0,"recent":218,"recent_found":211,"total":1240,"fresh":532},"freezer":{"checked":102,"found":78,"error":0,"recent":75,"recent_found":74,"total":328,"fresh":168},"rice":{"checked":144,"found":125,"error":0,"recent":94,"recent_found":92,"total":421,"fresh":276},"microwave":{"checked":132,"found":102,"error":0,"recent":67,"recent_found":67,"total":417,"fresh":222},"toilet":{"checked":76,"found":68,"error":0,"recent":46,"recent_found":46,"total":211,"fresh":141},"light":{"checked":570,"found":452,"error":0,"recent":279,"recent_found":275,"total":2002,"fresh":985},"dishwasher":{"checked":12,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":106,"found":90,"error":0,"recent":70,"recent_found":69,"total":313,"fresh":195},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":17,"recent_found":17,"total":36,"fresh":23},"ecocute":{"checked":211,"found":182,"error":0,"recent":89,"recent_found":89,"total":659,"fresh":306},"bulb":{"checked":139,"found":127,"error":0,"recent":61,"recent_found":61,"total":681,"fresh":234}}},{"date":"2026-12-20","minutes":274,"n429":111,"timeout":false,"rotated":"2026-12-20","thin":true,"genres":{"reizouko":{"checked":413,"found":279,"error":0,"recent":260,"recent_found":255,"total":1402,"fresh":465},"aircon":{"checked":1069,"found":847,"error":0,"recent":612,"recent_found":607,"total":3277,"fresh":1469},"tv":{"checked":426,"found":314,"error":0,"recent":242,"recent_found":234,"total":1240,"fresh":510},"freezer":{"checked":128,"found":108,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":164},"rice":{"checked":175,"found":155,"error":0,"recent":118,"recent_found":116,"total":421,"fresh":243},"microwave":{"checked":145,"found":115,"error":0,"recent":90,"recent_found":88,"total":417,"fresh":187},"toilet":{"checked":77,"found":70,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":119},"light":{"checked":592,"found":472,"error":0,"recent":329,"recent_found":325,"total":1882,"fresh":808},"dishwasher":{"checked":14,"found":11,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":122,"found":111,"error":0,"recent":89,"recent_found":88,"total":313,"fresh":174},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":22},"ecocute":{"checked":170,"found":149,"error":0,"recent":76,"recent_found":76,"total":659,"fresh":213},"bulb":{"checked":154,"found":129,"error":0,"recent":35,"recent_found":35,"total":681,"fresh":168}}},{"date":"2026-12-19","minutes":221,"n429":69,"timeout":false,"rotated":"2026-12-19","thin":true,"genres":{"reizouko":{"checked":412,"found":271,"error":0,"recent":251,"recent_found":245,"total":1402,"fresh":441},"aircon":{"checked":984,"found":766,"error":0,"recent":537,"recent_found":533,"total":3216,"fresh":1230},"tv":{"checked":361,"found":258,"error":0,"recent":192,"recent_found":186,"total":1229,"fresh":430},"freezer":{"checked":117,"found":93,"error":0,"recent":65,"recent_found":64,"total":328,"fresh":150},"rice":{"checked":139,"found":119,"error":0,"recent":92,"recent_found":90,"total":420,"fresh":204},"microwave":{"checked":117,"found":97,"error":0,"recent":76,"recent_found":76,"total":417,"fresh":160},"toilet":{"checked":83,"found":72,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":99},"light":{"checked":552,"found":418,"error":0,"recent":299,"recent_found":297,"total":1841,"fresh":662},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":118,"found":100,"error":0,"recent":64,"recent_found":63,"total":313,"fresh":151},"dehumidifier":{"checked":19,"found":17,"error":0,"recent":16,"recent_found":15,"total":36,"fresh":21},"ecocute":{"checked":134,"found":112,"error":0,"recent":44,"recent_found":44,"total":659,"fresh":140},"bulb":{"checked":96,"found":75,"error":0,"recent":0,"recent_found":0,"total":681,"fresh":75}}},{"date":"2026-12-18","minutes":223,"n429":43,"timeout":false,"rotated":"2026-12-18","genres":{"reizouko":{"checked":539,"found":409,"error":0,"recent":398,"recent_found":392,"total":1402,"fresh":415},"aircon":{"checked":1233,"found":994,"error":0,"recent":782,"recent_found":778,"total":3216,"fresh":998},"tv":{"checked":457,"found":353,"error":0,"recent":281,"recent_found":275,"total":1217,"fresh":359},"freezer":{"checked":144,"found":119,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":121},"rice":{"checked":191,"found":172,"error":0,"recent":132,"recent_found":129,"total":415,"fresh":175},"microwave":{"checked":164,"found":138,"error":0,"recent":116,"recent_found":115,"total":417,"fresh":139},"toilet":{"checked":90,"found":78,"error":0,"recent":55,"recent_found":55,"total":211,"fresh":78},"light":{"checked":663,"found":537,"error":0,"recent":403,"recent_found":398,"total":1839,"fresh":542},"dishwasher":{"checked":17,"found":12,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":129,"found":115,"error":0,"recent":90,"recent_found":89,"total":313,"fresh":116},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":18,"recent_found":18,"total":36,"fresh":19},"ecocute":{"checked":90,"found":74,"error":0,"recent":0,"recent_found":0,"total":592,"fresh":74}}},{"date":"2026-12-17","minutes":253,"n429":54,"timeout":false,"rotated":"2026-12-17","genres":{"reizouko":{"checked":545,"found":408,"error":0,"recent":395,"recent_found":394,"total":1375,"fresh":409},"aircon":{"checked":1007,"found":782,"error":0,"recent":586,"recent_found":584,"total":2930,"fresh":784},"tv":{"checked":384,"found":280,"error":0,"recent":211,"recent_found":209,"total":1170,"fresh":282},"freezer":{"checked":112,"found":94,"error":0,"recent":73,"recent_found":71,"total":296,"fresh":96},"rice":{"checked":152,"found":131,"error":0,"recent":81,"recent_found":80,"total":404,"fresh":132},"microwave":{"checked":138,"found":116,"error":0,"recent":74,"recent_found":74,"total":384,"fresh":116},"toilet":{"checked":62,"found":57,"error":0,"recent":38,"recent_found":38,"total":200,"fresh":57},"light":{"checked":522,"found":404,"error":0,"recent":256,"recent_found":256,"total":1777,"fresh":404},"dishwasher":{"checked":13,"found":11,"error":0,"recent":9,"recent_found":9,"total":30,"fresh":11},"washer":{"checked":109,"found":90,"error":0,"recent":55,"recent_found":55,"total":313,"fresh":90},"dehumidifier":{"checked":21,"found":18,"error":0,"recent":10,"recent_found":10,"total":36,"fresh":18}}},{"date":"2026-12-16","minutes":138,"n429":22,"timeout":false,"genres":{"reizouko":{"checked":517,"found":393,"error":0,"recent":380,"recent_found":378,"total":1369,"fresh":395},"aircon":{"checked":825,"found":599,"error":0,"recent":368,"recent_found":368,"total":2923,"fresh":599},"tv":{"checked":301,"found":209,"error":0,"recent":125,"recent_found":123,"total":1159,"fresh":211},"freezer":{"checked":91,"found":72,"error":0,"recent":47,"recent_found":45,"total":286,"fresh":74},"rice":{"checked":104,"found":81,"error":0,"recent":30,"recent_found":29,"total":388,"fresh":82},"microwave":{"checked":101,"found":74,"error":0,"recent":34,"recent_found":34,"total":378,"fresh":74},"toilet":{"checked":47,"found":39,"error":0,"recent":15,"recent_found":15,"total":191,"fresh":39},"light":{"checked":381,"found":258,"error":0,"recent":112,"recent_found":112,"total":1756,"fresh":258},"dishwasher":{"checked":12,"found":9,"error":0,"recent":1,"recent_found":1,"total":30,"fresh":9},"washer":{"checked":59,"found":55,"error":0,"recent":15,"recent_found":15,"total":209,"fresh":55},"dehumidifier":{"checked":11,"found":10,"error":0,"recent":0,"recent_found":0,"total":29,"fresh":10}}}] -->
