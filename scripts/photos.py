"""機種の写真の選び方（fetch_prices.py から使う）。

同じ型番の出品の中から、次の順で写真を選ぶ（2026-12-16 ユーザーの了承）：
  1. メーカーの公式ショップの写真（宣伝文字だらけのものは除く）
  2. 背景が白く、宣伝文字・店のマークが少ない写真（点数が低いほどよい）
  3. どれも同じくらいなら、最安値の出品の写真
画像は点数を付けるために小さいもの（146px）を読むだけで、保存も加工もしない。
"""
import hashlib
import io
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import requests

# 商品の写真ではない画像（146pxの中身のMD5）。写真なしとして扱い、サイトではジャンルのアイコンを出す。
# 点数だけでは白い家電とロゴだけの画像を見分けられないので、見つけたらここに足す
NOT_PHOTO = {
    "094ad2a15649ae0044ee195e7e1dfd87", "a24c1c1ace0929cab0b04cd2bbb5df66",  # NO IMAGE
    "4c993c4bf0a6b072b2b86af495a886a5",  # NO IMAGE
    "6d3755efb715bdc002f26cdcd04f3ca5", "945092efc8964f3808c64779b4266b87",  # Hisense のロゴだけ
    "3f845cf8cb9cb55f9b13c12e779282f2",  # 画像準備中
    "156ea4c93775d02d6e9e8e7f910d6509", "f998d54cfd1d158c92b3a1bf19336734", "dcfbfa841d686f5387ecd115340ea78d",  # NO IMAGE
    "b222f9411f5f8dee029bf9c731ea0e9a", "299d5dcc11ffbeec24c5600affe69042",  # 画像はありません
    "da267d2676a543258cd3bf17cbb3e4b6",  # 真っ白
    "0046b8fb13b268c3192fa1827a4e46a5", "3b6a260fb8bbf966d07411487e2d5635",  # 画像準備中（2026-12-19 照明）
    "fab7d9e9a957be91e3cfd47111218b43",  # NO IMAGE 写真は準備中です（2026-12-20 電球）
    "043ddc52e0edaeeb9737880784e0519e",  # No image 画像はありません（2026-12-24 電子レンジ）
    "c2616b3a7992c30a3adc49df3182b8e6",  # 写真はございません（2026-12-26 便座）
    "657918c4b319a0cc5beef3abbf675889",  # 「アウトレット品」と入った出品の写真（2026-12-26 テレビ。価格は別の店の新品）
    "611ec44323ebc8759383a78629dab709",  # No images（2026-12-29 便座）
    "470fee0f619311c424749620f7477c78",  # No Image 画像は準備中です（2027-01-01 ガステーブル）
}
MAX_CANDIDATES = 10  # 1機種で比べる写真の数（最安値から順に）
OFFICIAL_MAX = 1.0  # 公式ショップの写真でも、これより宣伝文字が多いものは優先しない
SAME = .15  # 点数の差がこれ以下なら、最安値の出品の写真を使う

# 店名にメーカー名と「公式」などが入らない公式ショップ（店名の一部 → メーカー名の一部）
OFFICIAL_SHOPS = {"ニトリ": "ニトリ", "アイリスプラザ": "アイリス", "くらしのeショップ": "山善",
                  # 2026-12-17 Yahoo!ショッピングの会社概要で運営会社を確認
                  "パナソニック ストア プラス": "パナソニック", "Life on Products": "Life on Products"}


