# 楽天API追加の設計メモ（案）

2026-12-14 auto 作成。実装は「3か月目〜」の予定。**API の仕様（URL・認証・項目名）は実装前に公式ドキュメントで必ず確認する**（作成時、公式ドキュメント https://webservice.rakuten.co.jp/documentation/ichiba-item-search は 503 で読めなかった）。

## 規約の確認（2026-12-22）

- 楽天アフィリエイトは楽天IDとサイト情報の登録で使える（参加の審査の記載なし）。料率は楽天市場で2〜4%（1商品1,000円・1人月3,000円の上限あり）。報酬は楽天キャッシュなど（https://affiliate.rakuten.co.jp/guides/begin/ 、/guideline/rule/）
- パートナー規約 第5条3項：楽天が作ったリンク作成用コンテンツを使う。API もその1つ（第2条(9)）。ガイドラインはリンク先URLの変更を禁止。**hb.afl の形を自前で組み立てない**。商品検索APIの報酬付きURLを使う

## 目的

- Yahoo!ショッピングだけだと価格が取れない機種・相場より高い機種がある。楽天市場の最安も取り、**2つのうち安いほう**を本体価格にしてランキングする
- ランキングは今と同じく総額の計算式だけで決める（どちらのアフィリエイトかで順位を変えない）

## API（要確認の点を含む）

- 楽天ウェブサービスの「楽天市場商品検索API」（IchibaItem/Search、バージョン 20220601）
- 2026年に接続先ドメインと認証方式が変わったとの開発者の記事あり（app.rakuten.co.jp → openapi.rakuten.co.jp、applicationId に加えて accessKey が必要。旧URLの記事のコードはそのまま動かない）。**公式で未確認**
- 必要な登録（ユーザー作業）：楽天ウェブサービスのアプリID発行、楽天アフィリエイトのID。いずれもアカウント登録なので自動開発では行わない
- 利用制限：公式では「短時間に同じリクエストを多数送ると応答しなくなることがある」程度の記載とのこと。Yahoo!と同じく **1.2秒間隔**で送る
- 使う予定のパラメータ（名前は要確認）：keyword（型番）、minPrice（genre.json の price_from）、sort（+itemPrice）、availability（在庫あり）、hits（最大30件）、affiliateId
- 使う予定の応答項目（名前は要確認）：itemName、itemPrice、itemUrl／affiliateUrl、shopName、mediumImageUrls、reviewAverage、reviewCount、postageFlag（送料込みかどうか）、availability

## 実装方針

1. **環境変数**：`RAKUTEN_APP_ID`（必須。未設定なら楽天は飛ばして Yahoo! だけ動く）、`RAKUTEN_ACCESS_KEY`、`RAKUTEN_AFFILIATE_ID`（任意）。`.env.example` と Actions の Secrets に追加
2. **取得**：`scripts/fetch_prices.py` に `--source yahoo rakuten`（省略で両方）を追加。検索関数を `search_yahoo()`／`search_rakuten()` に分け、楽天の応答を Yahoo! と同じ形の dict（name, price, inStock, seller.name, url, image, review）に変換してから、今の `pick_for_genre()` をそのまま使う。照合ルール（型番・除外語・付属品・相場外れ）は共通
   - 楽天には新品／中古の区分の項目がない（要確認）ので、中古は exclude_words と exclude_shops に頼る
3. **価格履歴の形**：今の1日1件の形を保ち、ビルド側の変更を最小にする
   ```json
   {"date": "2026-12-14", "price": 34979, "source": "yahoo", "url": "...", "shop": "...", "name": "...",
    "offers": {"yahoo": {"price": 34979, "url": "...", "shop": "..."},
               "rakuten": {"price": 35800, "url": "...", "shop": "..."}}}
   ```
   - 上の階層の price/url/shop は安いほう（同額なら Yahoo!）。`source` がない古い記録は Yahoo! とみなす
   - 1日に Yahoo! と楽天を別々に走らせても上書きしないよう、保存時は同じ日の `offers` に足してから最安を選び直す
4. **表示**：機種ページの購入ボタンを、取れた販売先ごとに並べる（安い順、価格つき）。ランキング表の価格は最安とし、販売先名を小さく出す
5. **表記**：全ページのフッターに楽天ウェブサービスのクレジット表示を追加（文言・リンク先は楽天の規定を確認して入れる）。about.html の「本体最安値」の説明を「Yahoo!ショッピングと楽天市場のうち安いほう」に変更。広告・PR 表記と Yahoo! のクレジットは残す
6. **比較の公平さ**：両者とも送料・ポイント還元は含めない（今と同じ）。楽天は「送料別」の店が多い可能性があるので、postageFlag を履歴に残し、送料込みの最安と差が大きいか初期データで確認する。ポイント還元は計算に入れない
7. **スケジュール**：Actions は Yahoo!→楽天の順に続けて実行（Client ID が別なので並行も可能だが、まずは直列で単純に）。全機種1051件×1.2秒≒21分×2。別サイトの定期実行と時間を重ねない点は Yahoo! 側だけ気にすればよい
8. **テスト**：`tests/test_match.py` に楽天の応答例を変換してから照合するケースを追加。`tests/make_sample.py` の架空データに楽天の offers を混ぜて、ボタンの並びと最安の選び方を確認

## ユーザーに決めてほしいこと

- 楽天ウェブサービスのアプリIDと楽天アフィリエイトの登録（いつ行うか）
- 表示する価格は「2つのうち安いほう」でよいか（案）。送料別の店の扱い（案：今と同じく送料を含めず、注意書きで明記）
