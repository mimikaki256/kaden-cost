"""生成したサイト（public/）を機械的に点検する。何も書き換えない。

  python scripts/check_site.py                 … 全ページ（約1万ページで数分。バックグラウンドで）
  python scripts/check_site.py --genre aircon  … トップ・共通ページと、そのジャンルだけ
  python scripts/check_site.py --dir DIR       … 別の出力フォルダ

調べること：
  リンク切れ（存在しないページ・#アンカー）／noindex のページへのリンク（数だけ）／
  サイトマップと canonical の食い違い（サイトマップに noindex のページ・canonical が自分と違うページ・
  noindex でないのにサイトマップにないページ）／h1 が1つでない・見出しの段が飛ぶ・alt のない img／
  title・description がない・長すぎる・ほかのページと同じ（noindex のページは数えない）／
  構造化データ（JSON-LD）が読めない・BreadcrumbList がない（トップと404を除く）・パンくずの最後が自分のURLでない・
  BreadcrumbList と ItemList の行き先のページがない・ItemList が noindex のページを指す・番号が1から順でない
"""
import argparse
import json
import re
import sys
import urllib.parse
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from common import load_site  # noqa: E402

HREF = re.compile(r'<(?:a|link)\b[^>]*?\bhref="([^"]*)"', re.I)
SRC = re.compile(r'<(?:img|script)\b[^>]*?\bsrc="([^"]*)"', re.I)
ID = re.compile(r'\bid="([^"]+)"')
HEAD = re.compile(r"<h([1-6])\b", re.I)
IMG = re.compile(r"<img\b[^>]*>", re.I)
CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')
NOINDEX = '<meta name="robots" content="noindex">'
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
DESC = re.compile(r'<meta name="description" content="([^"]*)"')
TITLE_MAX = 60   # 検索結果で切れやすい長さの目安（全角も1文字と数える）
DESC_MAX = 160
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

JS_HASH_PAGES = {"kakaku-denkidai.html", "kishu-hikaku.html"}  # # をJSが読むページ（kakaku.js・kurabe.js。#<ジャンル>/<区分>）
JS_HASHES = {"cmp"}  # recalc.js が読む #（区分ページの #cmp＝比べる欄を開く。要素の id ではない）


def strip_code(s):
    """<script>・コメントの中は調べない（JS の文字列の中のタグを拾わないため）"""
    s = re.sub(r"<script\b(?![^>]*\bsrc=)[^>]*>.*?</script>", "", s, flags=re.S | re.I)
    return re.sub(r"<!--.*?-->", "", s, flags=re.S)


