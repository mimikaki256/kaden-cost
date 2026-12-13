"""型番照合と最安選択のテスト（架空の商品名）  python tests/test_match.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from fetch_prices import pick_cheapest  # noqa: E402

EX = ["中古", "アウトレット"]
ACC = ["棚", "交換"]
hits = [
    {"name": "【中古】サンプル電機 SMP-F41C 411L", "price": 50000, "inStock": True},
    {"name": "SMP-F41C用 交換 棚", "price": 3000, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 SMP－F41C 411L 5ドア", "price": 99800, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 smp-f41c 411L", "price": 97000, "inStock": False},
    {"name": "サンプル電機 冷蔵庫 SMP F41C（ホワイト）", "price": 98500, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 SMP-F41CX 別機種", "price": 90000, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 SMP-F41C-W 色コード付き", "price": 98000, "inStock": True},
]
best = pick_cheapest(hits, "SMP-F41C", EX, ACC, 15000, 5000)
print("選ばれた商品:", best["name"], best["price"])
# 中古・棚・在庫なし・別機種(F41CX)を除き、色コード付き(F41C-W)の98,000円が最安になるはず
assert best["price"] == 98000, best
assert pick_cheapest(hits[:2], "SMP-F41C", EX, ACC, 15000, 5000) is None
print("OK")

# 色コードを除いた基本型番で、括弧付き・ハイフン付きの色コード表記どちらにも一致するか
hits2 = [
    {"name": "東芝 冷蔵庫 GR-R510FZ(XK) 508L", "price": 300000, "inStock": True},
    {"name": "東芝 GR-R510FZ-XK フロストグレージュ", "price": 290000, "inStock": True},
    {"name": "東芝 GR-R510FZS 別機種", "price": 100000, "inStock": True},
]
assert pick_cheapest(hits2, "GR-R510FZ", EX)["price"] == 290000
assert pick_cheapest(hits2, "GR-R510FZ(XK)", EX)["price"] == 290000
print("OK2")

# 本体の商品名に「棚」が入っていても除外しない（付属品とは価格で区別）
hits3 = [
    {"name": "SMP-F41C 対応 交換用ドアポケット", "price": 4800, "inStock": True},
    {"name": "SMP-F41C用 棚", "price": 6000, "inStock": True},
    {"name": "サンプル電機 SMP-F41C 強化ガラス棚 家電リサイクル対応", "price": 95000, "inStock": True},
]
assert pick_cheapest(hits3, "SMP-F41C", EX, ACC, 15000, 5000)["price"] == 95000
print("OK3")

# 中古店の「○年製」「店頭併売品」は除外語で落とす（genre.json の search.exclude_words）
import json
cfg = json.loads((Path(__file__).resolve().parent.parent / "genres" / "reizouko" / "genre.json")
                 .read_text(encoding="utf-8"))["search"]
hits4 = [
    {"name": "冷蔵庫 GR-V41GK 411L 2022年製 店頭併売品", "price": 68090, "inStock": True},
    {"name": "東芝 GR-V41GK 411L 新品", "price": 120000, "inStock": True},
]
assert pick_cheapest(hits4, "GR-V41GK", cfg["exclude_words"], cfg["accessory_words"],
                     cfg["accessory_price_max"], cfg["min_price"])["price"] == 120000
print("OK4")

# 新品のみ・中古店の除外・容量あたりの下限価格
from fetch_prices import pick_for_genre, min_price_for  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from common import list_genres  # noqa: E402
g = list_genres(only=["reizouko"])[0]
m = {"model": "R-VW57V", "capacity_l": 570}
assert min_price_for(m, g) == 57000
hits5 = [
    {"name": "日立 R-VW57V 用 製氷皿", "price": 15279, "inStock": True, "seller": {"name": "生活雑貨店"}},
    {"name": "日立 冷蔵庫 R-VW57V 570L", "price": 98000, "inStock": True, "seller": {"name": "学生リサイクルショップ"}},
    {"name": "日立 冷蔵庫 R-VW57V 570L", "price": 99000, "inStock": True, "condition": "used", "seller": {"name": "A店"}},
    {"name": "日立 冷蔵庫 R-VW57V 570L", "price": 180000, "inStock": True, "condition": "new", "seller": {"name": "B店"}},
]
assert pick_for_genre(hits5, m, g)["price"] == 180000
print("OK5")

# 「-003」のような数字の枝番は部品の品番なので除外、英字の色コードは採用
hits6 = [
    {"name": "日立 パーツ 【R-VW57V-173】 ドア(フリ-ザシタ)N", "price": 69500, "inStock": True},
    {"name": "日立 冷蔵庫 R-VW57V-W 570L", "price": 160000, "inStock": True},
]
assert pick_cheapest(hits6, "R-VW57V", [])["price"] == 160000
print("OK6")