def clutter(content):
    """宣伝文字やマークの多さ（0に近いほど、白い背景に商品だけの写真）。画像として読めなければ None"""
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(content)).convert("RGB")
    except Exception:
        return None
    # 正方形でない画像は、Yahoo! が余白を付けずに返すことがあるので、白い正方形の中央に置いてから見る
    size = 96
    im.thumbnail((size, size))
    base = Image.new("RGB", (size, size), "white")
    base.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
    px = base.load()
    white = [[min(px[x, y]) >= 238 for x in range(size)] for y in range(size)]
    # 縁（外側3px）の白くない割合：背景写真・色付きの枠・帯
    ring = [(x, y) for y in range(size) for x in range(size) if min(x, y, size - 1 - x, size - 1 - y) < 3]
    edge = sum(not white[y][x] for x, y in ring) / len(ring)
    # 四隅（各30%）の鮮やかな色：割引・容量・店名などのマーク
    c = int(size * .3)
    corner = [(x, y) for y in range(size) for x in range(size) if (x < c or x >= size - c) and (y < c or y >= size - c)]
    vivid = sum(max(px[x, y]) - min(px[x, y]) > 80 for x, y in corner) / len(corner)
    # 白い背景の上に離れて浮いている小さなかたまりの数：文字
    seen = [[False] * size for _ in range(size)]
    small = 0
    for y in range(size):
        for x in range(size):
            if white[y][x] or seen[y][x]:
                continue
            stack, n = [(x, y)], 0
            seen[y][x] = True
            while stack:
                a, b = stack.pop()
                n += 1
                for p, q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= p < size and 0 <= q < size and not white[q][p] and not seen[q][p]:
                        seen[q][p] = True
                        stack.append((p, q))
            if 2 <= n < 150:
                small += 1
    return round(edge * 2 + vivid * 4 + min(small, 25) * .06, 3)


def hit_image(hit):
    return (hit.get("exImage") or {}).get("url") or (hit.get("image") or {}).get("medium")


def hit_shop(hit):
    return (hit.get("seller") or {}).get("name") or ""


def is_official(shop, maker):
    """メーカーの公式ショップか。「○○公認」「正規取扱店」などの販売店は含めない"""
    norm = lambda x: unicodedata.normalize("NFKC", x or "").upper()
    shop, maker = norm(shop), norm(maker)
    if any(norm(a) in shop and norm(b) in maker for a, b in OFFICIAL_SHOPS.items()):
        return True
    names = [x.strip() for x in re.split(r"[、,/・]", maker) if len(x.strip()) >= 2]
    return any(x in shop for x in names) and bool(re.search(r"公式|直営|オフィシャル|OFFICIAL|DIRECT", shop))


def load_small(url, get=requests.get):
    """146px の画像の中身。存在しない画像・写真ではない画像は None、通信できなかったときは b"" """
    try:
        r = get(url.replace("/i/j/", "/i/g/"), timeout=10)
    except requests.RequestException:
        return b""
    if r.status_code != 200 or hashlib.md5(r.content).hexdigest() in NOT_PHOTO:
        return None
    return r.content


def choose_photo(hits, best, maker, previous=None, recheck=True, get=requests.get):
    """hits（型番が一致した出品）から写真を選び、（画像のURL, その店名）を返す。なければ（None, None）。
    previous … 前回の価格履歴。前に選んだ写真がまだ出品されていれば、recheck のとき以外はそのまま使う"""
    cands, seen = [], set()
    for h in [best] + sorted(hits, key=lambda h: (not is_official(hit_shop(h), maker), h["price"])):
        url = hit_image(h)
        if url and url not in seen:
            seen.add(url)
            cands.append((url, hit_shop(h)))
    if previous and previous.get("image_shop") and not recheck:
        for c in cands:
            if c[0] == previous.get("image"):
                return c
    cands = cands[:MAX_CANDIDATES]
    with ThreadPoolExecutor(5) as ex:
        bodies = list(ex.map(lambda c: load_small(c[0], get), cands))
    rated = []
    for c, body in zip(cands, bodies):
        if body is None:
            continue
        try:
            score = clutter(body) if body else None
        except ImportError:  # Pillow がない環境では、最安値の出品の写真を使う
            score = None
        rated.append((9.0 if score is None else score, c))
    if not rated:
        return None, None
    official = [x for x in rated if is_official(x[1][1], maker) and x[0] <= OFFICIAL_MAX]
    pool = official or rated
    low = min(x[0] for x in pool)
    return next(c for score, c in pool if score <= low + SAME)  # 最安値の出品が先頭にある
