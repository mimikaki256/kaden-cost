# 価格の定期取得の要約

`scripts/fetch_prices.py` が定期取得のたびに自動で書き換える（手で編集しない）。

- 「今日取れた」：その日に調べた機種のうち、価格が取れた機種。価格が取れていない機種は週1回だけ調べるため、日によって調べる機種が違う
- 「価格あり」：全機種のうち、7日以内の価格がある機種（サイトに価格が載る機種）
- 「最近あった機種」：調べる前の時点で14日以内の価格があった機種。ここが下がったら、照合や API の不調を疑う

## 2026-12-28

- 今日取れた：2,809/3,619（78%）
- 価格あり：6,139/11,153（55%）
- 所要時間：240分／429（利用制限）：68回／エラーで調べられなかった機種：0

### 前回から大きく変わった点

前回は 2026-12-27。

- 調べる機種が多いため、価格が取れている機種も2日おきに調べた（調べた機種数が前回より減る）
- 価格の急変（直前の価格から30%以上）：8機種

| ジャンル | 型番 | 直前の価格 | 今日 | 変化 | 今日の商品名 |
|---|---|---|---|---|---|
| 洗濯機 | ES-GE5J | 42,000円（2026-12-27） | 64,800円 | +54% | 全自動洗濯機 5.5kg 縦型 洗濯機 ES-GE5J ホワイト 一人暮らし 小型 静音 節水 エコ 時短コース おしゃ |
| 炊飯器 | RC-18RXA | 43,120円（2026-12-26） | 24,800円 | -42% | 東芝 真空IH ジャー炊飯器 1.8L(1升)炎匠炊き RC-18RXA(W) |
| テレビ | TV-43W80A | 79,800円（2026-12-26） | 112,000円 | +40% | パナソニック VIERA 43型 4K液晶テレビ TV-43W80A 1台（直送品） |
| シーリングライト | NLEH12051E | 29,800円（2026-12-27） | 41,800円 | +40% | TOSHIBA(東芝) LEDシーリングライト NLEH12051E-LC ［12畳 /昼光色〜電球色 /リモコン付 |
| シーリングライト | DXL-81515 | 11,946円（2026-12-27） | 15,800円 | +32% | 大光電機 LED照明 シーリングライト 12畳 調光 調色 リモコン付属 ビリヤードグリーン DXL-81515 |
| 冷蔵庫 | MR-CX27K | 87,750円（2026-12-27） | 115,950円 | +32% | 三菱 冷蔵庫(201〜300L) MR-CX27K-H MITSUBISHI 【272L・右開きドア】CXシリーズ 一 |
| テレビ | 4T-43X7A | 195,648円（2026-12-26） | 257,620円 | +32% | シャープ AQUOS XLED 43V型 4T-43X7A 1台（直送品） |
| エアコン | IRA-2806R | 98,366円（2026-12-25） | 67,800円 | -31% | エアコン 10畳用 単品 節電 電気代 省エネ いたわりエコモード 内部清浄 タイマー スタンダード Rシリーズ アイリ |

### ジャンル別

| ジャンル | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|
| 冷蔵庫 | 217/366（59%） | 217/238（91%） | 471/1,387（34%） |
| エアコン | 739/978（76%） | 737/759（97%） | 1,718/3,284（52%） |
| テレビ | 281/411（68%） | 280/305（92%） | 570/1,260（45%） |
| 冷凍庫 | 90/112（80%） | 90/95（95%） | 181/318（57%） |
| 炊飯器 | 118/142（83%） | 117/124（94%） | 278/405（69%） |
| 電子レンジ | 112/148（76%） | 112/120（93%） | 235/421（56%） |
| 温水洗浄便座 | 69/76（91%） | 68/69（99%） | 148/211（70%） |
| シーリングライト | 516/640（81%） | 495/503（98%） | 1,158/2,015（57%） |
| 食洗機 | 12/15（80%） | 12/12（100%） | 13/30（43%） |
| 洗濯機 | 95/112（85%） | 95/101（94%） | 200/313（64%） |
| 衣類乾燥除湿機 | 15/18（83%） | 15/17（88%） | 24/36（67%） |
| エコキュート | 235/257（91%） | 235/236（100%） | 522/665（78%） |
| LED電球 | 268/295（91%） | 268/270（99%） | 542/682（79%） |
| ガステーブル | 42/49（86%） | 34/34（100%） | 79/126（63%） |

### 区分別

