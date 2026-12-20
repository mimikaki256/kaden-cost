"""価格の定期取得の結果を docs/price-report.md に要約する（fetch_prices.py が最後に呼ぶ。APIは使わない）。

最新の回の詳しい表と、過去 KEEP_RUNS 回の推移を1ファイルに残す。前回との比較に使う数字は、
ファイルの末尾のコメント（<!-- data: … -->）に JSON で入れておく。
"""
import datetime as dt
import json
import re
from pathlib import Path

from common import ROOT, class_of, load_history

REPORT = ROOT / "docs" / "price-report.md"
KEEP_RUNS = 30
FRESH_DAYS = 7  # サイトに価格を載せる期間（build_site.py の STALE_DAYS と同じ）
CHANGE_RATE = 0.3  # 前回の価格からこの割合以上動いたら「急変」
CHANGE_MAX = 30  # 急変を並べる最大数
COVER_DROP = 5  # 価格がある機種の割合が、前回からこのポイント以上下がったら知らせる
HIT_DROP = 10  # 最近価格があった機種の取得率が、前回からこのポイント以上下がったら知らせる
HIT_MIN = 20  # 取得率の急落を判定する最低の機種数（少ないと1機種の増減で大きく動くため）
MAKERS_TOP = 10

_DATA = re.compile(r"<!-- data: (\[.*?\]) -->", re.S)


def load_runs(path=REPORT):
    """過去の回の数字（新しい順）。ファイルがない・読めないときは空"""
    path = Path(path)
    m = _DATA.search(path.read_text(encoding="utf-8")) if path.exists() else None
    try:
        return json.loads(m.group(1)) if m else []
    except ValueError:
        return []


def pct(a, b):
    return 100 * a / b if b else None


def show(a, b):
    return f"{a:,}/{b:,}（{pct(a, b):.0f}%）" if b else "—"


def cell(text):
    return re.sub(r"\s+", " ", str(text)).replace("|", "／").replace("<", "＜").replace(">", "＞")


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows]


def count(checks):
    """調べた結果（status … ok／none／error、recent … 調べる前に最近の価格があったか）を数える"""
    recent = [c for c in checks if c["recent"]]
    return {"checked": len(checks), "found": sum(c["status"] == "ok" for c in checks),
            "error": sum(c["status"] == "error" for c in checks),
            "recent": len(recent), "recent_found": sum(c["status"] == "ok" for c in recent)}


def survey(genre, models, checks, today):
    """1ジャンル分の集計。checks は {slug: {"status", "recent"}}"""
    day = dt.date.fromisoformat(today)
    fresh, changes = set(), []
    for m in models:
        hist = load_history(m["slug"], genre.prices_dir)
        if not hist:
            continue
        if (day - dt.date.fromisoformat(hist[-1]["date"])).days <= FRESH_DAYS:
            fresh.add(m["slug"])
        if len(hist) > 1 and hist[-1]["date"] == today and hist[-2]["price"]:
            old, new = hist[-2], hist[-1]
            if abs(new["price"] / old["price"] - 1) >= CHANGE_RATE:
                changes.append({"genre": genre["name"], "model": m["model"], "old": old["price"], "old_date": old["date"],
                                "new": new["price"], "name": new.get("name") or ""})

    def group(ms):
        return dict(count([checks[m["slug"]] for m in ms if m["slug"] in checks]),
                    total=len(ms), fresh=sum(m["slug"] in fresh for m in ms))

    makers = {}
    for m in models:
        makers.setdefault(m.get("maker") or "（不明）", []).append(m)
    makers = sorted(makers.items(), key=lambda x: (-len(x[1]), x[0]))
    maker_rows = [(k, group(ms)) for k, ms in makers[:MAKERS_TOP]]
    rest = [m for _, ms in makers[MAKERS_TOP:] for m in ms]
    if rest:
        maker_rows.append((f"ほか{len(makers) - MAKERS_TOP}社", group(rest)))
    classes = [(c["label"], group([m for m in models if class_of(genre, m) is c])) for c in genre["classes"]]
    return {"id": genre.id, "name": genre["name"], "all": group(models), "classes": classes,
            "makers": maker_rows, "changes": changes}


def find_alerts(surveys, run, prev):
    """前回から取得率が大きく下がったジャンルなど"""
    out = []
    if run["timeout"]:
        out.append("時間の上限に達したため、途中で取得を終えた")
    if run.get("thin"):
        out.append(f"調べる機種が多いため、価格が取れている機種も{'2日おき' if run['thin'] == 3 else '1日おき'}に調べた（調べた機種数が前回より減る）")
    for s in surveys:
        a, b = s["all"], ((prev or {}).get("genres") or {}).get(s["id"])
        if not a["checked"] and a["total"]:
            out.append(f"{s['name']}：1機種も調べていない")
        if not b:
            continue
        now, old = pct(a["fresh"], a["total"]), pct(b["fresh"], b["total"])
        if now is not None and old is not None and old - now >= COVER_DROP:
            out.append(f"{s['name']}：価格がある機種の割合が {old:.0f}% → {now:.0f}%")
        if min(a["recent"], b["recent"]) >= HIT_MIN:
            now, old = pct(a["recent_found"], a["recent"]), pct(b["recent_found"], b["recent"])
            if old - now >= HIT_DROP:
                out.append(f"{s['name']}：最近価格があった機種の取得率が {old:.0f}% → {now:.0f}%")
    return out


