# -*- coding: utf-8 -*-
"""
检查 每日新闻/日期/今日5篇.json 的格式是否符合 App需求/数据格式.md，
检查通过就生成给人看的 今日5条.md。
用法：python 新闻雷达/检查5篇.py [日期，默认今天]
有错误时退出码为 1，并列出所有问题。
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
DAY = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now().strftime("%Y-%m-%d")
FOLDER = ROOT / "每日新闻" / DAY
SRC = FOLDER / "今日5篇.json"

CATS = {"怎么用", "新技术", "入门概念", "行业动态"}
CRED = {"高", "中", "低"}
ACCESS = {"能直接用", "不能直接用", "不涉及"}
FORMS = {"官方", "研究", "媒体", "博主", "GitHub", "论坛", "视频"}


def _helpers(errs):
    def need(obj, key, where, typ=str):
        v = obj.get(key) if isinstance(obj, dict) else None
        if v is None or (typ is str and not str(v).strip()):
            errs.append(f"{where} 缺少 {key}")
            return None
        if not isinstance(v, typ):
            errs.append(f"{where}.{key} 类型不对，应为 {typ.__name__}")
            return None
        return v

    def url_ok(u, where):
        if not isinstance(u, str) or not u.startswith("http"):
            errs.append(f"{where} 链接不对：{u!r}")

    return need, url_ok


def check_item(it, i):
    """检查单条，云端写稿时也会单独调用它。返回 (错误, 提醒)。"""
    errs, warns = [], []
    need, url_ok = _helpers(errs)
    w = f"第 {i} 条"
    for k in ["id", "title", "summary", "why_it_matters", "body", "analogy", "event_date", "try_now"]:
        need(it, k, w)
    if it.get("event_date") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(it["event_date"])):
        errs.append(f"{w} event_date 要写成 2026-12-11 这样：{it['event_date']!r}")
    if not isinstance(it.get("flags", []), list) or not all(isinstance(f, str) for f in it.get("flags", [])):
        errs.append(f"{w} flags 要是一串文字")
    aud = need(it, "audiences", w, list) or []
    if not 2 <= len(aud) <= 4:
        errs.append(f"{w}「对谁有用」要写 2～4 类人，实际 {len(aud)} 类")
    for j, x in enumerate(aud, 1):
        if not isinstance(x, dict) or not str(x.get("who", "")).strip() or not str(x.get("value", "")).strip():
            errs.append(f"{w}「对谁有用」第 {j} 项要有 who 和 value")
            continue
        if x["who"].strip() in {"所有人", "普通人", "普通用户", "大家", "用户"}:
            errs.append(f"{w}「对谁有用」第 {j} 项人群太空泛：{x['who']}，要写具体是哪类人")
        if len(x["who"]) > 18:
            warns.append(f"{w}「对谁有用」第 {j} 项人群写得太长（{len(x['who'])} 字）")
    if len(str(it.get("try_now", ""))) < 15:
        warns.append(f"{w}「现在就能做」太短，要具体到能照做")
    t = it.get("title", "")
    if len(t) > 24:
        warns.append(f"{w} 标题 {len(t)} 字，偏长（建议 20 字内）")
    b = it.get("body", "")
    if b and not (250 <= len(b) <= 900):
        warns.append(f"{w} 正文 {len(b)} 字（建议 300～600）")
    s = it.get("summary", "")
    if s and len(s) > 200:
        warns.append(f"{w} 摘要 {len(s)} 字，偏长")
    if it.get("category") not in CATS:
        errs.append(f"{w} category 应为 {'/'.join(CATS)} 之一")
    if it.get("credibility") not in CRED:
        errs.append(f"{w} credibility 应为 高/中/低")
    elif it["credibility"] == "低":
        errs.append(f"{w} 可信度「低」，不能放进 5 条")
    ca = need(it, "china_access", w, dict) or {}
    if ca and ca.get("status") not in ACCESS:
        errs.append(f"{w} china_access.status 应为 {'/'.join(ACCESS)} 之一")
    if ca.get("status") == "不能直接用" and not ca.get("note"):
        errs.append(f"{w} 不能直接用时要写 note（替代工具，或「暂无合法替代」）")
    og = need(it, "original", w, dict) or {}
    for k in ["title", "url", "source", "form"]:
        need(og, k, w + ".original")
    url_ok(og.get("url"), w + ".original")
    if og.get("form") not in FORMS:
        errs.append(f"{w} original.form 不对：{og.get('form')!r}")
    for j, s2 in enumerate(it.get("sources", []), 1):
        url_ok(s2.get("url"), f"{w}.sources[{j}]")
    ver = need(it, "verification", w, list) or []
    if not ver:
        errs.append(f"{w} 没有核实记录")
    for j, v in enumerate(ver, 1):
        if not isinstance(v, dict) or not isinstance(v.get("sources", []), list):
            errs.append(f"{w}.verification[{j}] 格式不对")
            continue
        if v.get("credibility") not in CRED:
            errs.append(f"{w}.verification[{j}] credibility 应为 高/中/低")
        if len(v.get("sources", [])) < 2 and v.get("credibility") == "高":
            warns.append(f"{w}.verification[{j}] 标了「高」但只有 {len(v.get('sources', []))} 个来源")
    return errs, warns


def check(d):
    errs, warns = [], []
    need, url_ok = _helpers(errs)
    if d.get("date") != DAY:
        errs.append(f"date 应为 {DAY}，实际是 {d.get('date')!r}")
    items = need(d, "items", "根", list) or []
    if len(items) != 5:
        errs.append(f"items 应正好 5 条，实际 {len(items)} 条")
    ranks = [it.get("rank") for it in items]
    if sorted(r for r in ranks if isinstance(r, int)) != list(range(1, len(items) + 1)):
        errs.append(f"rank 应为 1～{len(items)} 不重复，实际 {ranks}")
    forms = set()
    for i, it in enumerate(items, 1):
        e, w = check_item(it, i)
        errs += e
        warns += w
        forms.add((it.get("original") or {}).get("form"))
    if len(forms) < 3:
        errs.append(f"5 条的原文形式只有 {len(forms)} 种（{'、'.join(map(str, forms))}），至少要 3 种")
    for j, x in enumerate(d.get("watchlist", []), 1):
        url_ok(x.get("url"), f"watchlist[{j}]")
    return errs, warns


def render(d):
    y, m, dd = DAY.split("-")
    L = [f"# 【{d.get('headline') or '国外 AI 圈今天 5 件事'}】{y}年{int(m)}月{int(dd)}日",
         "大白话版，每条都标了来源和可信度。", ""]
    for it in sorted(d["items"], key=lambda x: x["rank"]):
        em, ed = it["event_date"][5:7], it["event_date"][8:10]
        L.append(f"## {it['rank']}. {it['title']}（{int(em)}月{int(ed)}日 · {it['category']}）")
        L.append(it["summary"])
        L.append(f"👉 对普通人意味着什么：{it['why_it_matters']}")
        L.append("🎯 对谁有用：")
        for x in it["audiences"]:
            L.append(f"- {x['who']}：{x['value']}")
        L.append(f"✅ 现在就能做：{it['try_now']}")
        ca = it["china_access"]
        L.append(f"🇨🇳 国内能用吗：{ca['status']}" + (f"（{ca['note']}）" if ca.get("note") else ""))
        srcs = [f"{it['original']['source']}（原文）"] + [s["name"] for s in it.get("sources", [])]
        L.append(f"来源：{'、'.join(srcs)}｜可信度：{it['credibility']}")
        if it.get("flags"):
            L.append("⚠️ " + "；".join(it["flags"]))
        L.append(f"原文：{it['original']['url']}")
        L.append("")
        L.append("**详细解读**")
        L.append("")
        L.append(it["body"])
        L.append("")
        L.append("**核实记录**")
        for v in it["verification"]:
            L.append(f"- {v['claim']}（{'、'.join(v['sources'])}｜{v['credibility']}）")
        L.append("")
    L += ["---", "## 今天没选但值得留意的"]
    L += [f"- [{x['title']}]({x['url']})：{x.get('reason', '')}" for x in d.get("watchlist", [])] or ["- 无"]
    L += ["", "## 今天的问题"]
    L += [f"- {x}" for x in d.get("issues", [])] or ["- 无"]
    L += ["", d.get("disclaimer") or "内容由 AI 整理并核实来源，可能有错，以原文为准。", ""]
    (FOLDER / "今日5条.md").write_text("\n".join(L), encoding="utf-8")


def main():
    if not SRC.exists():
        print(f"找不到 {SRC}")
        sys.exit(1)
    try:
        d = json.loads(SRC.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"JSON 写错了：第 {e.lineno} 行第 {e.colno} 列，{e.msg}")
        sys.exit(1)
    errs, warns = check(d)
    for w in warns:
        print("提醒：" + w)
    if errs:
        print(f"有 {len(errs)} 个问题，要改：")
        for e in errs:
            print("  ✗ " + e)
        sys.exit(1)
    render(d)
    print(f"格式没问题。已生成 {FOLDER / '今日5条.md'}")


if __name__ == "__main__":
    main()