| ジャンル | 区分 | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 〜200L（一人暮らし） | 78/114（68%） | 78/85（92%） | 172/425（40%） |
| 冷蔵庫 | 201〜350L（1〜2人） | 43/70（61%） | 43/46（93%） | 91/244（37%） |
| 冷蔵庫 | 351〜450L（2〜3人） | 36/56（64%） | 36/38（95%） | 74/210（35%） |
| 冷蔵庫 | 451〜550L（3〜4人） | 40/95（42%） | 40/49（82%） | 99/364（27%） |
| 冷蔵庫 | 551L〜（4人以上） | 20/31（65%） | 20/20（100%） | 35/144（24%） |
| エアコン | 2.2kW（おもに6畳用） | 88/125（70%） | 87/91（96%） | 242/478（51%） |
| エアコン | 2.5kW（おもに8畳用） | 104/137（76%） | 103/107（96%） | 229/461（50%） |
| エアコン | 2.8kW（おもに10畳用） | 118/164（72%） | 118/122（97%） | 264/526（50%） |
| エアコン | 3.6kW（おもに12畳用） | 76/97（78%） | 76/79（96%） | 152/284（54%） |
| エアコン | 4.0kW（おもに14畳用） | 107/137（78%） | 107/110（97%） | 262/502（52%） |
| エアコン | 5.6kW（おもに18畳用） | 95/126（75%） | 95/96（99%） | 229/429（53%） |
| エアコン | 6.3kW以上（おもに20畳以上） | 151/192（79%） | 151/154（98%） | 340/604（56%） |
| テレビ | 24V型以下 | 17/23（74%） | 17/18（94%） | 26/57（46%） |
| テレビ | 32V型前後 | 15/20（75%） | 14/14（100%） | 33/90（37%） |
| テレビ | 40〜45V型 | 43/60（72%） | 43/46（93%） | 76/180（42%） |
| テレビ | 48〜52V型 | 29/44（66%） | 29/35（83%） | 65/157（41%） |
| テレビ | 55V型前後 | 58/78（74%） | 58/61（95%） | 110/217（51%） |
| テレビ | 65V型前後 | 57/86（66%） | 57/63（90%） | 117/235（50%） |
| テレビ | 70V型以上 | 62/100（62%） | 62/68（91%） | 143/324（44%） |
| 冷凍庫 | 〜60L | 16/17（94%） | 16/16（100%） | 26/41（63%） |
| 冷凍庫 | 61〜120L | 34/44（77%） | 34/35（97%） | 71/137（52%） |
| 冷凍庫 | 121〜200L | 26/34（76%） | 26/28（93%） | 58/105（55%） |
| 冷凍庫 | 201〜300L | 12/14（86%） | 12/13（92%） | 18/23（78%） |
| 冷凍庫 | 301L〜 | 2/3（67%） | 2/3（67%） | 8/12（67%） |
| 炊飯器 | 3合炊き前後（〜0.72L） | 22/31（71%） | 22/24（92%） | 67/117（57%） |
| 炊飯器 | 5.5合炊き前後（0.8〜1.0L） | 59/71（83%） | 58/63（92%） | 143/202（71%） |
| 炊飯器 | 1升炊き前後（1.3L〜） | 37/40（92%） | 37/37（100%） | 68/86（79%） |
| 電子レンジ | 20L以下 | 50/73（68%） | 50/54（93%） | 107/243（44%） |
| 電子レンジ | 21〜29L | 39/49（80%） | 39/41（95%） | 79/118（67%） |
| 電子レンジ | 30L以上 | 23/26（88%） | 23/25（92%） | 49/60（82%） |
| 温水洗浄便座 | 貯湯式 | 36/39（92%） | 35/35（100%） | 75/105（71%） |
| 温水洗浄便座 | 瞬間式 | 33/37（89%） | 33/34（97%） | 73/106（69%） |
| シーリングライト | 6〜8畳 | 245/324（76%） | 233/239（97%） | 552/1,023（54%） |
| シーリングライト | 〜10畳 | 33/35（94%） | 30/30（100%） | 74/106（70%） |
| シーリングライト | 〜12畳 | 102/130（78%） | 97/99（98%） | 214/420（51%） |
| シーリングライト | 〜14畳 | 29/31（94%） | 28/28（100%） | 58/88（66%） |
| シーリングライト | 16畳以上 | 8/8（100%） | 8/8（100%） | 13/24（54%） |
| シーリングライト | 小型（4.5畳以下・廊下など） | 99/112（88%） | 99/99（100%） | 247/354（70%） |
| 食洗機 | 小型（〜30点） | 8/9（89%） | 8/8（100%） | 9/15（60%） |
| 食洗機 | 約5人分（31点〜） | 4/6（67%） | 4/4（100%） | 4/15（27%） |
| 洗濯機 | 縦型 7kg以下 | 25/33（76%） | 25/27（93%） | 61/97（63%） |
| 洗濯機 | 縦型 7.5〜9kg | 22/27（81%） | 22/25（88%） | 42/71（59%） |
| 洗濯機 | 縦型 10kg以上 | 24/26（92%） | 24/24（100%） | 43/75（57%） |
| 洗濯機 | ドラム式 | 24/26（92%） | 24/25（96%） | 54/70（77%） |
| 衣類乾燥除湿機 | 小型（〜8L/日） | 7/9（78%） | 7/8（88%） | 13/17（76%） |
| 衣類乾燥除湿機 | 中型（8〜15L/日） | 3/3（100%） | 3/3（100%） | 6/10（60%） |
| 衣類乾燥除湿機 | 大型（15L/日〜） | 5/6（83%） | 5/6（83%） | 5/9（56%） |
| エコキュート | 340L以下（一般地用） | 9/9（100%） | 9/9（100%） | 19/24（79%） |
| エコキュート | 370L（一般地用） | 88/99（89%） | 88/89（99%） | 194/251（77%） |
| エコキュート | 430〜470L（一般地用） | 85/89（96%） | 85/85（100%） | 188/235（80%） |
| エコキュート | 550L以上（一般地用） | 3/3（100%） | 3/3（100%） | 5/7（71%） |
| エコキュート | 370L以下（寒冷地用） | 29/34（85%） | 29/29（100%） | 59/76（78%） |
| エコキュート | 430L以上（寒冷地用） | 21/23（91%） | 21/21（100%） | 57/72（79%） |
| LED電球 | E26 40W形より暗い（485lm未満、ボール電球は400lm未満） | 8/8（100%） | 8/8（100%） | 16/19（84%） |
| LED電球 | E26 40W形相当（485〜809lm、ボール電球は400〜699lm） | 75/85（88%） | 75/75（100%） | 136/173（79%） |
| LED電球 | E26 60W形相当（810〜1,519lm、ボール電球は700〜1,339lm） | 69/76（91%） | 69/70（99%） | 144/186（77%） |
| LED電球 | E26 100W形相当以上（1,520lm以上、ボール電球は1,340lm以上） | 29/31（94%） | 29/29（100%） | 63/86（73%） |
| LED電球 | E17 40W形より暗い（440lm未満、ボール電球は400lm未満） | 16/18（89%） | 16/16（100%） | 32/37（86%） |
| LED電球 | E17 40W形相当（440〜759lm、ボール電球は400〜699lm） | 35/37（95%） | 35/35（100%） | 77/95（81%） |
| LED電球 | E17 60W形相当以上（760lm以上、ボール電球は700lm以上） | 36/40（90%） | 36/37（97%） | 74/86（86%） |
| ガステーブル | 水なし両面焼き | 18/20（90%） | 15/15（100%） | 33/50（66%） |
| ガステーブル | 水なし片面焼き | 19/24（79%） | 14/14（100%） | 40/67（60%） |
| ガステーブル | そのほか（グリルなし・水あり） | 5/5（100%） | 5/5（100%） | 6/9（67%） |