def check_page(s):
    """1ページの見出しと画像の問題（文字列のリスト）"""
    out = []
    levels = [int(x) for x in HEAD.findall(s)]
    if levels.count(1) != 1:
        out.append(f"h1 が{levels.count(1)}個")
    prev = 0
    for lv in levels:
        if prev and lv > prev + 1:
            out.append(f"見出しが h{prev} から h{lv} に飛ぶ")
            break
        prev = lv
    for tag in IMG.findall(s):
        if not re.search(r'\balt="', tag):
            out.append("alt のない img")
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(ROOT / "public"))
    ap.add_argument("--genre", help="このジャンルのページだけ（トップ・共通ページも見る）")
    a = ap.parse_args()
    out = Path(a.dir)
    base = load_site()["base_url"].rstrip("/")
    # <ジャンル>/more.html は recalc.js が読み込む行だけの部品（ページではない）なので点検しない
    pages = sorted(p for p in out.rglob("*.html") if p.name != "more.html")
    if a.genre:
        pages = [p for p in pages if len(p.relative_to(out).parts) == 1 or p.relative_to(out).parts[0] == a.genre]
    rel = {p.relative_to(out).as_posix() for p in out.rglob("*.html")}
    sm = out / "sitemap.xml"
    sitemap = set(re.findall(r"<loc>([^<]+)</loc>", sm.read_text(encoding="utf-8"))) if sm.exists() else set()
    if sm.exists() and "<sitemapindex" in sm.read_text(encoding="utf-8"):
        # sitemap.xml は種類ごとの sitemap-*.xml の一覧（2026-12-25）。中の URL を集める
        children, sitemap = sitemap, set()
        for u in children:
            f = out / u.rsplit("/", 1)[-1]
            if not f.exists():
                print("サイトマップの一覧にあるファイルがない:", u)
                continue
            sitemap |= set(re.findall(r"<loc>([^<]+)</loc>", f.read_text(encoding="utf-8")))

    def url_of(r):
        return f"{base}/{r[:-len('index.html')] if r.endswith('index.html') else r}"

    ids, noindex, problems = {}, set(), Counter()
    links = []  # (ページ, 行き先のパス, アンカー)
    ld_links = []  # (ページ, 種類, 行き先のURL)
    titles, descs = {}, {}  # 文言 → ページのリスト（noindex でないページだけ）
    examples = {}

    def bad(kind, where):
        problems[kind] += 1
        examples.setdefault(kind, []).append(where)

    for p in pages:
        r = p.relative_to(out).as_posix()
        s = p.read_text(encoding="utf-8")
        if NOINDEX in s:
            noindex.add(r)
        body = strip_code(s)
        ids[r] = set(ID.findall(body))
        # 機種ページの順位の札の行き先 #r-<slug> は、行の id ではなく data-slug を recalc.js の jumpRow が探す
        ids[r] |= {"r-" + x for x in re.findall(r'<tr data-slug="([^"]+)"', body)}
        # 機種ページの「並べて比べる」の行き先 #cmp は、ランキングのページで recalc.js が作る画面の下の欄（cmpDraw）
        if 'data-slug="' in body:
            ids[r].add("cmp")
        for k in check_page(body):
            bad(k, r)
        if r not in noindex and r != "404.html":
            t, d = TITLE.search(s), DESC.search(s)
            t = t.group(1).strip() if t else ""
            d = d.group(1).strip() if d else ""
            if not t:
                bad("title がない", r)
            elif len(t) > TITLE_MAX:
                bad(f"title が{TITLE_MAX}文字超", f"{r}（{len(t)}文字）")
            if not d:
                bad("description がない", r)
            elif len(d) > DESC_MAX:
                bad(f"description が{DESC_MAX}文字超", f"{r}（{len(d)}文字）")
            titles.setdefault(t, []).append(r)
            descs.setdefault(d, []).append(r)
        types = []
        for raw in LD.findall(s):
            try:
                d = json.loads(raw)
            except ValueError:
                bad("構造化データが読めない", r)
                continue
            for d in d if isinstance(d, list) else [d]:
                t = d.get("@type")
                types.append(t)
                if t not in ("BreadcrumbList", "ItemList"):
                    continue
                el = d.get("itemListElement") or []
                if [x.get("position") for x in el] != list(range(1, len(el) + 1)):
                    bad(f"{t} の番号が1から順でない", r)
                if t == "ItemList" and d.get("numberOfItems") not in (None, len(el)):
                    bad("ItemList の numberOfItems が件数と違う", r)
                key = "item" if t == "BreadcrumbList" else "url"
                for x in el:
                    ld_links.append((r, t, x.get(key, "")))
                if t == "BreadcrumbList" and el and el[-1].get("item") != url_of(r):
                    bad("パンくずの最後が自分のURLでない", f"{r} → {el[-1].get('item')}")
        if "BreadcrumbList" not in types and r not in ("index.html", "404.html"):
            bad("BreadcrumbList がない", r)
        c = CANON.search(s)
        if r != "404.html":
            if not c:
                bad("canonical がない", r)
            elif c.group(1) != url_of(r) and c.group(1) not in sitemap:
                bad("canonical が自分のURLと違う", f"{r} → {c.group(1)}")
        # canonical がサイトマップにあるほかのページ＝同じ問いのページへまとめたページ（build_site.py の GEKKAN_SAME）。サイトマップには載せない
        merged = bool(c) and c.group(1) != url_of(r) and c.group(1) in sitemap
        in_sm = url_of(r) in sitemap
        if (r in noindex or merged) and in_sm:
            bad("noindex なのにサイトマップにある", r)
        if r not in noindex and not merged and not in_sm and r != "404.html":
            bad("noindex でないのにサイトマップにない", r)
        for u in HREF.findall(body) + SRC.findall(body):
            u = u.replace("&amp;", "&")
            if u.startswith(base + "/"):
                u = "/" + u[len(base) + 1:]
            sp = urllib.parse.urlsplit(u)
            if sp.scheme or sp.netloc or u.startswith(("mailto:", "javascript:")):
                continue
            path = sp.path
            if path.startswith("/"):
                target = path.lstrip("/")
            elif path:
                target = (Path(r).parent / path).as_posix()
                target = Path(*[x for x in target.split("/")]).as_posix()
                parts = []
                for x in target.split("/"):
                    if x == "..":
                        parts and parts.pop()
                    elif x not in (".", ""):
                        parts.append(x)
                target = "/".join(parts)
            else:
                target = r
            if target == "" or target.endswith("/"):
                target += "index.html"
            links.append((r, target, sp.fragment))

    for r, target, frag in links:
        if target.endswith(".html"):
            if target not in rel:
                bad("リンク切れ（ページがない）", f"{r} → {target}")
                continue
            if target in noindex and target != r:
                problems["noindex のページへのリンク"] += 1
                examples.setdefault("noindex のページへのリンク", []).append(f"{r} → {target}")
            # 本体価格と電気代の図は「#ジャンル/区分」をページの JS が読む（id のアンカーではない）
            # 区分ページを絞り込んで開く #mk=…&f0=…&w=…・ジャンルのトップの「容量で見る」の #sz=…・2機種を並べて開く #cmp=<区分>~<slug>,…（メーカー別・仕様・幅のページから。recalc.js が読む）も id ではない
            if (frag and target in ids and frag not in ids[target] and target not in JS_HASH_PAGES and frag not in JS_HASHES
                    and not re.match(r"(mk|f\d+|w|d|sz|cmp)=", frag)):
                bad("リンク切れ（アンカーがない）", f"{r} → {target}#{frag}")
        elif not (out / target.split("?")[0]).exists():
            bad("リンク切れ（ファイルがない）", f"{r} → {target}")
    for r, t, u in ld_links:
        if not u.startswith(base + "/"):
            bad(f"{t} の行き先がサイトの外", f"{r} → {u}")
            continue
        target = u[len(base) + 1:]
        target = target + "index.html" if target == "" or target.endswith("/") else target
        if target not in rel:
            bad(f"{t} の行き先のページがない", f"{r} → {target}")
        elif t == "ItemList" and target in noindex:
            bad("ItemList が noindex のページを指す", f"{r} → {target}")
    for kind, m in (("title がほかのページと同じ", titles), ("description がほかのページと同じ", descs)):
        for text, rs in m.items():
            if text and len(rs) > 1:
                bad(kind, " / ".join(rs[:3]) + (f" ほか{len(rs) - 3}" if len(rs) > 3 else ""))
    for u in sitemap:
        r = u[len(base) + 1:] if u.startswith(base + "/") else u
        r = r + "index.html" if r == "" or r.endswith("/") else r
        if r not in rel:
            bad("サイトマップのページがない", u)

    print(f"{len(pages)} ページ、内部リンク {len(links)} 本、サイトマップ {len(sitemap)} 件、noindex {len(noindex)} ページ")
    for k, n in problems.most_common():
        print(f"  {k}: {n}")
        for x in examples.get(k, [])[:5]:
            print(f"    {x}")
    return 1 if any(k.startswith(("リンク切れ", "canonical", "サイトマップ", "noindex なのに")) for k in problems) else 0


if __name__ == "__main__":
    sys.exit(main())
