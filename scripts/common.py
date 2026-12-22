"""共通処理：サイト設定・ジャンル設定・機種リスト・価格履歴の読み書き

フォルダ構成:
  site.json                    … サイト全体の設定（サイト名・公開URL）
  genres/<ジャンル>/genre.json  … ジャンルの設定（容量帯・除外語・表示文言など）
  genres/<ジャンル>/models.csv  … 機種リスト
  genres/<ジャンル>/prices/     … 価格履歴（機種ごとのJSON。GitHub Actionsが毎日追記）
"""
import urllib.parse
import csv
import json
import os
import re
import unicodedata
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENRES = ROOT / "genres"


def load_dotenv(path: Path | None = None):
    """ローカル実行用：.env（KEY=値 の行）を環境変数に読み込む。既に設定済みの値は上書きしない。
    GitHub Actions では .env は無く、Secrets から環境変数が渡される"""
    path = path or ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def load_site():
    return json.loads((ROOT / "site.json").read_text(encoding="utf-8"))


class Genre:
    """1ジャンル分の設定とデータの場所"""

    def __init__(self, path: Path):
        self.dir = Path(path)
        self.cfg = json.loads((self.dir / "genre.json").read_text(encoding="utf-8"))
        self.id = self.dir.name
        self.models_csv = self.dir / "models.csv"
        self.prices_dir = self.dir / "prices"
        self.popular_json = self.dir / "popular.json"

    def __getitem__(self, key):
        return self.cfg[key]

    def get(self, key, default=None):
        return self.cfg.get(key, default)


def energy_of(genre):
    """費用の計算に使うエネルギーの種類（電気／ガス）の表示文言と単価の初期値。
    genre.json に energy（unit・price_label・price_unit・default_price）があればガスなど、なければ電気。
    models.csv の annual_kwh 列には、その単位の年間の量（ガスなら m³）を入れる"""
    e = genre.get("energy")
    if not e:
        return {"gas": False, "cost": "電気代", "unit": "kWh", "price_label": "電気料金単価", "price_unit": "円/kWh",
                "price": genre["default_unit_price_yen_per_kwh"], "key": "kc:rate", "rmax": 100,
                "price_source": "家電公取協の目安単価"}
    return {"gas": True, "cost": "ガス代", "unit": e["unit"], "price_label": e["price_label"],
            "price_unit": e["price_unit"], "price": e["default_price"], "key": "kc:gas", "rmax": 2000,
            "price_source": e["price_source"]}


def list_genres(genres_dir: Path | None = None, only=None):
    """genres/ 以下の genre.json があるフォルダを、genre.json の order 順に返す"""
    base = Path(genres_dir or GENRES)
    gs = [Genre(p) for p in sorted(base.iterdir()) if (p / "genre.json").exists()]
    if only:
        gs = [g for g in gs if g.id in set(only)]
    return sorted(gs, key=lambda g: (g.get("order", 99), g.id))


def normalize(text: str) -> str:
    """全角→半角・大文字化・記号除去（型番の照合用）"""
    t = unicodedata.normalize("NFKC", text or "").upper()
    return re.sub(r"[\s\-‐－_/・()（）]", "", t)


def slugify(model: str) -> str:
    t = unicodedata.normalize("NFKC", model).lower()
    s = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    if re.search(r"[ぁ-んァ-ヶ一-龠]", t):  # 日本語を落とすと「センサ-60D」と「60D」が同じ名前になるため区別を付ける
        s = f"{s}-{zlib.crc32(t.encode()) % 65536:04x}".strip("-")
    return s or "model"


def _num(v, typ):
    return int(float(v)) if typ == "int" else float(v)


