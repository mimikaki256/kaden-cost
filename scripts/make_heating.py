"""「暖房の燃料代くらべ」のデータを作る（出力: data/heating.json、コミットする）。

省エネ型製品情報サイトの一括CSV（catalog_csv/、git 対象外）から、機種ごとに
暖房の出力と1時間あたりの燃料・電気の使用量を取り出す。燃料代への換算はページ側（JS）で、
利用者が変えられる単価を使って行う。

  エアコン      … 暖房標準能力（外気7℃）(kW) と、そのときの暖房消費電力(W)
  石油ストーブ  … 暖房出力・最大(kW)、燃料消費量・最大(L/h)、消費電力・燃焼(強)(W)
  ガスストーブ  … 暖房出力・最大(kW)、ガス消費量・最大(kW)、消費電力・燃焼(強)(W)

単価の初期値と出典は PRICES に書く（変えたらページの出典表記も自動で変わる）。
  python scripts/make_heating.py
"""
import csv
import io
import json
import re
import time
import unicodedata

from common import ROOT

CSV_DIR = ROOT / "catalog_csv"
OUT = ROOT / "data" / "heating.json"

# 単価の初期値（ページで変更できる）。値は出典で確認したものだけ書く
PRICES = {
    "elec": {"label": "電気", "unit": "円/kWh", "value": 31,
             "source": "公益社団法人 全国家庭電気製品公正取引協議会の目安単価"},
    "kerosene": {"label": "灯油", "unit": "円/L", "value": 146,
                 "source": "資源エネルギー庁 石油製品小売市況調査（2026年12月9日公表・12月7日調査、灯油 店頭 18L 全国 2,630円＝146.1円/L）"},
    "citygas": {"label": "都市ガス", "unit": "円/m³", "value": 183.75,
                "source": "東京ガス 一般契約料金表B（21〜80m³）の2026年12月検針分の単位料金（東京地区等、税込）。地域・会社で違います"},
    "lpg": {"label": "LPガス", "unit": "円/m³", "value": 732,
            "source": "石油情報センター LPガス一般小売価格 2026年10月確報 全国平均（20m³ 17,164円と10m³ 9,843円の差を10m³で割ったもの＝基本料金を除いた1m³あたり）"},
}
# 発熱量（総発熱量）。都市ガス13Aは東京ガス等の「1m³（45MJ）」、LPガス（プロパン）は経済産業省の審議会資料の102MJ/m³
HEAT_VALUE = {"citygas": 45, "lpg": 102}
SINCE = {"aircon": "2025-01-01", "oil": "2022-01-01", "gas": "2000-01-01"}


def rows(name):
    text = (CSV_DIR / f"{name}.csv").read_bytes().decode("cp932", errors="replace")
    return list(csv.DictReader(io.StringIO(text)))


def jdate(s):
    m = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", s or "")
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def num(s):
    try:
        return float((s or "").replace(",", ""))
    except ValueError:
        return None


def model_key(r):
    return (r["メーカーまたはブランド"], re.sub(r"\s+", "", unicodedata.normalize("NFKC", r["機種名(型番)"])).upper())


def collect(name, since, cols):
    out = {}
    for r in rows(name):
        if jdate(r.get("本サイト掲載日")) < since:
            continue
        vals = [num(r.get(c)) for c in cols]
        if any(v is None or v <= 0 for v in vals[:2]):
            continue
        out[model_key(r)] = [v or 0 for v in vals]
    return sorted(out.values())


def main():
    data = {
        "prices": PRICES, "heat_value": HEAT_VALUE, "since": SINCE,
        "downloaded": time.strftime("%Y-%m-%d", time.localtime((CSV_DIR / "oilstove.csv").stat().st_mtime)),
        # [暖房出力kW, 消費電力W]
        "aircon": collect("aircon", SINCE["aircon"], ["暖房・暖房標準能力(外気7℃)(kW)", "暖房・消費電力(W)"]),
        # [暖房出力kW, 灯油 L/h, 電気 W]
        "oil": collect("oilstove", SINCE["oil"], ["暖房出力・最大(kW)", "燃料消費量・最大(L/h)", "消費電力・燃焼(強)(W)"]),
        # [暖房出力kW, ガス消費量kW, 電気 W]
        "gas": collect("gasstove", SINCE["gas"], ["暖房出力・最大(kW)", "ガス消費量・最大(kW)", "消費電力・燃焼(強)(W)"]),
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    for k in ("aircon", "oil", "gas"):
        print(k, len(data[k]))
    print(f"→ {OUT}（{OUT.stat().st_size:,} バイト）")


if __name__ == "__main__":
    main()
