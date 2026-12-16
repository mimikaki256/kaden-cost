"""機種の写真の点検：「NO IMAGE」・ロゴだけ・別の商品の画像を探すためのもの。Yahoo! の API は使わない。

  python scripts/check_photos.py                … 怪しい写真の一覧を表示し、tests/out/photos.html に並べる
  python scripts/check_photos.py --new 2026-12-17 … その日以降に価格が取れた機種だけ
  python scripts/check_photos.py --fix          … NOT_PHOTO に登録済みの画像・消えた画像を、価格履歴の最新の記録から外す

怪しいもの：(1) メーカーかジャンルの違う機種どうしで中身が同じ画像、3機種以上で同じ画像
            (2) 白くない部分がとても少ない画像（ロゴや文字だけのことがある。白い家電も混ざるので目で見る）
写真ではない画像を見つけたら、photos.html の画像の下に出る MD5 を photos.py の NOT_PHOTO に足し、--fix で外す。
画像は調べるために小さいもの（146px）を読むだけで保存しない。photos.html も配信元の画像を直接表示する
（見るときは .claude/launch.json の sample-site で /photos.html を開く）。
"""
import argparse
import hashlib
import html
import io
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from common import ROOT, list_genres, load_history, load_models, save_history
from photos import load_small

SPARSE = .12  # 白くない部分がこの割合より少なければ「怪しい」に入れる


def ink(content):
    """白くない画素の割合。画像として読めなければ 0"""
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(content)).convert("L")
    except Exception:
        return 0.0
    return sum(im.histogram()[:238]) / (im.width * im.height)


def suspicious(rows):
    """rows（md5・ink・maker・genre を持つ dict）から怪しいものを（理由, rows）の一覧で返す"""
    by_md5 = defaultdict(list)
    for r in rows:
        by_md5[r["md5"]].append(r)
    out = []
    for same in by_md5.values():
        if len(same) >= 3 or len({(r["genre"], r["maker"]) for r in same}) > 1:
            out.append(("同じ画像", same))
    listed = {r["md5"] for _, same in out for r in same}
    sparse = sorted((r for r in rows if r["ink"] < SPARSE and r["md5"] not in listed), key=lambda r: r["ink"])
    if sparse:
        out.append(("白くない部分が少ない", sparse))
    return out


def page(groups):
    esc = html.escape
    parts = ['<!DOCTYPE html><meta charset="utf-8"><title>写真の点検</title>'
             "<style>body{font:11px sans-serif}div{display:flex;flex-wrap:wrap;gap:6px}"
             "figure{width:112px;margin:0;overflow-wrap:anywhere}img{width:110px;border:1px solid #ccc}</style>"]
    for title, rows in groups:
        parts.append(f"<h2>{esc(title)}（{len(rows)}）</h2><div>")
        parts += [f'<figure><img src="{esc(r["url"])}" alt=""><figcaption>{esc(r["maker"])} {esc(r["model"])}<br>{r["md5"]}</figcaption></figure>'
                  for r in rows]
        parts.append("</div>")
    return "\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre")
    ap.add_argument("--new", metavar="YYYY-MM-DD", help="この日以降に価格が取れた機種だけ")
    ap.add_argument("--fix", action="store_true", help="写真ではない画像・消えた画像を価格履歴から外す")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    rows = []
    for g in list_genres(only=[args.genre] if args.genre else None):
        for m in load_models(g):
            hist = load_history(m["slug"], g.prices_dir)
            if not hist or not hist[-1].get("image") or (args.new and hist[-1]["date"] < args.new):
                continue
            rows.append({"genre": g.id, "maker": m.get("maker") or "", "model": m["model"], "slug": m["slug"], "prices_dir": g.prices_dir,
                         "url": hist[-1]["image"].replace("/i/j/", "/i/g/"), "chosen": bool(hist[-1].get("image_shop"))})
    with ThreadPoolExecutor(6) as ex:
        bodies = list(ex.map(lambda r: load_small(r["url"]), rows))
    missing = [r for r, b in zip(rows, bodies) if b is None]
    failed = sum(b == b"" for b in bodies)
    ok = []
    for r, b in zip(rows, bodies):
        if b:
            ok.append({**r, "md5": hashlib.md5(b).hexdigest(), "ink": ink(b)})
    groups = suspicious(ok)
    for title, same in groups:
        if title == "同じ画像":
            print(f"同じ画像 {same[0]['md5']}：" + "、".join(f"{r['maker']} {r['model']}" for r in same[:6])
                  + (f" ほか{len(same) - 6}機種" if len(same) > 6 else ""))
        else:
            print(f"{title}：{len(same)}機種")
    for g in sorted({r["genre"] for r in ok}):
        groups.append((g, [r for r in ok if r["genre"] == g]))
    out = ROOT / "tests" / "out" / "photos.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(groups), encoding="utf-8")
    print(f"写真 {len(rows)} 機種（新しい選び方で選んだもの {sum(r['chosen'] for r in rows)}）、"
          f"写真なしにした・消えた画像 {len(missing)}、通信できなかった {failed} → {out.relative_to(ROOT)}")
    for r in missing:
        print(f"  写真なし：{r['genre']} {r['maker']} {r['model']}")
        if args.fix:
            hist = load_history(r["slug"], r["prices_dir"])
            hist[-1]["image"] = hist[-1]["image_shop"] = None
            save_history(r["slug"], hist, r["prices_dir"])


if __name__ == "__main__":
    main()
