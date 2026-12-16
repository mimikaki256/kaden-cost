"""SNSで共有されたときに出るサイト共通の画像 static/og.png（1200×630）を作る。

  pip install pillow
  python scripts/make_og_image.py --font C:/Windows/Fonts/NotoSansJP-VF.ttf

サイト名・キャッチコピー（site.json）や色（static/style.css）を変えたら実行し直してコミットする。
商品画像・メーカーのロゴは使わない。フォントは Noto Sans JP（SIL Open Font License）の可変フォント。
"""
import argparse
import re

from PIL import Image, ImageDraw, ImageFont

from common import ROOT, load_site

W, H = 1200, 630
S = 2  # 2倍で描いて縮め、斜めの線をなめらかにする
BOLT = [(13.2, 2.5), (5.5, 13.3), (11.1, 13.3), (9.8, 21.5), (17.5, 10.7), (11.9, 10.7)]  # static/favicon.svg と同じ印


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", required=True, help="Noto Sans JP の可変フォント（.ttf）")
    args = ap.parse_args()
    site = load_site()
    css = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
    col = {k: re.search(rf"--{k}:\s*(#[0-9a-f]{{6}})", css).group(1) for k in ("bg", "surface", "ink", "ink2", "brand", "run", "line")}

    img = Image.new("RGB", (W * S, H * S), col["bg"])
    d = ImageDraw.Draw(img)

    def font(size, weight):
        f = ImageFont.truetype(args.font, size * S)
        f.set_variation_by_axes([weight])
        return f

    def box(x0, y0, x1, y1, r, fill, **kw):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill=fill, **kw)

    def text(x, y, s, size, weight, fill, anchor="lm", max_w=None):
        while max_w and d.textlength(s, font(size, weight)) > max_w * S:  # 長い名前に変えてもはみ出さない
            size -= 1
        d.text((x * S, y * S), s, font=font(size, weight), fill=fill, anchor=anchor)

    box(50, 50, W - 50, H - 50, 28, col["surface"], outline=col["line"], width=2 * S)
    box(100, 112, 196, 208, 22, col["brand"])
    d.polygon([((100 + x * 4) * S, (112 + y * 4) * S) for x, y in BOLT], fill=col["surface"])
    text(224, 160, site["site_name"], 78, 800, col["ink"], max_w=870)
    text(100, 290, site["site_tagline"], 44, 600, col["ink2"], max_w=1000)

    # 総額の内訳の棒（サイトのランキングと同じ配色。数字は入れない）
    box(100, 372, 1100, 458, 16, col["run"])
    box(100, 372, 700, 458, 16, col["brand"], corners=(True, False, False, True))
    text(400, 414, "本体価格", 40, 700, col["surface"], "mm")
    text(900, 414, "電気代", 40, 700, col["ink"], "mm")
    text(600, 518, "合計のトータルコストで比べる", 36, 700, col["brand"], "mm", max_w=1000)

    out = ROOT / "static" / "og.png"
    img.resize((W, H), Image.LANCZOS).quantize(128, dither=Image.Dither.NONE).save(out, optimize=True)
    print(f"{out.relative_to(ROOT)} {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