### メーカー別（収録機種の多い10社）

| ジャンル | メーカー | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 東芝 | 27/59（46%） | 27/30（90%） | 50/258（19%） |
| 冷蔵庫 | 三菱電機 | 22/58（38%） | 22/24（92%） | 52/211（25%） |
| 冷蔵庫 | シャープ | 21/38（55%） | 21/24（88%） | 53/157（34%） |
| 冷蔵庫 | AQUA | 23/36（64%） | 23/25（92%） | 46/121（38%） |
| 冷蔵庫 | パナソニック | 20/28（71%） | 20/21（95%） | 42/82（51%） |
| 冷蔵庫 | 日立 | 16/20（80%） | 16/18（89%） | 35/78（45%） |
| 冷蔵庫 | ハイセンス | 14/19（74%） | 14/15（93%） | 30/74（41%） |
| 冷蔵庫 | Haier | 16/25（64%） | 16/20（80%） | 36/67（54%） |
| 冷蔵庫 | アイリスオーヤマ | 22/24（92%） | 22/22（100%） | 46/62（74%） |
| 冷蔵庫 | COMFEE | 1/3（33%） | 1/2（50%） | 5/35（14%） |
| 冷蔵庫 | ほか25社 | 35/56（62%） | 35/37（95%） | 76/242（31%） |
| エアコン | 日立 | 108/188（57%） | 108/110（98%） | 234/741（32%） |
| エアコン | パナソニック | 127/164（77%） | 127/127（100%） | 285/525（54%） |
| エアコン | ダイキン工業 | 120/148（81%） | 120/121（99%） | 272/495（55%） |
| エアコン | 三菱電機 | 138/159（87%） | 137/141（97%） | 320/473（68%） |
| エアコン | ゼネラル | 75/93（81%） | 74/80（92%） | 192/262（73%） |
| エアコン | 東芝 | 37/65（57%） | 37/41（90%） | 98/250（39%） |
| エアコン | シャープ | 37/46（80%） | 37/39（95%） | 94/182（52%） |
| エアコン | コロナ | 33/36（92%） | 33/33（100%） | 87/108（81%） |
| エアコン | 三菱重工 | 16/19（84%） | 16/17（94%） | 30/61（49%） |
| エアコン | Haier | 5/8（62%） | 5/5（100%） | 15/44（34%） |
| エアコン | ほか7社 | 43/52（83%） | 43/45（96%） | 91/143（64%） |
| テレビ | TCL | 36/74（49%） | 35/37（95%） | 74/262（28%） |
| テレビ | ハイセンス | 40/74（54%） | 40/48（83%） | 80/212（38%） |
| テレビ | 東芝 | 48/60（80%） | 48/55（87%） | 116/148（78%） |
| テレビ | シャープ | 42/45（93%） | 42/45（93%） | 93/119（78%） |
| テレビ | パナソニック | 35/45（78%） | 35/36（97%） | 58/116（50%） |
| テレビ | ＬＧ | 10/21（48%） | 10/11（91%） | 20/97（21%） |
| テレビ | ソニー | 40/41（98%） | 40/41（98%） | 71/72（99%） |
| テレビ | APEX、QUALL | 5/11（45%） | 5/7（71%） | 9/34（26%） |
| テレビ | ORION | 7/8（88%） | 7/7（100%） | 11/34（32%） |
| テレビ | iFFALCON | 0/5（0%） | — | 0/30（0%） |
| テレビ | ほか21社 | 18/27（67%） | 18/18（100%） | 38/136（28%） |
| 冷凍庫 | Haier | 13/17（76%） | 13/16（81%） | 35/49（71%） |
| 冷凍庫 | アイリスオーヤマ | 12/15（80%） | 12/12（100%） | 30/41（73%） |
| 冷凍庫 | ＡＱＵＡ | 9/12（75%） | 9/9（100%） | 19/38（50%） |
| 冷凍庫 | MAXZEN | 12/15（80%） | 12/13（92%） | 14/26（54%） |
| 冷凍庫 | 三ツ星貿易 | 6/7（86%） | 6/6（100%） | 12/19（63%） |
| 冷凍庫 | 山善 | 6/6（100%） | 6/6（100%） | 7/16（44%） |
| 冷凍庫 | COMFEE | 0/2（0%） | — | 0/14（0%） |
| 冷凍庫 | Abitelax / Elabitax | 5/7（71%） | 5/5（100%） | 8/11（73%） |
| 冷凍庫 | ウィンコド | 3/4（75%） | 3/3（100%） | 5/11（45%） |
| 冷凍庫 | NAFCO | — | — | 0/10（0%） |
| 冷凍庫 | ほか21社 | 24/27（89%） | 24/25（96%） | 51/83（61%） |
| 炊飯器 | アイリスオーヤマ | 12/20（60%） | 12/13（92%） | 33/101（33%） |
| 炊飯器 | タイガー魔法瓶 | 36/42（86%） | 36/37（97%） | 63/91（69%） |
| 炊飯器 | ZOJIRUSHI | 27/29（93%） | 27/28（96%） | 64/69（93%） |
| 炊飯器 | 東芝 | 15/15（100%） | 15/15（100%） | 38/40（95%） |
| 炊飯器 | パナソニック | 10/11（91%） | 10/10（100%） | 23/26（88%） |
| 炊飯器 | 山善 | 3/8（38%） | 2/5（40%） | 9/22（41%） |
| 炊飯器 | 三菱電機 | 5/5（100%） | 5/5（100%） | 18/18（100%） |
| 炊飯器 | ニトリ | 0/1（0%） | — | 3/8（38%） |
| 炊飯器 | シャープ | 3/3（100%） | 3/3（100%） | 6/6（100%） |
| 炊飯器 | ツインバード | — | — | 5/6（83%） |
| 炊飯器 | ほか8社 | 7/8（88%） | 7/8（88%） | 16/18（89%） |
| 電子レンジ | アイリスオーヤマ | 9/17（53%） | 9/9（100%） | 26/94（28%） |
| 電子レンジ | 東芝 | 20/24（83%） | 20/24（83%） | 47/57（82%） |
| 電子レンジ | シャープ | 18/22（82%） | 18/20（90%） | 43/49（88%） |
| 電子レンジ | 山善 | 13/17（76%） | 13/13（100%） | 20/49（41%） |
| 電子レンジ | パナソニック | 10/11（91%） | 10/10（100%） | 23/35（66%） |
| 電子レンジ | ニトリ | 2/7（29%） | 2/2（100%） | 4/27（15%） |
| 電子レンジ | 日立 | 11/14（79%） | 11/12（92%） | 17/21（81%） |
| 電子レンジ | Haier | 8/8（100%） | 8/8（100%） | 14/14（100%） |
| 電子レンジ | ツインバード | 0/2（0%） | 0/1（0%） | 3/13（23%） |
| 電子レンジ | MAXZEN | 4/5（80%） | 4/4（100%） | 5/11（45%） |
| 電子レンジ | ほか14社 | 17/21（81%） | 17/17（100%） | 33/51（65%） |
| 温水洗浄便座 | TOTO | 18/21（86%） | 18/19（95%） | 39/66（59%） |
| 温水洗浄便座 | ＬＩＸＩＬ | 17/17（100%） | 17/17（100%） | 36/41（88%） |
| 温水洗浄便座 | パナソニック | 14/15（93%） | 13/13（100%） | 23/30（77%） |
| 温水洗浄便座 | 東芝 | 6/8（75%） | 6/6（100%） | 16/28（57%） |
| 温水洗浄便座 | アサヒ衛陶 | 5/5（100%） | 5/5（100%） | 11/14（79%） |
| 温水洗浄便座 | ジャニス | 4/4（100%） | 4/4（100%） | 9/14（64%） |
| 温水洗浄便座 | Haier | 2/3（67%） | 2/2（100%） | 5/7（71%） |
| 温水洗浄便座 | SANEI | 3/3（100%） | 3/3（100%） | 6/7（86%） |
| 温水洗浄便座 | さつき株式会社 | — | — | 2/2（100%） |
| 温水洗浄便座 | Kirei PLUS | — | — | 1/1（100%） |
| 温水洗浄便座 | ほか1社 | — | — | 0/1（0%） |
| シーリングライト | ドウシシャ | 34/69（49%） | 34/34（100%） | 77/322（24%） |
| シーリングライト | パナソニック | 121/127（95%） | 111/111（100%） | 262/293（89%） |
| シーリングライト | アイリスオーヤマ | 77/86（90%） | 75/78（96%） | 163/218（75%） |
| シーリングライト | 東芝 | 53/64（83%） | 52/53（98%） | 128/214（60%） |
| シーリングライト | ホタルクス | 35/49（71%） | 34/36（94%） | 97/166（58%） |
| シーリングライト | TAKIZUMI | 35/41（85%） | 32/34（94%） | 92/133（69%） |
| シーリングライト | OHM | 36/40（90%） | 36/36（100%） | 86/113（76%） |
| シーリングライト | 日立 | 0/13（0%） | — | 1/103（1%） |
| シーリングライト | オーデリック | 36/37（97%） | 33/33（100%） | 63/91（69%） |
| シーリングライト | 大光電機 | 33/34（97%） | 32/32（100%） | 60/81（74%） |
| シーリングライト | ほか18社 | 56/80（70%） | 56/56（100%） | 129/281（46%） |
| 食洗機 | パナソニック | 10/12（83%） | 10/10（100%） | 10/23（43%） |
| 食洗機 | AQUA | 2/3（67%） | 2/2（100%） | 3/7（43%） |
| 洗濯機 | AQUA | 21/27（78%） | 21/21（100%） | 45/107（42%） |
| 洗濯機 | パナソニック | 18/19（95%） | 18/19（95%） | 39/53（74%） |
| 洗濯機 | 東芝 | 17/21（81%） | 17/20（85%） | 37/50（74%） |
| 洗濯機 | シャープ | 24/25（96%） | 24/24（100%） | 38/45（84%） |
| 洗濯機 | ハイアール | 7/10（70%） | 7/8（88%） | 24/35（69%） |
| 洗濯機 | ハイセンス | 8/10（80%） | 8/9（89%） | 17/23（74%） |
| 衣類乾燥除湿機 | シャープ | 8/8（100%） | 8/8（100%） | 12/18（67%） |
| 衣類乾燥除湿機 | コロナ | 4/5（80%） | 4/5（80%） | 6/9（67%） |
| 衣類乾燥除湿機 | パナソニック | 3/5（60%） | 3/4（75%） | 6/9（67%） |
| エコキュート | ダイキン工業 | 68/72（94%） | 68/68（100%） | 166/179（93%） |
| エコキュート | パナソニック | 69/70（99%） | 69/69（100%） | 127/143（89%） |
| エコキュート | 三菱電機 | 31/34（91%） | 31/32（97%） | 74/99（75%） |
| エコキュート | コロナ | 30/32（94%） | 30/30（100%） | 63/76（83%） |
| エコキュート | 日立 | 24/27（89%） | 24/24（100%） | 56/64（88%） |
| エコキュート | 長府製作所 | 12/17（71%） | 12/12（100%） | 32/64（50%） |
| エコキュート | セキスイ | 0/1（0%） | — | 0/12（0%） |
| エコキュート | ハウステック | 0/1（0%） | — | 0/10（0%） |
| エコキュート | ユノカ | 0/2（0%） | — | 0/8（0%） |
| エコキュート | Takara standard | — | — | 0/6（0%） |
| エコキュート | ほか1社 | 1/1（100%） | 1/1（100%） | 4/4（100%） |
| LED電球 | OHM | 103/109（94%） | 103/104（99%） | 194/223（87%） |
| LED電球 | アイリスオーヤマ | 59/59（100%） | 59/59（100%） | 125/125（100%） |
| LED電球 | 東芝 | 37/38（97%） | 37/37（100%） | 78/87（90%） |
| LED電球 | NVC | 26/29（90%） | 26/26（100%） | 52/63（83%） |
| LED電球 | パナソニック | 28/28（100%） | 28/28（100%） | 57/57（100%） |
| LED電球 | ニトリ | 2/7（29%） | 2/3（67%） | 12/45（27%） |
| LED電球 | MAXZEN | 0/8（0%） | — | 0/25（0%） |
| LED電球 | LightBank | 0/3（0%） | — | 0/14（0%） |
| LED電球 | STYLED | 5/5（100%） | 5/5（100%） | 10/10（100%） |
| LED電球 | Abitelax / Elabitax | 0/1（0%） | — | 0/9（0%） |
| LED電球 | ほか7社 | 8/8（100%） | 8/8（100%） | 14/24（58%） |
| ガステーブル | リンナイ | 34/41（83%） | 26/26（100%） | 67/102（66%） |
| ガステーブル | パロマ | 8/8（100%） | 8/8（100%） | 12/24（50%） |