def render(surveys, run, runs):
    """runs … 今回を先頭にした過去の回（新しい順）"""
    prev = runs[1] if len(runs) > 1 else None
    total = {k: sum(s["all"][k] for s in surveys) for k in ("checked", "found", "error", "total", "fresh")}
    out = ["# 価格の定期取得の要約", "",
           "`scripts/fetch_prices.py` が定期取得のたびに自動で書き換える（手で編集しない）。", "",
           "- 「今日取れた」：その日に調べた機種のうち、価格が取れた機種。"
           "価格が取れていない機種は週1回だけ調べるため、日によって調べる機種が違う",
           f"- 「価格あり」：全機種のうち、{FRESH_DAYS}日以内の価格がある機種（サイトに価格が載る機種）",
           "- 「最近あった機種」：調べる前の時点で14日以内の価格があった機種。ここが下がったら、照合や API の不調を疑う", "",
           f"## {run['date']}", "",
           f"- 今日取れた：{show(total['found'], total['checked'])}",
           f"- 価格あり：{show(total['fresh'], total['total'])}",
           f"- 所要時間：{run['minutes']}分／429（利用制限）：{run['n429']}回／エラーで調べられなかった機種：{total['error']}",
           "", "### 前回から大きく変わった点", ""]
    out.append(f"前回は {prev['date']}。" if prev else "前回の記録がないため、取得率の比較は次回から。")
    out.append("")
    alerts = find_alerts(surveys, run, prev)
    out += [f"- {cell(x)}" for x in alerts] or ["- 取得率の急落：なし"]
    changes = sorted((c for s in surveys for c in s["changes"]), key=lambda c: -abs(c["new"] / c["old"] - 1))
    out.append(f"- 価格の急変（直前の価格から{CHANGE_RATE:.0%}以上）：{len(changes)}機種"
               + (f"（変化の大きい順に{CHANGE_MAX}機種まで）" if len(changes) > CHANGE_MAX else ""))
    if changes:
        out += [""] + table(["ジャンル", "型番", "直前の価格", "今日", "変化", "今日の商品名"],
                            [[cell(c["genre"]), cell(c["model"]), f"{c['old']:,}円（{c['old_date']}）", f"{c['new']:,}円",
                              f"{c['new'] / c['old'] - 1:+.0%}", cell(c["name"][:60])] for c in changes[:CHANGE_MAX]])

    def row(label, g):
        return [cell(label), show(g["found"], g["checked"]), show(g["recent_found"], g["recent"]), show(g["fresh"], g["total"])]

    head = ["今日取れた", "うち最近あった機種", "価格あり"]
    out += ["", "### ジャンル別", ""] + table(["ジャンル"] + head, [row(s["name"], s["all"]) for s in surveys])
    out += ["", "### 区分別", ""] + table(["ジャンル", "区分"] + head, [[cell(s["name"])] + row(k, g) for s in surveys for k, g in s["classes"]])
    out += ["", f"### メーカー別（収録機種の多い{MAKERS_TOP}社）", ""]
    out += table(["ジャンル", "メーカー"] + head, [[cell(s["name"])] + row(k, g) for s in surveys for k, g in s["makers"]])
    out += ["", f"## 推移（新しい順、{KEEP_RUNS}回分）", ""]

    def line(r):
        g = r["genres"].values()
        return [r["date"], show(sum(x["found"] for x in g), sum(x["checked"] for x in g)),
                show(sum(x["fresh"] for x in g), sum(x["total"] for x in g)), str(r["n429"]), f"{r['minutes']}分"]

    out += table(["日付", "今日取れた", "価格あり", "429", "所要時間"], [line(r) for r in runs])
    out += ["", f"<!-- data: {json.dumps(runs, ensure_ascii=False, separators=(',', ':'))} -->", ""]
    return "\n".join(out)


def write_report(results, today, minutes, n429, timeout=False, path=REPORT, rotated=None, thin=False):
    """results … [(genre, models, checks)]。同じ日に2回動いたら、その日の記録を置き換える。

    rotated … 週1回の当番の機種を、どの日付の分まで調べ終えたか（次の回が続きから調べるために残す）
    thin … 価格が取れている機種も1日おきに調べた回か（fetch_prices.py の MAX_CHECKS）"""
    surveys = [survey(g, ms, checks, today) for g, ms, checks in results]
    run = {"date": today, "minutes": round(minutes), "n429": n429, "timeout": timeout, "rotated": rotated or today,
           "thin": thin, "genres": {s["id"]: s["all"] for s in surveys}}
    runs = ([run] + [r for r in load_runs(path) if r["date"] != today])[:KEEP_RUNS]
    Path(path).write_text(render(surveys, run, runs), encoding="utf-8", newline="\n")
