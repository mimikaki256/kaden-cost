# 家電トータルコスト比較

本体の最安値（Yahoo!ショッピング、毎日自動更新）と、電気代（省エネ型製品情報サイトの消費電力量から計算）を合算して、家電をジャンル別にランキングする静的サイトです。1つのドメイン（https://kadencost.com/）の中に、ジャンルごとのコーナー（`/reizouko/`、`/aircon/`、`/tv/`、`/ecocute/`、`/bulb/`、`/gasstove/` など14ジャンル）を持ちます。

## 仕組み

```
genres/<ジャンル>/genre.json  … 容量帯・除外語・表示文言（ジャンルごとの設定）
genres/<ジャンル>/models.csv  … 機種リスト
        │
scripts/fetch_prices.py ── Yahoo!ショッピングAPI ──▶ genres/<ジャンル>/prices/*.json（価格履歴）
        │
scripts/build_site.py ──▶ public/
        │                    ├ index.html            … サイトのトップ（ジャンル一覧）
        │                    ├ about.html            … 計算方法・出典
        │                    └ <ジャンル>/            … ジャンルのトップ・容量帯別・機種ページ
        │                        ├ more.html          … 11位以下のうち、単価・年数などを変えると上位10に入りうる機種（値を変えたときに読み込む）
        │                        └ class/<区分>.json   … 区分の機種一覧（機種ページの「比べる」欄が読み込む）
        │
GitHub Actions が毎日 4:17 に上の2つを実行して、GitHub Pages に公開
```

- `site.json` … サイト名・キャッチコピー・公開URL（`base_url`）
- `templates/`・`static/` … 全ジャンル共通の見た目。ジャンルごとの違いは genre.json の文言で出し分ける
- `static/recalc.js` … 単価・年数を変えたときの再計算と、メーカー・価格の絞り込み、区分ページの並び替え。入力値はブラウザに保存（`localStorage` の `kc:` で始まるキー）
- 機種ページの価格推移のグラフは build_site.py の `price_chart_svg` が SVG で書く。構造化データは BreadcrumbList・ItemList・Product
- Yahoo!のリンクは `VC_AFFILIATE_ID` があれば報酬付き。設定前に取れた普通のリンクは、Actions のビルドで build_site.py の `yahoo_url` が包む

## 初期設定（1回だけ）

1. **Yahoo!デベロッパーネットワーク**の Client ID を用意（別サイトと共用中）
2. **バリューコマース**でYahoo!ショッピングのアフィリエイトに提携し、アフィリエイトIDを確認（公開前にこのサイトをサイト登録する）
3. このフォルダをGitHubの新しいリポジトリにpush（無料プランで Pages を使うにはリポジトリを公開にする。キーは Secrets に入れるので漏れない）
4. リポジトリの Settings → Secrets and variables → Actions に登録
   - `YAHOO_APPID` … Client ID
   - `VC_AFFILIATE_ID` … バリューコマースのアフィリエイトID
5. Settings → Pages → Source を「GitHub Actions」に変更
6. `site.json` の `base_url` を公開URLにする（今は独自ドメインの `https://kadencost.com`）
7. Actions タブ → daily-update → 「Run workflow」で初回実行

## ローカルで試す

```powershell
pip install requests jinja2
python tests/test_match.py                 # 型番照合のテスト
python tests/make_sample.py                # 架空データ（冷蔵庫＋架空エアコン）でプレビュー → tests/out/
python scripts/fetch_prices.py --model NR-B16C3 --dry-run   # 数機種だけ取得して応答を見る（保存しない）
python scripts/fetch_prices.py             # 本番の価格取得（全ジャンル）
python scripts/build_site.py               # 本番ビルド → public/
python scripts/check_site.py --genre bulb  # 生成した public/ の点検（リンク切れ・canonical・見出しなど。全ページは約15分）
python scripts/check_prices.py             # 照合ルールを変えたあと、保存済みの価格を調べ直す（--fix で消す。APIは使わない）
```

キーは `.env.example` を `.env` にコピーして書きます（`.env` は git に入りません）。手元で価格を保存するときは `VC_AFFILIATE_ID` を空にします。
プレビューは `python -m http.server 8781 --directory public` を実行して http://localhost:8781/ を開きます（ファイルを直接開くと、階層の深いページでCSSが読み込まれないことがあります）。

## ジャンルを追加する

