"""なくなった機種ページの行き先の一覧 data/moved.json を作る（API不使用。手元の git の履歴を読むだけ）。

色違い・左右の開き違いを1機種にまとめると、もとの型番の機種ページが 404 になり、検索に出ていたページが消える
（2026-12-24 に約110ページ。2026-12-28 のサーチコンソールの数字で気づいた）。
models.csv の過去の版にあって今はない型番のうち、今の機種の variants（色違いなど）に入っているものだけを書く。
build_site.py が、ここに書いた古いURLに、今の機種ページへ送るだけのページを置く。
機種をまとめたとき・型番を直したときに実行してコミットする。前に書いた行き先は残す：
  python scripts/make_moved.py
"""
import csv
import io
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import list_genres, slugify  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "moved.json"
SINCE = "2026-12-14"  # サイトを公開した日


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")


def rows_of(text):
    return [r for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))) if r.get("model")]


def main():
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    out = {}
    for g in list_genres():
        now = rows_of(g.models_csv.read_text(encoding="utf-8-sig"))
        slugs = {slugify(r["model"]) for r in now}
        to = {}
        for r in now:
            for v in (r.get("variants") or "").split():
                # 「RCU105BL1JP(E)」は、前は「RCU105BL1JP」で載っていたことがある
                for s in {slugify(v), slugify(v.split("(")[0])}:
                    to.setdefault(s, slugify(r["model"]))
        rel = g.models_csv.resolve().relative_to(ROOT).as_posix()
        revs = git("log", f"--since={SINCE}", "--format=%h", "--", rel).split()
        with ThreadPoolExecutor(6) as ex:
            texts = ex.map(lambda h: git("show", f"{h}:{rel}"), revs)
            gone = {slugify(r["model"]) for t in texts for r in rows_of(t)} - slugs
        moved = {s: t for s, t in old.get(g.id, {}).items() if s not in slugs}
        moved.update({s: to[s] for s in gone if s in to})
        # variants に残っていない色違い（末尾の英字2文字の色コードだけが違う）
        moved.update({s: s[:-2] for s in gone if s not in to and s[-2:].isalpha() and s[:-2] in slugs})
        # 行き先の機種も後でまとめられていたら、その先へ
        moved = {s: to.get(t, t) if t not in slugs else t for s, t in moved.items()}
        moved = {s: t for s, t in sorted(moved.items()) if t in slugs}
        if moved:
            out[g.id] = moved
        rest = sorted(gone - set(moved))
        print(f"{g.id}: 行き先あり {len(moved)}" + (f"、行き先なし {rest}" if rest else ""))
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
