"""定期取得のあとの点検：その日に初めて価格が入った機種の商品名と、新しく選ばれた写真を並べる。Yahoo! の API は使わない。何も書き換えない。

  python scripts/daily_check.py                    … 最新の日付の分の商品名を表示
  python scripts/daily_check.py --date 2026-12-28  … その日の分
  python scripts/daily_check.py --sheets フォルダ   … 写真の一覧画像（1枚84機種）も作る。リポジトリの外の一時フォルダに作り、見終わったら消す

写真ではない画像を見つけたら、check_photos.py の説明のとおり photos.py の NOT_PHOTO に足す。
"""
import argparse
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import list_genres, load_history, load_models
from photos import load_small

COLS, ROWS, W, H = 12, 7, 128, 146


def pick(rows, date):
    """rows（ジャンル, 型番, 価格履歴）から、date に初めて価格が入った機種と、写真がそれまでと違う機種を返す"""
    new, photos = [], []
    for genre, model, history in rows:
        history = sorted((h for h in history if h["date"] <= date), key=lambda h: h["date"])
        if not history or history[-1]["date"] != date:
            continue
        last, before = history[-1], history[:-1]
        if not before:
            new.append((genre, model, last["price"], last.get("name", "")))
        if last.get("image") and last["image"] not in {h.get("image") for h in before}:
            photos.append((genre, model, last["image"]))
    return new, photos


def write_sheets(photos, out):
    from PIL import Image, ImageDraw

    def get(row):
        try:
            return Image.open(io.BytesIO(load_small(row[2]))).convert("RGB")
        except Exception:
            return None

    with ThreadPoolExecutor(8) as ex:
        images = list(ex.map(get, photos))
    out.mkdir(parents=True, exist_ok=True)
    per = COLS * ROWS
    for p in range(0, len(photos), per):
        sheet = Image.new("RGB", (COLS * W, ROWS * H), "white")
        draw = ImageDraw.Draw(sheet)
        for i, (row, im) in enumerate(zip(photos[p:p + per], images[p:p + per])):
            x, y = i % COLS * W, i // COLS * H
            if im:
                im.thumbnail((W - 4, W - 4))
                sheet.paste(im, (x + 2, y + 2))
            draw.text((x + 2, y + W), f"{row[0][:4]} {row[1]}"[:20].encode("ascii", "replace").decode(), fill="red")
        path = out / f"photos{p // per + 1}.png"
        sheet.save(path)
        print(path)
    for row, im in zip(photos, images):
        if im is None:
            print("[読めない写真]", *row)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--sheets", type=Path)
    args = ap.parse_args()
    rows = [(g.id, m["model"], load_history(m["slug"], g.prices_dir)) for g in list_genres() for m in load_models(g)]
    date = args.date or max(h["date"] for _, _, hist in rows for h in hist)
    new, photos = pick(rows, date)
    print(f"{date}：初めて価格が入った機種 {len(new)}、新しい写真 {len(photos)}")
    for genre, model, price, name in new:
        print(f"[{genre}] {model} {price:,}円 {name}")
    if args.sheets:
        write_sheets(photos, args.sheets)


if __name__ == "__main__":
    main()