1. `genres/<英字のフォルダ名>/` を作る（フォルダ名がURLになる。例：`aircon`）
2. `genre.json` を作る。`genres/reizouko/genre.json` をコピーして、次の項目を書き換える
   - `name`・`title`・`tagline`・`lead`・`kwh_label`（例：エアコンは「期間消費電力量」）・`energy_source`（出典がメーカー公式なら `source_is_maker: true` も書く。フッターと計算方法ページの出典表記が変わる）
   - `default_years`（使用年数の初期値。根拠の数字を公式の資料で確かめてから書く）と `years_basis`・`years_short`・`years_source`（その根拠。`years_short` はランキングの計算式の下に出す1文、`years_source` は計算方法ページの詳しい説明。内閣府「消費動向調査」の平均使用年数、なければメーカーの補修用性能部品の保有期間）
   - `class_field`（ランキングを分ける列。例：エアコンなら `tatami`）・`class_name`・`class_unit`・`class_column_label`・`classes`（別の列の条件も付けるときは、区分に `"where": {"field": 列名, "min": …, "max": …}` か `"value": 値` を書く。例：照明の小型機を明るさで、エコキュートを寒冷地用かどうかで分ける）
   - `specs`（機種ページに出すスペックの列。`type` が `int`／`float` の列は数値として読む）
   - `search`（検索の下限価格・除外語・付属品とみなす語）
   - `related`（関係の深いジャンルの id。ジャンルのトップの下部にリンクが出る。相手のジャンルにも書く）
   - `popular_category`（「人気の機種」の表に使う Yahoo!ショッピングのカテゴリID。書かなければ表は出ない。`python scripts/fetch_popular.py --genre <フォルダ名> --dry-run` で、本体が並ぶカテゴリか確かめる）
   - 仕様で絞り込めるようにするなら `filters`、一部だけ使った場合の電気代（エアコンの冷房だけなど）を機種ページに1行出すなら `extra_costs`（`key`＝年間の電力量の列、`label`、`note`）。`catalog_csv` の `fill_fields` は、`add_new_only` のジャンルで、今ある全機種の仕様の列を一括CSVから埋める（冷蔵庫の自動製氷など）
   - 使うたびに電気（と水）を使う家電（食洗機・洗濯機など）は `usage` を書く：`kwh_field`（1回あたりの電力量 kWh/回 の列）、`water_field`（1回あたりの水量 L/回 の列。水を使わないなら省く）、`dry_field`（洗濯から乾燥までの電力量 kWh/回 の列。任意。機種ページに乾燥まで使った場合の電気代を1行出す）、`uses_label`・`default_uses`（年間の使用回数の初期値）・`uses_source`（その根拠）、`default_water_yen_per_m3`・`water_source`（水道料金単価の初期値と根拠）。年間消費電力量は「1回の電力量×回数」で計算するので `annual_kwh` 列は要らない。回数と水道単価はランキングのページで利用者が変えられ、根拠は計算方法ページに出る。`tests/make_sample.py` の架空の食洗機が例
3. `models.csv` を作る。
   - **省エネ型製品情報サイトにあるジャンル**：`genre.json` に `catalog_csv`（ダウンロード画面の製品番号 `number`、`listed_since`、使う列 `fields`）を書いて `python scripts/import_csv.py --genre <フォルダ名> --download`。`genres/tv/genre.json` が例。`listed_since` より古くても今も売れている機種は `older_models` に書く（`python scripts/popular_missing.py --genre <フォルダ名> --write` が人気順から探して足す）
   - それ以外：手で作る。必須の列は `maker`、`model`、`annual_kwh`（`usage` のジャンルは `kwh_field` の列）、`class_field` に書いた列。ほかに `specs` の列、`checked_on`（出典）、`variants`（色違いの型番）。ドアの開きが違う型番など、基本型番の検索では出てこない型番を variants に書くジャンルは、genre.json の `search` に `"query_variants": true` を書くと1つずつ検索する（リクエスト数は増える）
4. `python scripts/fetch_prices.py --genre <フォルダ名> --limit 5 --dry-run` で検索結果を確認し、`search` の設定を調整
5. `templates/_icons.html` にジャンルのアイコン（24×24の線画、キーはフォルダ名）を1つ足す（ないと稲妻の印になる）
6. 電気代ランキングは `scripts/make_cost_ranking.py` の `CATEGORIES`、買い替えのページは `scripts/make_kaikae.py` の `OLD`（比べる古い掲載年）に足して実行し直す（`data/*.json` をコミット）
7. `python scripts/build_site.py` のあと `python scripts/check_site.py --genre <フォルダ名>` で点検
8. 価格は毎日の取得で入る（価格が取れていない機種は7日に1回だけ調べるので、全機種が一巡するのに1週間かかる）

## 冷蔵庫の収録データ

`genres/reizouko/models.csv` には、資源エネルギー庁「省エネ性能カタログ 2025年版」（2025年10月下旬までの登録製品）の電気冷蔵庫（間冷式の全容量帯と501L以上）を元にしています（収録数は 2026-12-18 時点で1,402機種。今の数はサイトに表示）。