## 推移（新しい順、30回分）

| 日付 | 今日取れた | 価格あり | 429 | 所要時間 |
|---|---|---|---|---|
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

<!-- data: [{"date":"2026-12-28","minutes":240,"n429":68,"timeout":false,"rotated":"2026-12-27","thin":3,"genres":{"reizouko":{"checked":366,"found":217,"error":0,"recent":238,"recent_found":217,"total":1387,"fresh":471},"aircon":{"checked":978,"found":739,"error":0,"recent":759,"recent_found":737,"total":3284,"fresh":1718},"tv":{"checked":411,"found":281,"error":0,"recent":305,"recent_found":280,"total":1260,"fresh":570},"freezer":{"checked":112,"found":90,"error":0,"recent":95,"recent_found":90,"total":318,"fresh":181},"rice":{"checked":142,"found":118,"error":0,"recent":124,"recent_found":117,"total":405,"fresh":278},"microwave":{"checked":148,"found":112,"error":0,"recent":120,"recent_found":112,"total":421,"fresh":235},"toilet":{"checked":76,"found":69,"error":0,"recent":69,"recent_found":68,"total":211,"fresh":148},"light":{"checked":640,"found":516,"error":0,"recent":503,"recent_found":495,"total":2015,"fresh":1158},"dishwasher":{"checked":15,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":112,"found":95,"error":0,"recent":101,"recent_found":95,"total":313,"fresh":200},"dehumidifier":{"checked":18,"found":15,"error":0,"recent":17,"recent_found":15,"total":36,"fresh":24},"ecocute":{"checked":257,"found":235,"error":0,"recent":236,"recent_found":235,"total":665,"fresh":522},"bulb":{"checked":295,"found":268,"error":0,"recent":270,"recent_found":268,"total":682,"fresh":542},"gasstove":{"checked":49,"found":42,"error":0,"recent":34,"recent_found":34,"total":126,"fresh":79}}},{"date":"2026-12-27","minutes":213,"n429":55,"timeout":false,"rotated":"2026-12-26","thin":3,"genres":{"reizouko":{"checked":367,"found":217,"error":0,"recent":234,"recent_found":217,"total":1387,"fresh":475},"aircon":{"checked":1000,"found":766,"error":0,"recent":775,"recent_found":755,"total":3284,"fresh":1720},"tv":{"checked":371,"found":256,"error":0,"recent":274,"recent_found":253,"total":1260,"fresh":575},"freezer":{"checked":115,"found":91,"error":0,"recent":91,"recent_found":89,"total":318,"fresh":181},"rice":{"checked":153,"found":132,"error":0,"recent":134,"recent_found":129,"total":405,"fresh":278},"microwave":{"checked":118,"found":92,"error":0,"recent":98,"recent_found":92,"total":421,"fresh":235},"toilet":{"checked":82,"found":69,"error":0,"recent":70,"recent_found":69,"total":211,"fresh":147},"light":{"checked":614,"found":476,"error":0,"recent":451,"recent_found":446,"total":2015,"fresh":1137},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":120,"found":98,"error":0,"recent":103,"recent_found":98,"total":313,"fresh":200},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":19,"recent_found":18,"total":36,"fresh":24},"ecocute":{"checked":254,"found":232,"error":0,"recent":231,"recent_found":231,"total":665,"fresh":522},"bulb":{"checked":239,"found":216,"error":0,"recent":217,"recent_found":215,"total":682,"fresh":543},"gasstove":{"checked":48,"found":41,"error":0,"recent":27,"recent_found":27,"total":126,"fresh":72}}},{"date":"2026-12-26","minutes":194,"n429":23,"timeout":false,"rotated":"2026-12-25","thin":3,"genres":{"reizouko":{"checked":348,"found":211,"error":0,"recent":225,"recent_found":210,"total":1387,"fresh":475},"aircon":{"checked":999,"found":749,"error":0,"recent":752,"recent_found":736,"total":3284,"fresh":1711},"tv":{"checked":362,"found":249,"error":0,"recent":261,"recent_found":244,"total":1260,"fresh":574},"freezer":{"checked":107,"found":84,"error":0,"recent":87,"recent_found":84,"total":318,"fresh":179},"rice":{"checked":151,"found":135,"error":0,"recent":135,"recent_found":131,"total":405,"fresh":275},"microwave":{"checked":130,"found":103,"error":0,"recent":105,"recent_found":103,"total":421,"fresh":236},"toilet":{"checked":90,"found":78,"error":0,"recent":77,"recent_found":76,"total":211,"fresh":148},"light":{"checked":639,"found":514,"error":0,"recent":490,"recent_found":485,"total":2015,"fresh":1108},"dishwasher":{"checked":16,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":121,"found":102,"error":0,"recent":106,"recent_found":102,"total":313,"fresh":201},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":24},"ecocute":{"checked":233,"found":216,"error":0,"recent":206,"recent_found":205,"total":665,"fresh":521},"bulb":{"checked":277,"found":247,"error":0,"recent":168,"recent_found":167,"total":682,"fresh":542},"gasstove":{"checked":38,"found":34,"error":0,"recent":24,"recent_found":24,"total":126,"fresh":58}}},{"date":"2026-12-25","minutes":194,"n429":25,"timeout":false,"rotated":"2026-12-24","thin":3,"genres":{"reizouko":{"checked":379,"found":232,"error":0,"recent":240,"recent_found":227,"total":1387,"fresh":474},"aircon":{"checked":1035,"found":799,"error":0,"recent":762,"recent_found":749,"total":3284,"fresh":1702},"tv":{"checked":405,"found":285,"error":0,"recent":288,"recent_found":269,"total":1260,"fresh":571},"freezer":{"checked":118,"found":98,"error":0,"recent":96,"recent_found":91,"total":318,"fresh":179},"rice":{"checked":157,"found":133,"error":0,"recent":137,"recent_found":133,"total":405,"fresh":272},"microwave":{"checked":156,"found":126,"error":0,"recent":129,"recent_found":124,"total":421,"fresh":236},"toilet":{"checked":77,"found":72,"error":0,"recent":70,"recent_found":70,"total":211,"fresh":146},"light":{"checked":655,"found":529,"error":0,"recent":501,"recent_found":494,"total":2015,"fresh":1079},"dishwasher":{"checked":14,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":137,"found":114,"error":0,"recent":118,"recent_found":113,"total":313,"fresh":202},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":270,"found":251,"error":0,"recent":181,"recent_found":181,"total":665,"fresh":510},"bulb":{"checked":239,"found":222,"error":0,"recent":157,"recent_found":157,"total":682,"fresh":462},"gasstove":{"checked":40,"found":34,"error":0,"recent":26,"recent_found":26,"total":126,"fresh":48}}},{"date":"2026-12-24","minutes":197,"n429":44,"timeout":false,"rotated":"2026-12-23","thin":3,"genres":{"reizouko":{"checked":343,"found":207,"error":0,"recent":214,"recent_found":201,"total":1408,"fresh":486},"aircon":{"checked":984,"found":744,"error":0,"recent":705,"recent_found":694,"total":3284,"fresh":1654},"tv":{"checked":350,"found":241,"error":0,"recent":242,"recent_found":226,"total":1260,"fresh":559},"freezer":{"checked":95,"found":74,"error":0,"recent":74,"recent_found":70,"total":328,"fresh":174},"rice":{"checked":161,"found":135,"error":0,"recent":134,"recent_found":130,"total":433,"fresh":290},"microwave":{"checked":130,"found":99,"error":0,"recent":95,"recent_found":91,"total":423,"fresh":235},"toilet":{"checked":75,"found":66,"error":0,"recent":64,"recent_found":64,"total":211,"fresh":144},"light":{"checked":578,"found":449,"error":0,"recent":418,"recent_found":411,"total":2015,"fresh":1049},"dishwasher":{"checked":13,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":107,"found":88,"error":0,"recent":86,"recent_found":84,"total":313,"fresh":202},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":227,"found":210,"error":0,"recent":137,"recent_found":137,"total":665,"fresh":440},"bulb":{"checked":196,"found":180,"error":0,"recent":105,"recent_found":104,"total":682,"fresh":397},"gasstove":{"checked":36,"found":31,"error":0,"recent":16,"recent_found":16,"total":126,"fresh":40}}},{"date":"2026-12-22","minutes":185,"n429":35,"timeout":false,"rotated":"2026-12-22","thin":3,"genres":{"reizouko":{"checked":344,"found":205,"error":0,"recent":206,"recent_found":200,"total":1402,"fresh":481},"aircon":{"checked":923,"found":695,"error":0,"recent":635,"recent_found":628,"total":3284,"fresh":1606},"tv":{"checked":361,"found":264,"error":0,"recent":261,"recent_found":251,"total":1240,"fresh":545},"freezer":{"checked":127,"found":98,"error":0,"recent":95,"recent_found":92,"total":328,"fresh":173},"rice":{"checked":148,"found":120,"error":0,"recent":112,"recent_found":109,"total":430,"fresh":287},"microwave":{"checked":144,"found":117,"error":0,"recent":112,"recent_found":111,"total":417,"fresh":227},"toilet":{"checked":70,"found":60,"error":0,"recent":57,"recent_found":56,"total":211,"fresh":143},"light":{"checked":574,"found":448,"error":0,"recent":412,"recent_found":406,"total":2012,"fresh":1027},"dishwasher":{"checked":17,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":116,"found":97,"error":0,"recent":95,"recent_found":93,"total":313,"fresh":198},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":25},"ecocute":{"checked":190,"found":172,"error":0,"recent":110,"recent_found":110,"total":664,"fresh":368},"bulb":{"checked":184,"found":164,"error":0,"recent":77,"recent_found":77,"total":681,"fresh":321},"gasstove":{"checked":28,"found":25,"error":0,"recent":0,"recent_found":0,"total":126,"fresh":25}}},{"date":"2026-12-21","minutes":191,"n429":46,"timeout":false,"rotated":"2026-12-21","thin":3,"genres":{"reizouko":{"checked":353,"found":219,"error":0,"recent":211,"recent_found":207,"total":1402,"fresh":477},"aircon":{"checked":925,"found":706,"error":0,"recent":640,"recent_found":636,"total":3277,"fresh":1539},"tv":{"checked":332,"found":233,"error":0,"recent":218,"recent_found":211,"total":1240,"fresh":532},"freezer":{"checked":102,"found":78,"error":0,"recent":75,"recent_found":74,"total":328,"fresh":168},"rice":{"checked":144,"found":125,"error":0,"recent":94,"recent_found":92,"total":421,"fresh":276},"microwave":{"checked":132,"found":102,"error":0,"recent":67,"recent_found":67,"total":417,"fresh":222},"toilet":{"checked":76,"found":68,"error":0,"recent":46,"recent_found":46,"total":211,"fresh":141},"light":{"checked":570,"found":452,"error":0,"recent":279,"recent_found":275,"total":2002,"fresh":985},"dishwasher":{"checked":12,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":106,"found":90,"error":0,"recent":70,"recent_found":69,"total":313,"fresh":195},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":17,"recent_found":17,"total":36,"fresh":23},"ecocute":{"checked":211,"found":182,"error":0,"recent":89,"recent_found":89,"total":659,"fresh":306},"bulb":{"checked":139,"found":127,"error":0,"recent":61,"recent_found":61,"total":681,"fresh":234}}},{"date":"2026-12-20","minutes":274,"n429":111,"timeout":false,"rotated":"2026-12-20","thin":true,"genres":{"reizouko":{"checked":413,"found":279,"error":0,"recent":260,"recent_found":255,"total":1402,"fresh":465},"aircon":{"checked":1069,"found":847,"error":0,"recent":612,"recent_found":607,"total":3277,"fresh":1469},"tv":{"checked":426,"found":314,"error":0,"recent":242,"recent_found":234,"total":1240,"fresh":510},"freezer":{"checked":128,"found":108,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":164},"rice":{"checked":175,"found":155,"error":0,"recent":118,"recent_found":116,"total":421,"fresh":243},"microwave":{"checked":145,"found":115,"error":0,"recent":90,"recent_found":88,"total":417,"fresh":187},"toilet":{"checked":77,"found":70,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":119},"light":{"checked":592,"found":472,"error":0,"recent":329,"recent_found":325,"total":1882,"fresh":808},"dishwasher":{"checked":14,"found":11,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":122,"found":111,"error":0,"recent":89,"recent_found":88,"total":313,"fresh":174},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":22},"ecocute":{"checked":170,"found":149,"error":0,"recent":76,"recent_found":76,"total":659,"fresh":213},"bulb":{"checked":154,"found":129,"error":0,"recent":35,"recent_found":35,"total":681,"fresh":168}}},{"date":"2026-12-19","minutes":221,"n429":69,"timeout":false,"rotated":"2026-12-19","thin":true,"genres":{"reizouko":{"checked":412,"found":271,"error":0,"recent":251,"recent_found":245,"total":1402,"fresh":441},"aircon":{"checked":984,"found":766,"error":0,"recent":537,"recent_found":533,"total":3216,"fresh":1230},"tv":{"checked":361,"found":258,"error":0,"recent":192,"recent_found":186,"total":1229,"fresh":430},"freezer":{"checked":117,"found":93,"error":0,"recent":65,"recent_found":64,"total":328,"fresh":150},"rice":{"checked":139,"found":119,"error":0,"recent":92,"recent_found":90,"total":420,"fresh":204},"microwave":{"checked":117,"found":97,"error":0,"recent":76,"recent_found":76,"total":417,"fresh":160},"toilet":{"checked":83,"found":72,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":99},"light":{"checked":552,"found":418,"error":0,"recent":299,"recent_found":297,"total":1841,"fresh":662},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":118,"found":100,"error":0,"recent":64,"recent_found":63,"total":313,"fresh":151},"dehumidifier":{"checked":19,"found":17,"error":0,"recent":16,"recent_found":15,"total":36,"fresh":21},"ecocute":{"checked":134,"found":112,"error":0,"recent":44,"recent_found":44,"total":659,"fresh":140},"bulb":{"checked":96,"found":75,"error":0,"recent":0,"recent_found":0,"total":681,"fresh":75}}},{"date":"2026-12-18","minutes":223,"n429":43,"timeout":false,"rotated":"2026-12-18","genres":{"reizouko":{"checked":539,"found":409,"error":0,"recent":398,"recent_found":392,"total":1402,"fresh":415},"aircon":{"checked":1233,"found":994,"error":0,"recent":782,"recent_found":778,"total":3216,"fresh":998},"tv":{"checked":457,"found":353,"error":0,"recent":281,"recent_found":275,"total":1217,"fresh":359},"freezer":{"checked":144,"found":119,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":121},"rice":{"checked":191,"found":172,"error":0,"recent":132,"recent_found":129,"total":415,"fresh":175},"microwave":{"checked":164,"found":138,"error":0,"recent":116,"recent_found":115,"total":417,"fresh":139},"toilet":{"checked":90,"found":78,"error":0,"recent":55,"recent_found":55,"total":211,"fresh":78},"light":{"checked":663,"found":537,"error":0,"recent":403,"recent_found":398,"total":1839,"fresh":542},"dishwasher":{"checked":17,"found":12,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":129,"found":115,"error":0,"recent":90,"recent_found":89,"total":313,"fresh":116},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":18,"recent_found":18,"total":36,"fresh":19},"ecocute":{"checked":90,"found":74,"error":0,"recent":0,"recent_found":0,"total":592,"fresh":74}}},{"date":"2026-12-17","minutes":253,"n429":54,"timeout":false,"rotated":"2026-12-17","genres":{"reizouko":{"checked":545,"found":408,"error":0,"recent":395,"recent_found":394,"total":1375,"fresh":409},"aircon":{"checked":1007,"found":782,"error":0,"recent":586,"recent_found":584,"total":2930,"fresh":784},"tv":{"checked":384,"found":280,"error":0,"recent":211,"recent_found":209,"total":1170,"fresh":282},"freezer":{"checked":112,"found":94,"error":0,"recent":73,"recent_found":71,"total":296,"fresh":96},"rice":{"checked":152,"found":131,"error":0,"recent":81,"recent_found":80,"total":404,"fresh":132},"microwave":{"checked":138,"found":116,"error":0,"recent":74,"recent_found":74,"total":384,"fresh":116},"toilet":{"checked":62,"found":57,"error":0,"recent":38,"recent_found":38,"total":200,"fresh":57},"light":{"checked":522,"found":404,"error":0,"recent":256,"recent_found":256,"total":1777,"fresh":404},"dishwasher":{"checked":13,"found":11,"error":0,"recent":9,"recent_found":9,"total":30,"fresh":11},"washer":{"checked":109,"found":90,"error":0,"recent":55,"recent_found":55,"total":313,"fresh":90},"dehumidifier":{"checked":21,"found":18,"error":0,"recent":10,"recent_found":10,"total":36,"fresh":18}}},{"date":"2026-12-16","minutes":138,"n429":22,"timeout":false,"genres":{"reizouko":{"checked":517,"found":393,"error":0,"recent":380,"recent_found":378,"total":1369,"fresh":395},"aircon":{"checked":825,"found":599,"error":0,"recent":368,"recent_found":368,"total":2923,"fresh":599},"tv":{"checked":301,"found":209,"error":0,"recent":125,"recent_found":123,"total":1159,"fresh":211},"freezer":{"checked":91,"found":72,"error":0,"recent":47,"recent_found":45,"total":286,"fresh":74},"rice":{"checked":104,"found":81,"error":0,"recent":30,"recent_found":29,"total":388,"fresh":82},"microwave":{"checked":101,"found":74,"error":0,"recent":34,"recent_found":34,"total":378,"fresh":74},"toilet":{"checked":47,"found":39,"error":0,"recent":15,"recent_found":15,"total":191,"fresh":39},"light":{"checked":381,"found":258,"error":0,"recent":112,"recent_found":112,"total":1756,"fresh":258},"dishwasher":{"checked":12,"found":9,"error":0,"recent":1,"recent_found":1,"total":30,"fresh":9},"washer":{"checked":59,"found":55,"error":0,"recent":15,"recent_found":15,"total":209,"fresh":55},"dehumidifier":{"checked":11,"found":10,"error":0,"recent":0,"recent_found":0,"total":29,"fresh":10}}}] -->