def load_models(genre: Genre, path: Path | None = None):
    """機種リストを読む。数値の列は genre.json の specs の type で変換する。
    必須: maker, model, annual_kwh, および class_field（容量帯を決める列）"""
    path = path or genre.models_csv
    specs = {s["key"]: s for s in genre["specs"]}
    usage = genre.get("usage")
    required = {genre["class_field"]} | ({usage["kwh_field"]} if usage else set())
    models = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if not row.get("model"):
                continue
            try:
                if not usage:
                    row["annual_kwh"] = float(row["annual_kwh"])
                for key, s in specs.items():
                    if s.get("type") in ("int", "float") and (usage or key != "annual_kwh"):
                        if row.get(key):
                            row[key] = _num(row[key], s["type"])
                        elif key in required:
                            raise ValueError(key)
                        else:
                            row[key] = None
                if usage:
                    apply_usage(row, usage, usage["default_uses"])
            except (ValueError, KeyError, TypeError):
                print(f"[skip] 数値が読めない行: {row}")
                continue
            row["slug"] = slugify(row["model"])
            models.append(row)
    return models


def apply_usage(row, usage, uses):
    """使用回数で電気代が決まるジャンル（genre.json の usage）：
    年間消費電力量 ＝ 1回あたりの電力量（kWh/回）× 年間の使用回数、
    年間の水量 ＝ 1回あたりの水量（L/回）× 年間の使用回数（水を使わないジャンルは water_field なし）"""
    row["kwh_per_use"] = float(row[usage["kwh_field"]])
    row["annual_kwh"] = row["kwh_per_use"] * uses
    wf = usage.get("water_field")
    w = row.get(wf) if wf else None
    row["water_per_use"] = float(w) if w not in (None, "") else None
    row["annual_water_l"] = row["water_per_use"] * uses if row["water_per_use"] is not None else None


def class_bounds(c, get=None):
    """数値の区分の範囲（min, max）。alt（別の列の値で範囲を変える。LED電球のボール電球形は日本照明工業会の別の表）に合えばその範囲。get は列名から値を返す関数"""
    for a in c.get("alt", []) if get else []:
        if get(a["field"]) == a["value"]:
            return a["min"], a["max"]
    return c["min"], c["max"]


def in_class(c, v, get=None):
    """区分に入るか：数値の範囲（min〜max）か、文字列の値（value。温水洗浄便座の貯湯式／瞬間式など）"""
    if v is None:
        return False
    if "value" in c:
        return v == c["value"]
    lo, hi = class_bounds(c, get)
    return lo <= v <= hi


def in_where(c, get):
    """区分の追加条件（where：別の列の min・max か value。照明の小型機を明るさで、エコキュートを寒冷地用かどうかで分けるなど）に合うか。get は列名から値を返す関数"""
    w = c.get("where")
    if not w:
        return True
    v = get(w["field"])
    if "value" in w:
        return v == w["value"]
    return v is not None and w.get("min", float("-inf")) <= v <= w.get("max", float("inf"))


def class_of(genre, m):
    return next((c for c in genre["classes"]
                 if in_class(c, m[genre["class_field"]], m.get) and in_where(c, m.get)), None)


def load_popular(genre):
    """人気順（scripts/fetch_popular.py が作る）。なければ None"""
    p = genre.popular_json
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def popular_slugs(genre, models, top=10, per_class=5):
    """毎日価格を調べる人気機種：ジャンル全体の上位と、区分ごとの上位（価格が取れない機種もあるので、表示する数より多め）"""
    data = load_popular(genre)
    if not data:
        return set()
    by = {m["slug"]: m for m in models}
    slugs = [x["slug"] for x in data["items"] if x["slug"] in by]
    out, n = set(slugs[:top]), {}
    for s in slugs:
        c = class_of(genre, by[s])
        if c and n.get(c["id"], 0) < per_class:
            n[c["id"]] = n.get(c["id"], 0) + 1
            out.add(s)
    return out


def price_file(slug: str, prices_dir: Path) -> Path:
    return Path(prices_dir) / f"{slug}.json"


def load_history(slug: str, prices_dir: Path):
    p = price_file(slug, prices_dir)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return []


def save_history(slug: str, history, prices_dir: Path):
    p = price_file(slug, prices_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")


def listing_key(url):
    """出品を見分けるURL。バリューコマースの報酬付きリンク（…&vc_url=商品URL）は中の商品URLにする
    （2026-12-18 から価格履歴の url がこの形になったため、同じ出品でも前日までと文字列が違う）"""
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(url or "").query).get("vc_url")
    return q[0] if q else url