- 書き起こした元データは `genres/reizouko/catalog/*.txt`。`python scripts/import_catalog.py genres/reizouko/catalog/*.txt --checked "省エネ性能カタログ2025年版"` で models.csv を作り直せます（冷蔵庫専用）
- 色違い（基本型番と性能が同じもの）は1機種にまとめ、`variants` 列に色コード付きの型番を残しています
- 同じ型番で値が食い違った IRSN-23A-S は除外しています
- 省エネ型製品情報サイトの一括CSV（2023年以降の掲載）から、未収録の機種（直冷式を含む）を `python scripts/import_csv.py --genre reizouko` で末尾に足しています（今ある行は書き換えません）。import_catalog.py で作り直したら続けて実行してください
- 表の書き起こしはAIによる自動抽出ですが、書き起こした全機種の容量・年間消費電力量を、省エネ型製品情報サイトの登録データ（一括CSV）と `python scripts/verify_catalog.py` で照合し、一致を確認済みです（2026-12-16）。データを足したら実行し直してください
- 2025年11月以降に出た新機種（例：東芝 GR-Y33SC など）は入っていません
- カタログには販売終了の機種も多く、新品の出品がない機種は自動でランキングから外れます

### 機種の追加

`genres/reizouko/models.csv` に1行1機種で追加します。

| 列 | 内容 | 例 |
|---|---|---|
| maker | メーカー名 | （メーカー名） |
| model | 型番（色コードは除く） | （型番） |
| capacity_l | 定格内容積(L) | 401 |
| annual_kwh | 年間消費電力量(kWh/年) | 250 |
| stars | 多段階評価点（任意） | 4.2 |
| doors | ドア数（任意） | 5 |
| checked_on | 省エネデータの出典・確認日 | 2026-12-13 |
| variants | 色違いの型番（任意、空白区切り） | |

数値は [省エネ型製品情報サイト](https://seihinjyoho.go.jp/) の検索結果、または「電子版 省エネ性能カタログ」から転記します。カタログのPDFをClaudeに渡せば、このCSV形式に整形できます。

## ページ構成

- サイトのトップ：ジャンルごとに、各容量帯の1位と、最近値下がりした機種
- ジャンルのトップ（`<ジャンル>/index.html`）：容量帯ごとに人気の機種と上位10機種、値下がり（同じ出品の価格だけで比べる）、関連ジャンルへのリンク。電気料金単価・使用年数を変えるとその場で再計算・絞り込み
- 容量帯ページ（`<ジャンル>/class/*.html`）：その容量帯で価格が取れた全機種のランキング
- 機種ページ（`<ジャンル>/models/*.html`）：最安値・価格推移のグラフ・トータルコスト・同じ区分のほかの機種との比較
- 計算方法・出典ページ、解説ページ（電気代ランキング・逆転・買い替え・暖房の燃料代）

## 公開前に確認すること

- [ ] Yahoo!のAPI利用約款とクレジット表示ルール（https://developer.yahoo.co.jp/attribution/）。フッターに表示を入れていますが、最新の指定に合わせてください
- [x] `VC_AFFILIATE_ID` を入れたときに、APIが返す商品URLがアフィリエイトリンクになっているか（2026-12-14 確認。バリューコマースの管理画面でのクリック計測は未確認）
- [ ] 省エネ型製品情報サイトの利用規約（政府標準利用規約に準拠と案内されています）と出典表記

## 型番照合のルール

商品名の中で型番が一致するものだけを採用します（区切りの「-」や空白の有無、全角/半角の違いは無視）。設定はジャンルごとに `genre.json` の `search` に書きます。

- `SMP-F41C` で `SMP-F41C-W`（色コード付き）は**採用**
- `SMP-F41CX`（別型番）は**除外**
- 検索は `price_from`（冷蔵庫は15,000円）以上の商品に絞る。安い順だと部品が上位50件を埋めて本体が圏外になるため
- 小型機の本体が `price_from` より安いジャンルでは、`small` に `field`（大きさの列）・`max`（この値以下を小型機とみなす）・`search`（小型機だけ差し替える設定）を書く。例：冷蔵庫100L以下は8,000円、照明の年間50kWh以下は1,000円から検索
- 商品名に `require_words`（「冷蔵」など）かメーカー名のどちらかがない商品は除外（短い型番が無関係の商品に一致するため）
- 「中古」「アウトレット」「年製」「併売」など `exclude_words` を含む商品は除外
- 「棚」「ケース」など `accessory_words` を含み `accessory_price_max`（15,000円）未満の商品は付属品として除外。`min_price`（5,000円）未満も除外
  （本体の商品名にも「ガラス棚」「家電リサイクル対応」などが入るため、言葉だけで除外しない）
- 7日以上価格が取れていない機種はランキングに出さず、機種ページは noindex（検索エンジンに載せない）・サイトマップからも除外

## 次の拡張候補

- 楽天APIを追加して、2モールの最安値を比較
- 型番照合で迷った商品だけを、Claude APIで判定する仕組み
