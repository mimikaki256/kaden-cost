# 価格の定期取得の要約

`scripts/fetch_prices.py` が定期取得のたびに自動で書き換える（手で編集しない）。

- 「今日取れた」：その日に調べた機種のうち、価格が取れた機種。価格が取れていない機種は週1回だけ調べるため、日によって調べる機種が違う
- 「価格あり」：全機種のうち、7日以内の価格がある機種（サイトに価格が載る機種）
- 「最近あった機種」：調べる前の時点で14日以内の価格があった機種。ここが下がったら、照合や API の不調を疑う

## 2026-12-27

- 今日取れた：2,715/3,515（77%）
- 価格あり：6,122/11,153（55%）
- 所要時間：213分／429（利用制限）：55回／エラーで調べられなかった機種：0

### 前回から大きく変わった点

前回は 2026-12-26。

- 調べる機種が多いため、価格が取れている機種も2日おきに調べた（調べた機種数が前回より減る）
- 価格の急変（直前の価格から30%以上）：9機種

| ジャンル | 型番 | 直前の価格 | 今日 | 変化 | 今日の商品名 |
|---|---|---|---|---|---|
| 炊飯器 | KS-CF05E | 34,000円（2026-12-26） | 9,200円 | -73% | シャープ SHARP 炊飯器 KS-CF05E-B [ブラック系] |
| 電子レンジ | KMB-F2203 | 24,200円（2026-12-24） | 35,310円 | +46% | 【代引不可】アイリスオーヤマ 電子レンジ KMB-F2203 [ブラック] |
| テレビ | K-75XR50 | 288,000円（2026-12-26） | 414,678円 | +44% | SONY BRAVIA 4K液晶テレビ 75V型 K-75XR50 1台（直送品） |
| エアコン | MSZ-ZY7126S | 441,980円（2026-12-24） | 249,131円 | -44% | 三菱(MITSUBISHI) エアコン 23畳用 7.1kW 三菱 ルームエアコン霧ヶ峰 ZYシリーズ MSZ-ZY71 |
| シーリングライト | CL6DL-HADCF | 8,858円（2026-12-24） | 5,478円 | -38% | アイリスオーヤマ CL6DL-HADCF LEDシーリングライト 主に6畳用 |
| 洗濯機 | TW-137XH6L | 242,280円（2026-12-24） | 328,000円 | +35% | ドラム式洗濯乾燥機【標準設置費込】東芝 洗濯13kg/乾燥7kg 右開き ヒートポンプ式 液体洗剤・柔軟剤自動投入 温水 |
| 洗濯機 | ES-GE5J | 64,800円（2026-12-24） | 42,000円 | -35% | シャープ 洗濯機 ES-GE5J-W |
| LED電球 | LDG6D-GAG24 | 656円（2026-12-24） | 871円 | +33% | OHM オーム電機 LED電球 ボール球形(60形相当/825lm/昼光色/G95/E26/全方向配光240°/密閉形器 |
| 炊飯器 | RC-5XT | 24,767円（2026-12-24） | 16,772円 | -32% | TOSHIBA RC-5XT-W(ホワイト)IH炊飯ジャー 炊飯器 3合 |

### ジャンル別

| ジャンル | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|
| 冷蔵庫 | 217/367（59%） | 217/234（93%） | 475/1,387（34%） |
| エアコン | 766/1,000（77%） | 755/775（97%） | 1,720/3,284（52%） |
| テレビ | 256/371（69%） | 253/274（92%） | 575/1,260（46%） |
| 冷凍庫 | 91/115（79%） | 89/91（98%） | 181/318（57%） |
| 炊飯器 | 132/153（86%） | 129/134（96%） | 278/405（69%） |
| 電子レンジ | 92/118（78%） | 92/98（94%） | 235/421（56%） |
| 温水洗浄便座 | 69/82（84%） | 69/70（99%） | 147/211（70%） |
| シーリングライト | 476/614（78%） | 446/451（99%） | 1,137/2,015（56%） |
| 食洗機 | 11/14（79%） | 11/11（100%） | 13/30（43%） |
| 洗濯機 | 98/120（82%） | 98/103（95%） | 200/313（64%） |
| 衣類乾燥除湿機 | 18/20（90%） | 18/19（95%） | 24/36（67%） |
| エコキュート | 232/254（91%） | 231/231（100%） | 522/665（78%） |
| LED電球 | 216/239（90%） | 215/217（99%） | 543/682（80%） |
| ガステーブル | 41/48（85%） | 27/27（100%） | 72/126（57%） |

### 区分別

| ジャンル | 区分 | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 〜200L（一人暮らし） | 78/121（64%） | 78/83（94%） | 173/425（41%） |
| 冷蔵庫 | 201〜350L（1〜2人） | 34/57（60%） | 34/36（94%） | 92/244（38%） |
| 冷蔵庫 | 351〜450L（2〜3人） | 34/51（67%） | 34/36（94%） | 75/210（36%） |
| 冷蔵庫 | 451〜550L（3〜4人） | 51/94（54%） | 51/59（86%） | 100/364（27%） |
| 冷蔵庫 | 551L〜（4人以上） | 20/44（45%） | 20/20（100%） | 35/144（24%） |
| エアコン | 2.2kW（おもに6畳用） | 101/139（73%） | 100/105（95%） | 241/478（50%） |
| エアコン | 2.5kW（おもに8畳用） | 101/135（75%） | 96/100（96%） | 229/461（50%） |
| エアコン | 2.8kW（おもに10畳用） | 112/147（76%） | 111/114（97%） | 265/526（50%） |
| エアコン | 3.6kW（おもに12畳用） | 66/94（70%） | 65/67（97%） | 153/284（54%） |
| エアコン | 4.0kW（おもに14畳用） | 130/166（78%） | 128/130（98%） | 262/502（52%） |
| エアコン | 5.6kW（おもに18畳用） | 110/145（76%） | 109/110（99%） | 230/429（54%） |
| エアコン | 6.3kW以上（おもに20畳以上） | 146/174（84%） | 146/149（98%） | 340/604（56%） |
| テレビ | 24V型以下 | 15/20（75%） | 15/16（94%） | 27/57（47%） |
| テレビ | 32V型前後 | 19/30（63%） | 19/19（100%） | 32/90（36%） |
| テレビ | 40〜45V型 | 29/43（67%） | 29/32（91%） | 77/180（43%） |
| テレビ | 48〜52V型 | 28/49（57%） | 28/33（85%） | 67/157（43%） |
| テレビ | 55V型前後 | 51/66（77%） | 49/52（94%） | 110/217（51%） |
| テレビ | 65V型前後 | 44/64（69%） | 44/47（94%） | 117/235（50%） |
| テレビ | 70V型以上 | 70/99（71%） | 69/75（92%） | 145/324（45%） |
| 冷凍庫 | 〜60L | 14/15（93%） | 14/14（100%） | 26/41（63%） |
| 冷凍庫 | 61〜120L | 35/44（80%） | 33/33（100%） | 71/137（52%） |
| 冷凍庫 | 121〜200L | 27/39（69%） | 27/27（100%） | 58/105（55%） |
| 冷凍庫 | 201〜300L | 11/12（92%） | 11/12（92%） | 18/23（78%） |
| 冷凍庫 | 301L〜 | 4/5（80%） | 4/5（80%） | 8/12（67%） |
| 炊飯器 | 3合炊き前後（〜0.72L） | 40/47（85%） | 39/41（95%） | 67/117（57%） |
| 炊飯器 | 5.5合炊き前後（0.8〜1.0L） | 61/74（82%） | 59/62（95%） | 143/202（71%） |
| 炊飯器 | 1升炊き前後（1.3L〜） | 31/32（97%） | 31/31（100%） | 68/86（79%） |
| 電子レンジ | 20L以下 | 42/63（67%） | 42/45（93%） | 107/243（44%） |
| 電子レンジ | 21〜29L | 31/34（91%） | 31/32（97%） | 79/118（67%） |
| 電子レンジ | 30L以上 | 19/21（90%） | 19/21（90%） | 49/60（82%） |
| 温水洗浄便座 | 貯湯式 | 31/35（89%） | 31/31（100%） | 74/105（70%） |
| 温水洗浄便座 | 瞬間式 | 38/47（81%） | 38/39（97%） | 73/106（69%） |
| シーリングライト | 6〜8畳 | 228/303（75%） | 204/208（98%） | 540/1,023（53%） |
| シーリングライト | 〜10畳 | 32/38（84%） | 30/30（100%） | 71/106（67%） |
| シーリングライト | 〜12畳 | 86/117（74%） | 84/85（99%） | 209/420（50%） |
| シーリングライト | 〜14畳 | 22/27（81%） | 21/21（100%） | 57/88（65%） |
| シーリングライト | 16畳以上 | 6/10（60%） | 6/6（100%） | 13/24（54%） |
| シーリングライト | 小型（4.5畳以下・廊下など） | 102/119（86%） | 101/101（100%） | 247/354（70%） |
| 食洗機 | 小型（〜30点） | 7/9（78%） | 7/7（100%） | 9/15（60%） |
| 食洗機 | 約5人分（31点〜） | 4/5（80%） | 4/4（100%） | 4/15（27%） |
| 洗濯機 | 縦型 7kg以下 | 35/42（83%） | 35/37（95%） | 61/97（63%） |
| 洗濯機 | 縦型 7.5〜9kg | 18/24（75%） | 18/20（90%） | 42/71（59%） |
| 洗濯機 | 縦型 10kg以上 | 20/25（80%） | 20/20（100%） | 43/75（57%） |
| 洗濯機 | ドラム式 | 25/29（86%） | 25/26（96%） | 54/70（77%） |
| 衣類乾燥除湿機 | 小型（〜8L/日） | 7/7（100%） | 7/7（100%） | 13/17（76%） |
| 衣類乾燥除湿機 | 中型（8〜15L/日） | 6/7（86%） | 6/6（100%） | 6/10（60%） |
| 衣類乾燥除湿機 | 大型（15L/日〜） | 5/6（83%） | 5/6（83%） | 5/9（56%） |
| エコキュート | 340L以下（一般地用） | 8/10（80%） | 8/8（100%） | 19/24（79%） |
| エコキュート | 370L（一般地用） | 85/94（90%） | 85/85（100%） | 194/251（77%） |
| エコキュート | 430〜470L（一般地用） | 80/87（92%） | 79/79（100%） | 188/235（80%） |
| エコキュート | 550L以上（一般地用） | 5/5（100%） | 5/5（100%） | 5/7（71%） |
| エコキュート | 370L以下（寒冷地用） | 29/32（91%） | 29/29（100%） | 59/76（78%） |
| エコキュート | 430L以上（寒冷地用） | 25/26（96%） | 25/25（100%） | 57/72（79%） |
| LED電球 | E26 40W形より暗い（485lm未満、ボール電球は400lm未満） | 4/4（100%） | 4/4（100%） | 16/19（84%） |
| LED電球 | E26 40W形相当（485〜809lm、ボール電球は400〜699lm） | 45/47（96%） | 45/45（100%） | 136/173（79%） |
| LED電球 | E26 60W形相当（810〜1,519lm、ボール電球は700〜1,339lm） | 69/81（85%） | 68/69（99%） | 144/186（77%） |
| LED電球 | E26 100W形相当以上（1,520lm以上、ボール電球は1,340lm以上） | 24/26（92%） | 24/24（100%） | 63/86（73%） |
| LED電球 | E17 40W形より暗い（440lm未満、ボール電球は400lm未満） | 13/13（100%） | 13/13（100%） | 32/37（86%） |
| LED電球 | E17 40W形相当（440〜759lm、ボール電球は400〜699lm） | 30/34（88%） | 30/30（100%） | 77/95（81%） |
| LED電球 | E17 60W形相当以上（760lm以上、ボール電球は700lm以上） | 31/34（91%） | 31/32（97%） | 75/86（87%） |
| ガステーブル | 水なし両面焼き | 16/18（89%） | 9/9（100%） | 31/50（62%） |
| ガステーブル | 水なし片面焼き | 21/25（84%） | 14/14（100%） | 35/67（52%） |
| ガステーブル | そのほか（グリルなし・水あり） | 4/5（80%） | 4/4（100%） | 6/9（67%） |

### メーカー別（収録機種の多い10社）

| ジャンル | メーカー | 今日取れた | うち最近あった機種 | 価格あり |
|---|---|---|---|---|
| 冷蔵庫 | 東芝 | 27/63（43%） | 27/30（90%） | 50/258（19%） |
| 冷蔵庫 | 三菱電機 | 21/44（48%） | 21/23（91%） | 52/211（25%） |
| 冷蔵庫 | シャープ | 20/38（53%） | 20/22（91%） | 53/157（34%） |
| 冷蔵庫 | AQUA | 13/22（59%） | 13/15（87%） | 46/121（38%） |
| 冷蔵庫 | パナソニック | 20/26（77%） | 20/20（100%） | 42/82（51%） |
| 冷蔵庫 | 日立 | 21/31（68%） | 21/23（91%） | 35/78（45%） |
| 冷蔵庫 | ハイセンス | 16/26（62%） | 16/17（94%） | 30/74（41%） |
| 冷蔵庫 | Haier | 15/22（68%） | 15/19（79%） | 40/67（60%） |
| 冷蔵庫 | アイリスオーヤマ | 21/22（95%） | 21/21（100%） | 46/62（74%） |
| 冷蔵庫 | COMFEE | 3/7（43%） | 3/4（75%） | 5/35（14%） |
| 冷蔵庫 | ほか25社 | 40/66（61%） | 40/40（100%） | 76/242（31%） |
| エアコン | 日立 | 105/162（65%） | 104/106（98%） | 235/741（32%） |
| エアコン | パナソニック | 131/168（78%） | 130/130（100%） | 285/525（54%） |
| エアコン | ダイキン工業 | 128/172（74%） | 126/127（99%） | 272/495（55%） |
| エアコン | 三菱電機 | 143/162（88%） | 140/142（99%） | 319/473（67%） |
| エアコン | ゼネラル | 85/99（86%） | 83/88（94%） | 192/262（73%） |
| エアコン | 東芝 | 35/59（59%） | 35/39（90%） | 99/250（40%） |
| エアコン | シャープ | 43/57（75%） | 43/45（96%） | 94/182（52%） |
| エアコン | コロナ | 34/38（89%） | 32/32（100%） | 87/108（81%） |
| エアコン | 三菱重工 | 14/20（70%） | 14/16（88%） | 31/61（51%） |
| エアコン | Haier | 7/8（88%） | 7/7（100%） | 15/44（34%） |
| エアコン | ほか7社 | 41/55（75%） | 41/43（95%） | 91/143（64%） |
| テレビ | TCL | 45/65（69%） | 45/47（96%） | 73/262（28%） |
| テレビ | ハイセンス | 33/59（56%） | 33/39（85%） | 82/212（39%） |
| テレビ | 東芝 | 57/67（85%） | 56/63（89%） | 118/148（80%） |
| テレビ | シャープ | 38/46（83%） | 36/39（92%） | 95/119（80%） |
| テレビ | パナソニック | 19/29（66%） | 19/19（100%） | 58/116（50%） |
| テレビ | ＬＧ | 9/19（47%） | 9/9（100%） | 20/97（21%） |
| テレビ | ソニー | 29/30（97%） | 29/30（97%） | 71/72（99%） |
| テレビ | APEX、QUALL | 3/5（60%） | 3/5（60%） | 9/34（26%） |
| テレビ | ORION | 5/8（62%） | 5/5（100%） | 11/34（32%） |
| テレビ | iFFALCON | 0/5（0%） | — | 0/30（0%） |
| テレビ | ほか21社 | 18/38（47%） | 18/18（100%） | 38/136（28%） |
| 冷凍庫 | Haier | 18/21（86%） | 18/19（95%） | 35/49（71%） |
| 冷凍庫 | アイリスオーヤマ | 16/18（89%） | 16/16（100%） | 30/41（73%） |
| 冷凍庫 | ＡＱＵＡ | 9/11（82%） | 9/9（100%） | 19/38（50%） |
| 冷凍庫 | MAXZEN | 13/16（81%） | 13/14（93%） | 14/26（54%） |
| 冷凍庫 | 三ツ星貿易 | 4/5（80%） | 4/4（100%） | 12/19（63%） |
| 冷凍庫 | 山善 | 3/4（75%） | 1/1（100%） | 7/16（44%） |
| 冷凍庫 | COMFEE | 0/2（0%） | — | 0/14（0%） |
| 冷凍庫 | Abitelax / Elabitax | 4/4（100%） | 4/4（100%） | 8/11（73%） |
| 冷凍庫 | ウィンコド | 2/2（100%） | 2/2（100%） | 5/11（45%） |
| 冷凍庫 | NAFCO | 0/3（0%） | — | 0/10（0%） |
| 冷凍庫 | ほか21社 | 22/29（76%） | 22/22（100%） | 51/83（61%） |
| 炊飯器 | アイリスオーヤマ | 16/29（55%） | 15/17（88%） | 33/101（33%） |
| 炊飯器 | タイガー魔法瓶 | 29/31（94%） | 28/29（97%） | 64/91（70%） |
| 炊飯器 | ZOJIRUSHI | 31/31（100%） | 30/30（100%） | 64/69（93%） |
| 炊飯器 | 東芝 | 16/16（100%） | 16/16（100%） | 38/40（95%） |
| 炊飯器 | パナソニック | 12/12（100%） | 12/12（100%） | 23/26（88%） |
| 炊飯器 | 山善 | 3/7（43%） | 3/4（75%） | 8/22（36%） |
| 炊飯器 | 三菱電機 | 8/8（100%） | 8/8（100%） | 18/18（100%） |
| 炊飯器 | ニトリ | 2/3（67%） | 2/2（100%） | 3/8（38%） |
| 炊飯器 | シャープ | 4/4（100%） | 4/4（100%） | 6/6（100%） |
| 炊飯器 | ツインバード | 4/4（100%） | 4/4（100%） | 5/6（83%） |
| 炊飯器 | ほか8社 | 7/8（88%） | 7/8（88%） | 16/18（89%） |
| 電子レンジ | アイリスオーヤマ | 13/22（59%） | 13/13（100%） | 26/94（28%） |
| 電子レンジ | 東芝 | 21/25（84%） | 21/24（88%） | 47/57（82%） |
| 電子レンジ | シャープ | 15/16（94%） | 15/16（94%） | 43/49（88%） |
| 電子レンジ | 山善 | 5/8（62%） | 5/5（100%） | 20/49（41%） |
| 電子レンジ | パナソニック | 11/11（100%） | 11/11（100%） | 23/35（66%） |
| 電子レンジ | ニトリ | 1/5（20%） | 1/1（100%） | 4/27（15%） |
| 電子レンジ | 日立 | 7/9（78%） | 7/8（88%） | 17/21（81%） |
| 電子レンジ | Haier | 4/4（100%） | 4/4（100%） | 14/14（100%） |
| 電子レンジ | ツインバード | 2/4（50%） | 2/3（67%） | 3/13（23%） |
| 電子レンジ | MAXZEN | 3/3（100%） | 3/3（100%） | 5/11（45%） |
| 電子レンジ | ほか14社 | 10/11（91%） | 10/10（100%） | 33/51（65%） |
| 温水洗浄便座 | TOTO | 21/29（72%） | 21/22（95%） | 39/66（59%） |
| 温水洗浄便座 | ＬＩＸＩＬ | 16/18（89%） | 16/16（100%） | 36/41（88%） |
| 温水洗浄便座 | パナソニック | 8/10（80%） | 8/8（100%） | 22/30（73%） |
| 温水洗浄便座 | 東芝 | 9/10（90%） | 9/9（100%） | 16/28（57%） |
| 温水洗浄便座 | アサヒ衛陶 | 5/5（100%） | 5/5（100%） | 11/14（79%） |
| 温水洗浄便座 | ジャニス | 3/3（100%） | 3/3（100%） | 9/14（64%） |
| 温水洗浄便座 | Haier | 2/2（100%） | 2/2（100%） | 5/7（71%） |
| 温水洗浄便座 | SANEI | 3/3（100%） | 3/3（100%） | 6/7（86%） |
| 温水洗浄便座 | さつき株式会社 | 1/1（100%） | 1/1（100%） | 2/2（100%） |
| 温水洗浄便座 | Kirei PLUS | 1/1（100%） | 1/1（100%） | 1/1（100%） |
| 温水洗浄便座 | ほか1社 | — | — | 0/1（0%） |
| シーリングライト | ドウシシャ | 31/66（47%） | 29/29（100%） | 77/322（24%） |
| シーリングライト | パナソニック | 106/109（97%） | 97/97（100%） | 252/293（86%） |
| シーリングライト | アイリスオーヤマ | 74/84（88%） | 71/74（96%） | 161/218（74%） |
| シーリングライト | 東芝 | 50/59（85%） | 49/49（100%） | 127/214（59%） |
| シーリングライト | ホタルクス | 53/68（78%） | 49/51（96%） | 96/166（58%） |
| シーリングライト | TAKIZUMI | 33/41（80%） | 32/32（100%） | 89/133（67%） |
| シーリングライト | OHM | 39/45（87%） | 39/39（100%） | 86/113（76%） |
| シーリングライト | 日立 | 0/15（0%） | — | 1/103（1%） |
| シーリングライト | オーデリック | 17/26（65%） | 16/16（100%） | 60/91（66%） |
| シーリングライト | 大光電機 | 22/26（85%） | 20/20（100%） | 59/81（73%） |
| シーリングライト | ほか18社 | 51/75（68%） | 44/44（100%） | 129/281（46%） |
| 食洗機 | パナソニック | 8/11（73%） | 8/8（100%） | 10/23（43%） |
| 食洗機 | AQUA | 3/3（100%） | 3/3（100%） | 3/7（43%） |
| 洗濯機 | AQUA | 20/31（65%） | 20/20（100%） | 45/107（42%） |
| 洗濯機 | パナソニック | 22/23（96%） | 22/23（96%） | 39/53（74%） |
| 洗濯機 | 東芝 | 20/25（80%） | 20/22（91%） | 37/50（74%） |
| 洗濯機 | シャープ | 16/17（94%） | 16/16（100%） | 38/45（84%） |
| 洗濯機 | ハイアール | 13/14（93%） | 13/13（100%） | 24/35（69%） |
| 洗濯機 | ハイセンス | 7/10（70%） | 7/9（78%） | 17/23（74%） |
| 衣類乾燥除湿機 | シャープ | 10/10（100%） | 10/10（100%） | 12/18（67%） |
| 衣類乾燥除湿機 | コロナ | 4/5（80%） | 4/5（80%） | 6/9（67%） |
| 衣類乾燥除湿機 | パナソニック | 4/5（80%） | 4/4（100%） | 6/9（67%） |
| エコキュート | ダイキン工業 | 75/77（97%） | 75/75（100%） | 166/179（93%） |
| エコキュート | パナソニック | 51/54（94%） | 51/51（100%） | 127/143（89%） |
| エコキュート | 三菱電機 | 41/44（93%） | 41/41（100%） | 74/99（75%） |
| エコキュート | コロナ | 26/28（93%） | 25/25（100%） | 63/76（83%） |
| エコキュート | 日立 | 25/27（93%） | 25/25（100%） | 56/64（88%） |
| エコキュート | 長府製作所 | 12/18（67%） | 12/12（100%） | 32/64（50%） |
| エコキュート | セキスイ | 0/2（0%） | — | 0/12（0%） |
| エコキュート | ハウステック | 0/2（0%） | — | 0/10（0%） |
| エコキュート | ユノカ | — | — | 0/8（0%） |
| エコキュート | Takara standard | — | — | 0/6（0%） |
| エコキュート | ほか1社 | 2/2（100%） | 2/2（100%） | 4/4（100%） |
| LED電球 | OHM | 65/69（94%） | 64/65（98%） | 195/223（87%） |
| LED電球 | アイリスオーヤマ | 55/55（100%） | 55/55（100%） | 125/125（100%） |
| LED電球 | 東芝 | 36/38（95%） | 36/36（100%） | 78/87（90%） |
| LED電球 | NVC | 21/23（91%） | 21/21（100%） | 52/63（83%） |
| LED電球 | パナソニック | 24/24（100%） | 24/24（100%） | 57/57（100%） |
| LED電球 | ニトリ | 8/14（57%） | 8/9（89%） | 12/45（27%） |
| LED電球 | MAXZEN | 0/4（0%） | — | 0/25（0%） |
| LED電球 | LightBank | 0/2（0%） | — | 0/14（0%） |
| LED電球 | STYLED | 5/5（100%） | 5/5（100%） | 10/10（100%） |
| LED電球 | Abitelax / Elabitax | 0/2（0%） | — | 0/9（0%） |
| LED電球 | ほか7社 | 2/3（67%） | 2/2（100%） | 14/24（58%） |
| ガステーブル | リンナイ | 30/35（86%） | 20/20（100%） | 59/102（58%） |
| ガステーブル | パロマ | 11/13（85%） | 7/7（100%） | 13/24（54%） |

## 推移（新しい順、30回分）

| 日付 | 今日取れた | 価格あり | 429 | 所要時間 |
|---|---|---|---|---|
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

<!-- data: [{"date":"2026-12-27","minutes":213,"n429":55,"timeout":false,"rotated":"2026-12-26","thin":3,"genres":{"reizouko":{"checked":367,"found":217,"error":0,"recent":234,"recent_found":217,"total":1387,"fresh":475},"aircon":{"checked":1000,"found":766,"error":0,"recent":775,"recent_found":755,"total":3284,"fresh":1720},"tv":{"checked":371,"found":256,"error":0,"recent":274,"recent_found":253,"total":1260,"fresh":575},"freezer":{"checked":115,"found":91,"error":0,"recent":91,"recent_found":89,"total":318,"fresh":181},"rice":{"checked":153,"found":132,"error":0,"recent":134,"recent_found":129,"total":405,"fresh":278},"microwave":{"checked":118,"found":92,"error":0,"recent":98,"recent_found":92,"total":421,"fresh":235},"toilet":{"checked":82,"found":69,"error":0,"recent":70,"recent_found":69,"total":211,"fresh":147},"light":{"checked":614,"found":476,"error":0,"recent":451,"recent_found":446,"total":2015,"fresh":1137},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":120,"found":98,"error":0,"recent":103,"recent_found":98,"total":313,"fresh":200},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":19,"recent_found":18,"total":36,"fresh":24},"ecocute":{"checked":254,"found":232,"error":0,"recent":231,"recent_found":231,"total":665,"fresh":522},"bulb":{"checked":239,"found":216,"error":0,"recent":217,"recent_found":215,"total":682,"fresh":543},"gasstove":{"checked":48,"found":41,"error":0,"recent":27,"recent_found":27,"total":126,"fresh":72}}},{"date":"2026-12-26","minutes":194,"n429":23,"timeout":false,"rotated":"2026-12-25","thin":3,"genres":{"reizouko":{"checked":348,"found":211,"error":0,"recent":225,"recent_found":210,"total":1387,"fresh":475},"aircon":{"checked":999,"found":749,"error":0,"recent":752,"recent_found":736,"total":3284,"fresh":1711},"tv":{"checked":362,"found":249,"error":0,"recent":261,"recent_found":244,"total":1260,"fresh":574},"freezer":{"checked":107,"found":84,"error":0,"recent":87,"recent_found":84,"total":318,"fresh":179},"rice":{"checked":151,"found":135,"error":0,"recent":135,"recent_found":131,"total":405,"fresh":275},"microwave":{"checked":130,"found":103,"error":0,"recent":105,"recent_found":103,"total":421,"fresh":236},"toilet":{"checked":90,"found":78,"error":0,"recent":77,"recent_found":76,"total":211,"fresh":148},"light":{"checked":639,"found":514,"error":0,"recent":490,"recent_found":485,"total":2015,"fresh":1108},"dishwasher":{"checked":16,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":13},"washer":{"checked":121,"found":102,"error":0,"recent":106,"recent_found":102,"total":313,"fresh":201},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":24},"ecocute":{"checked":233,"found":216,"error":0,"recent":206,"recent_found":205,"total":665,"fresh":521},"bulb":{"checked":277,"found":247,"error":0,"recent":168,"recent_found":167,"total":682,"fresh":542},"gasstove":{"checked":38,"found":34,"error":0,"recent":24,"recent_found":24,"total":126,"fresh":58}}},{"date":"2026-12-25","minutes":194,"n429":25,"timeout":false,"rotated":"2026-12-24","thin":3,"genres":{"reizouko":{"checked":379,"found":232,"error":0,"recent":240,"recent_found":227,"total":1387,"fresh":474},"aircon":{"checked":1035,"found":799,"error":0,"recent":762,"recent_found":749,"total":3284,"fresh":1702},"tv":{"checked":405,"found":285,"error":0,"recent":288,"recent_found":269,"total":1260,"fresh":571},"freezer":{"checked":118,"found":98,"error":0,"recent":96,"recent_found":91,"total":318,"fresh":179},"rice":{"checked":157,"found":133,"error":0,"recent":137,"recent_found":133,"total":405,"fresh":272},"microwave":{"checked":156,"found":126,"error":0,"recent":129,"recent_found":124,"total":421,"fresh":236},"toilet":{"checked":77,"found":72,"error":0,"recent":70,"recent_found":70,"total":211,"fresh":146},"light":{"checked":655,"found":529,"error":0,"recent":501,"recent_found":494,"total":2015,"fresh":1079},"dishwasher":{"checked":14,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":137,"found":114,"error":0,"recent":118,"recent_found":113,"total":313,"fresh":202},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":270,"found":251,"error":0,"recent":181,"recent_found":181,"total":665,"fresh":510},"bulb":{"checked":239,"found":222,"error":0,"recent":157,"recent_found":157,"total":682,"fresh":462},"gasstove":{"checked":40,"found":34,"error":0,"recent":26,"recent_found":26,"total":126,"fresh":48}}},{"date":"2026-12-24","minutes":197,"n429":44,"timeout":false,"rotated":"2026-12-23","thin":3,"genres":{"reizouko":{"checked":343,"found":207,"error":0,"recent":214,"recent_found":201,"total":1408,"fresh":486},"aircon":{"checked":984,"found":744,"error":0,"recent":705,"recent_found":694,"total":3284,"fresh":1654},"tv":{"checked":350,"found":241,"error":0,"recent":242,"recent_found":226,"total":1260,"fresh":559},"freezer":{"checked":95,"found":74,"error":0,"recent":74,"recent_found":70,"total":328,"fresh":174},"rice":{"checked":161,"found":135,"error":0,"recent":134,"recent_found":130,"total":433,"fresh":290},"microwave":{"checked":130,"found":99,"error":0,"recent":95,"recent_found":91,"total":423,"fresh":235},"toilet":{"checked":75,"found":66,"error":0,"recent":64,"recent_found":64,"total":211,"fresh":144},"light":{"checked":578,"found":449,"error":0,"recent":418,"recent_found":411,"total":2015,"fresh":1049},"dishwasher":{"checked":13,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":107,"found":88,"error":0,"recent":86,"recent_found":84,"total":313,"fresh":202},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":20,"recent_found":19,"total":36,"fresh":25},"ecocute":{"checked":227,"found":210,"error":0,"recent":137,"recent_found":137,"total":665,"fresh":440},"bulb":{"checked":196,"found":180,"error":0,"recent":105,"recent_found":104,"total":682,"fresh":397},"gasstove":{"checked":36,"found":31,"error":0,"recent":16,"recent_found":16,"total":126,"fresh":40}}},{"date":"2026-12-22","minutes":185,"n429":35,"timeout":false,"rotated":"2026-12-22","thin":3,"genres":{"reizouko":{"checked":344,"found":205,"error":0,"recent":206,"recent_found":200,"total":1402,"fresh":481},"aircon":{"checked":923,"found":695,"error":0,"recent":635,"recent_found":628,"total":3284,"fresh":1606},"tv":{"checked":361,"found":264,"error":0,"recent":261,"recent_found":251,"total":1240,"fresh":545},"freezer":{"checked":127,"found":98,"error":0,"recent":95,"recent_found":92,"total":328,"fresh":173},"rice":{"checked":148,"found":120,"error":0,"recent":112,"recent_found":109,"total":430,"fresh":287},"microwave":{"checked":144,"found":117,"error":0,"recent":112,"recent_found":111,"total":417,"fresh":227},"toilet":{"checked":70,"found":60,"error":0,"recent":57,"recent_found":56,"total":211,"fresh":143},"light":{"checked":574,"found":448,"error":0,"recent":412,"recent_found":406,"total":2012,"fresh":1027},"dishwasher":{"checked":17,"found":12,"error":0,"recent":12,"recent_found":12,"total":30,"fresh":13},"washer":{"checked":116,"found":97,"error":0,"recent":95,"recent_found":93,"total":313,"fresh":198},"dehumidifier":{"checked":22,"found":19,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":25},"ecocute":{"checked":190,"found":172,"error":0,"recent":110,"recent_found":110,"total":664,"fresh":368},"bulb":{"checked":184,"found":164,"error":0,"recent":77,"recent_found":77,"total":681,"fresh":321},"gasstove":{"checked":28,"found":25,"error":0,"recent":0,"recent_found":0,"total":126,"fresh":25}}},{"date":"2026-12-21","minutes":191,"n429":46,"timeout":false,"rotated":"2026-12-21","thin":3,"genres":{"reizouko":{"checked":353,"found":219,"error":0,"recent":211,"recent_found":207,"total":1402,"fresh":477},"aircon":{"checked":925,"found":706,"error":0,"recent":640,"recent_found":636,"total":3277,"fresh":1539},"tv":{"checked":332,"found":233,"error":0,"recent":218,"recent_found":211,"total":1240,"fresh":532},"freezer":{"checked":102,"found":78,"error":0,"recent":75,"recent_found":74,"total":328,"fresh":168},"rice":{"checked":144,"found":125,"error":0,"recent":94,"recent_found":92,"total":421,"fresh":276},"microwave":{"checked":132,"found":102,"error":0,"recent":67,"recent_found":67,"total":417,"fresh":222},"toilet":{"checked":76,"found":68,"error":0,"recent":46,"recent_found":46,"total":211,"fresh":141},"light":{"checked":570,"found":452,"error":0,"recent":279,"recent_found":275,"total":2002,"fresh":985},"dishwasher":{"checked":12,"found":10,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":106,"found":90,"error":0,"recent":70,"recent_found":69,"total":313,"fresh":195},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":17,"recent_found":17,"total":36,"fresh":23},"ecocute":{"checked":211,"found":182,"error":0,"recent":89,"recent_found":89,"total":659,"fresh":306},"bulb":{"checked":139,"found":127,"error":0,"recent":61,"recent_found":61,"total":681,"fresh":234}}},{"date":"2026-12-20","minutes":274,"n429":111,"timeout":false,"rotated":"2026-12-20","thin":true,"genres":{"reizouko":{"checked":413,"found":279,"error":0,"recent":260,"recent_found":255,"total":1402,"fresh":465},"aircon":{"checked":1069,"found":847,"error":0,"recent":612,"recent_found":607,"total":3277,"fresh":1469},"tv":{"checked":426,"found":314,"error":0,"recent":242,"recent_found":234,"total":1240,"fresh":510},"freezer":{"checked":128,"found":108,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":164},"rice":{"checked":175,"found":155,"error":0,"recent":118,"recent_found":116,"total":421,"fresh":243},"microwave":{"checked":145,"found":115,"error":0,"recent":90,"recent_found":88,"total":417,"fresh":187},"toilet":{"checked":77,"found":70,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":119},"light":{"checked":592,"found":472,"error":0,"recent":329,"recent_found":325,"total":1882,"fresh":808},"dishwasher":{"checked":14,"found":11,"error":0,"recent":10,"recent_found":10,"total":30,"fresh":13},"washer":{"checked":122,"found":111,"error":0,"recent":89,"recent_found":88,"total":313,"fresh":174},"dehumidifier":{"checked":20,"found":18,"error":0,"recent":18,"recent_found":17,"total":36,"fresh":22},"ecocute":{"checked":170,"found":149,"error":0,"recent":76,"recent_found":76,"total":659,"fresh":213},"bulb":{"checked":154,"found":129,"error":0,"recent":35,"recent_found":35,"total":681,"fresh":168}}},{"date":"2026-12-19","minutes":221,"n429":69,"timeout":false,"rotated":"2026-12-19","thin":true,"genres":{"reizouko":{"checked":412,"found":271,"error":0,"recent":251,"recent_found":245,"total":1402,"fresh":441},"aircon":{"checked":984,"found":766,"error":0,"recent":537,"recent_found":533,"total":3216,"fresh":1230},"tv":{"checked":361,"found":258,"error":0,"recent":192,"recent_found":186,"total":1229,"fresh":430},"freezer":{"checked":117,"found":93,"error":0,"recent":65,"recent_found":64,"total":328,"fresh":150},"rice":{"checked":139,"found":119,"error":0,"recent":92,"recent_found":90,"total":420,"fresh":204},"microwave":{"checked":117,"found":97,"error":0,"recent":76,"recent_found":76,"total":417,"fresh":160},"toilet":{"checked":83,"found":72,"error":0,"recent":50,"recent_found":50,"total":211,"fresh":99},"light":{"checked":552,"found":418,"error":0,"recent":299,"recent_found":297,"total":1841,"fresh":662},"dishwasher":{"checked":14,"found":11,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":118,"found":100,"error":0,"recent":64,"recent_found":63,"total":313,"fresh":151},"dehumidifier":{"checked":19,"found":17,"error":0,"recent":16,"recent_found":15,"total":36,"fresh":21},"ecocute":{"checked":134,"found":112,"error":0,"recent":44,"recent_found":44,"total":659,"fresh":140},"bulb":{"checked":96,"found":75,"error":0,"recent":0,"recent_found":0,"total":681,"fresh":75}}},{"date":"2026-12-18","minutes":223,"n429":43,"timeout":false,"rotated":"2026-12-18","genres":{"reizouko":{"checked":539,"found":409,"error":0,"recent":398,"recent_found":392,"total":1402,"fresh":415},"aircon":{"checked":1233,"found":994,"error":0,"recent":782,"recent_found":778,"total":3216,"fresh":998},"tv":{"checked":457,"found":353,"error":0,"recent":281,"recent_found":275,"total":1217,"fresh":359},"freezer":{"checked":144,"found":119,"error":0,"recent":96,"recent_found":94,"total":328,"fresh":121},"rice":{"checked":191,"found":172,"error":0,"recent":132,"recent_found":129,"total":415,"fresh":175},"microwave":{"checked":164,"found":138,"error":0,"recent":116,"recent_found":115,"total":417,"fresh":139},"toilet":{"checked":90,"found":78,"error":0,"recent":55,"recent_found":55,"total":211,"fresh":78},"light":{"checked":663,"found":537,"error":0,"recent":403,"recent_found":398,"total":1839,"fresh":542},"dishwasher":{"checked":17,"found":12,"error":0,"recent":11,"recent_found":11,"total":30,"fresh":12},"washer":{"checked":129,"found":115,"error":0,"recent":90,"recent_found":89,"total":313,"fresh":116},"dehumidifier":{"checked":21,"found":19,"error":0,"recent":18,"recent_found":18,"total":36,"fresh":19},"ecocute":{"checked":90,"found":74,"error":0,"recent":0,"recent_found":0,"total":592,"fresh":74}}},{"date":"2026-12-17","minutes":253,"n429":54,"timeout":false,"rotated":"2026-12-17","genres":{"reizouko":{"checked":545,"found":408,"error":0,"recent":395,"recent_found":394,"total":1375,"fresh":409},"aircon":{"checked":1007,"found":782,"error":0,"recent":586,"recent_found":584,"total":2930,"fresh":784},"tv":{"checked":384,"found":280,"error":0,"recent":211,"recent_found":209,"total":1170,"fresh":282},"freezer":{"checked":112,"found":94,"error":0,"recent":73,"recent_found":71,"total":296,"fresh":96},"rice":{"checked":152,"found":131,"error":0,"recent":81,"recent_found":80,"total":404,"fresh":132},"microwave":{"checked":138,"found":116,"error":0,"recent":74,"recent_found":74,"total":384,"fresh":116},"toilet":{"checked":62,"found":57,"error":0,"recent":38,"recent_found":38,"total":200,"fresh":57},"light":{"checked":522,"found":404,"error":0,"recent":256,"recent_found":256,"total":1777,"fresh":404},"dishwasher":{"checked":13,"found":11,"error":0,"recent":9,"recent_found":9,"total":30,"fresh":11},"washer":{"checked":109,"found":90,"error":0,"recent":55,"recent_found":55,"total":313,"fresh":90},"dehumidifier":{"checked":21,"found":18,"error":0,"recent":10,"recent_found":10,"total":36,"fresh":18}}},{"date":"2026-12-16","minutes":138,"n429":22,"timeout":false,"genres":{"reizouko":{"checked":517,"found":393,"error":0,"recent":380,"recent_found":378,"total":1369,"fresh":395},"aircon":{"checked":825,"found":599,"error":0,"recent":368,"recent_found":368,"total":2923,"fresh":599},"tv":{"checked":301,"found":209,"error":0,"recent":125,"recent_found":123,"total":1159,"fresh":211},"freezer":{"checked":91,"found":72,"error":0,"recent":47,"recent_found":45,"total":286,"fresh":74},"rice":{"checked":104,"found":81,"error":0,"recent":30,"recent_found":29,"total":388,"fresh":82},"microwave":{"checked":101,"found":74,"error":0,"recent":34,"recent_found":34,"total":378,"fresh":74},"toilet":{"checked":47,"found":39,"error":0,"recent":15,"recent_found":15,"total":191,"fresh":39},"light":{"checked":381,"found":258,"error":0,"recent":112,"recent_found":112,"total":1756,"fresh":258},"dishwasher":{"checked":12,"found":9,"error":0,"recent":1,"recent_found":1,"total":30,"fresh":9},"washer":{"checked":59,"found":55,"error":0,"recent":15,"recent_found":15,"total":209,"fresh":55},"dehumidifier":{"checked":11,"found":10,"error":0,"recent":0,"recent_found":0,"total":29,"fresh":10}}}] -->
