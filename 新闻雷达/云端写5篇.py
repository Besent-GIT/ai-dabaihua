# -*- coding: utf-8 -*-
"""
云端自动写「今日 5 篇」：读 候选.json → AI 挑选 → 程序打开原文 → AI 按原文写大白话
→ 检查5篇.py 把关（不过就让 AI 改，再不过就换一条）→ 存 今日5篇.json。

只用 Python 自带的库。AI 接口用 OpenAI 通用格式，默认 DeepSeek，也能换成别家（改环境变量）。

环境变量：
  LLM_API_KEY      必填，AI 接口的密钥（放在 GitHub 的 Secrets 里，不要写进文件）
  LLM_BASE_URL     默认 https://api.deepseek.com
  LLM_MODEL_PICK   挑选用的模型，默认 deepseek-flash（便宜）
  LLM_MODEL_WRITE  写稿用的模型，默认 deepseek-v4-pro（写得更好）
  LLM_MOCK=1       不调 AI，用假数据跑通整个流程（测试用）

用法：python 新闻雷达/云端写5篇.py [日期，默认今天]
"""
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DAY = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now().strftime("%Y-%m-%d")
FOLDER = ROOT / "每日新闻" / DAY
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ai-news-radar/1.0"

API_KEY = os.environ.get("LLM_API_KEY", "")
BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.deepseek.com").rstrip("/")
MODEL_PICK = os.environ.get("LLM_MODEL_PICK", "deepseek-flash")
MODEL_WRITE = os.environ.get("LLM_MODEL_WRITE", "deepseek-v4-pro")
MOCK = os.environ.get("LLM_MOCK") == "1"

# 借用 检查5篇.py 里的单条检查（文件名是中文，用这种方式导入）
import importlib.util
_spec = importlib.util.spec_from_file_location("check5", HERE / "检查5篇.py")
CHECK = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CHECK)

FORMS = ["官方", "研究", "媒体", "博主", "GitHub", "论坛", "视频"]

RULES = """你是「AI 大白话」的编辑。读者：想学 AI 但不知道从哪下手的普通人、看不到国外资料的中国人。不是程序员，也不是完全不关心 AI 的老人。
写作规矩：
- 简体中文大白话，短句。术语第一次出现先用大白话解释。不夸张、不吓人、不奉承。
- 只写给你的原文材料里有的事实。材料里没有的数字、日期、说法，一律不写。查不到就写「官方没写」或「查不到」。
- 不讲政治、外交、军事、监管争议、官司、融资八卦。
- 不教翻墙，不推荐翻墙软件、代充、买号、来路不明的中转接口。
- 必须讲清落地价值：这件事对普通人意味着什么；对哪 2～3 类具体人群（不能写「所有人」「普通用户」）各有什么用（省什么事、多什么能力、要防什么）；国内读者现在就能做的一件事。
- 「现在就能做」只能推荐国内能合法使用、而且你确定存在的工具（如通义千问、DeepSeek、Kimi、豆包、通义听悟、飞书妙记、百度识图等）；不确定就写一个不依赖具体工具的做法。没亲手试过的步骤写「（未试过）」。能直接复制的一句话用「」括起来。
- 「现在就能做」必须和这条新闻直接相关，而且那个工具真能做到这件事。不要为了凑数，让聊天 AI 去做它做不到、或材料里没说它能做的事（比如让聊天 AI 鉴定图片真假、判断视频是不是 AI 做的）。实在没有对口的工具，就写一个跟这条新闻有关、不依赖工具的动作（比如「看原文里的哪一段」「下次刷到时先查查出处」）。
- 写清「但是」：材料里提到的局限、争议、要注意的地方，要写进正文；只有公司自己说的成绩，要写明「是公司自己说的」。
- 国外服务在国内一般不能直接用，要写清楚，并给国内能合法使用的替代；没有就写「暂无确认的国内替代」。
- 不翻译整篇原文，不大段引用原文，用自己的话重新讲。"""


# ---------------- 工具 ----------------
def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
        ctype = r.headers.get("Content-Type", "")
    if data[:2] == b"\x1f\x8b":
        import gzip
        data = gzip.decompress(data)
    return data, ctype


def page_text(url, limit=12000):
    """打开网页取正文文字。GitHub 项目改读 README，X 等要登录的网站会失败（本来就只当线索）。"""
    m = re.match(r"https://github\.com/([^/]+)/([^/#?]+)/?$", url)
    if m:
        data, _ = fetch(f"https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}/HEAD/README.md")
        return data.decode("utf-8", "replace")[:limit]
    data, ctype = fetch(url)
    if "pdf" in ctype.lower():
        raise ValueError("PDF 暂不支持")
    s = data.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|header)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<!--.*?-->", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</h\d>|</li>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s).strip()
    return s[:limit]


def llm(model, system, user, max_tokens=12000):
    """调 AI，要求返回 JSON。空回复或不是 JSON 就重试，最多 3 次。"""
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
        "max_tokens": max_tokens,
    }).encode("utf-8")
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                BASE_URL + "/chat/completions", data=body, method="POST",
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                resp = json.loads(r.read())
            choice = resp["choices"][0]
            content = (choice["message"].get("content") or "").strip()
            if not content:
                # finish_reason=length 多半是模型「思考」用光了 max_tokens
                raise ValueError(f"AI 返回了空内容（finish_reason={choice.get('finish_reason')}）")
            return json.loads(content)
        except Exception as e:
            last = e
            print(f"  AI 调用失败（第 {attempt + 1} 次）：{type(e).__name__} {str(e)[:120]}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"AI 连续 3 次失败：{last}")


# ---------------- 第一步：挑选 ----------------
def load_candidates():
    data = json.loads((FOLDER / "候选.json").read_text(encoding="utf-8"))
    pool = []
    for it in data.get("推荐", []) + data.get("其余", []):
        flags = it.get("flags", [])
        if it.get("used") or any(f.startswith("敏感") for f in flags):
            continue
        pool.append(it)
    return pool[:40]


def pick(pool):
    lines = []
    for i, it in enumerate(pool):
        n_also = len({a.get("source") for a in it.get("also", []) if a.get("source") != it["source"]})
        lines.append(f"[{i}] {it['title']} | 来源：{it['source']}（{it['form']}）| 热度：{it.get('heat_label') or '-'}"
                     f" | 其他来源也报了：{n_also} 家 | 摘要：{it.get('summary', '')[:160]}")
    user = (
        "下面是程序今天抓到的国外 AI 内容候选。请挑出 8 条，按推荐程度排序（前 5 条是正式入选，后 3 条备用）。\n"
        "挑选标准：第一手（官方/本人发布）、有数据或演示能验证、有新东西、对普通人有影响；只有热度高不算。"
        "优先普通人能用上的新工具新功能、能学会的用法、讲得清的新技术。必须能写出具体人群和落地价值，写不出的不选。"
        "前 5 条里来源形式至少 3 种，不要都来自同一家公司。别只挑 Claude 或 Anthropic 的新闻。"
        "只出现在 X（twitter.com）上的帖子不要选。"
        "GitHub 上个人刚建的小项目、看不出是谁做的项目不要选，只选知名团队或公司发布、或星数很高且有明确用途的项目。\n"
        "【2026-12-12 提高的标准】\n"
        "1. 每条先想清楚「读者看完能带走的一句话」：要具体、跟读者有关，不能只是复述新闻。写不出来的不选。\n"
        "2. 「官方发的」不等于「值得讲」：公司的客户案例、开发者案例展示、活动参会、公益表态、投资捐款、招聘、产品合集，一律不选。\n"
        "3. 有「但是」可讲的优先：有局限、有争议、有需要提醒读者注意的地方，这样的新闻才讲得出意义。\n"
        "4. 其他来源也报了的优先；只有一个人在论坛讲个人经历、没有官方或媒体核实的，不选。\n"
        "5. 宁缺毋滥：够格的不够 8 条就少选，不要用凑数的补齐。\n\n"
        + "\n".join(lines)
        + '\n\n用 json 回答，格式：{"picks":[{"index":0,"category":"怎么用|新技术|入门概念|行业动态","reason":"带走的一句话：……；对谁有用：……；但是：……"}]}'
    )
    if MOCK:
        return {"picks": [{"index": i, "category": "新技术", "reason": "测试"} for i in range(min(8, len(pool)))]}
    # 2026-12-13：4000 不够，挑选标准加严后模型思考变长，回答被截成空内容
    return llm(MODEL_PICK, RULES, user, max_tokens=16000)


# ---------------- 第二步：写一篇 ----------------
EXAMPLE = {
    "category": "新技术",
    "title": "大白话标题，20 字以内",
    "summary": "三句话以内说清是什么，80～150 字",
    "why_it_matters": "这件事对普通人意味着什么，一句话",
    "audiences": [{"who": "经常开会的上班族", "value": "能得到的落地价值，一两句"},
                  {"who": "做视频的自媒体", "value": "……"}],
    "try_now": "国内读者现在就能做的一件事，具体到能照做；能复制的话放进「」",
    "body": "300～600 字的详细解读。段落之间空一行。术语先解释，有一个生活里的比方。",
    "analogy": "生活里的比方，一句话",
    "event_date": "YYYY-MM-DD（材料里写的发布日期）",
    "credibility": "高|中|低",
    "china_access": {"status": "能直接用|不能直接用|不涉及", "note": "说明；不能直接用时写国内替代"},
    "used_sources": [0, 1],
    "verification": [{"claim": "关键事实", "sources": [0, 1], "credibility": "高|中|低"}],
    "flags": [],
}


def write_one(cand, texts, category_hint, fix_errors=None, previous=None):
    """texts: [(名称, 形式, 链接, 正文)]，第 0 个是原文。"""
    mats = []
    for i, (name, form, url, txt) in enumerate(texts):
        mats.append(f"=== 材料 [{i}]：{name}（{form}）{url} ===\n{txt}")
    user = (
        f"今天是 {DAY}。请根据下面的原文材料，写一篇「今日 5 篇」的稿子。建议分类：{category_hint}。\n"
        "可信度规则：关键事实有两份不同材料对得上 → 高；只有一方（比如只有官方自己说）→ 中；核实不了 → 低。"
        "verification 里的 sources 填材料编号；整篇 credibility 取最重要事实的可信度。"
        "如果涉及 Claude 或 Anthropic，在 flags 里写「涉及 Claude/Anthropic，可能有偏心」。\n\n"
        + "\n\n".join(mats)
        + "\n\n用 json 回答，字段和格式照这个例子：\n" + json.dumps(EXAMPLE, ensure_ascii=False, indent=1)
    )
    if fix_errors:
        user += ("\n\n你上一次写的稿子没通过检查，问题如下，请改好后重新输出完整 json：\n- " + "\n- ".join(fix_errors)
                 + "\n上一次的稿子：\n" + json.dumps(previous, ensure_ascii=False))
    if MOCK:
        art = mock_article(cand, texts, category_hint)
        if os.environ.get("LLM_MOCK_BAD") == "1" and not fix_errors:
            art["audiences"] = [{"who": "所有人", "value": "测试：故意写错，看程序会不会让 AI 改"}]
        return art
    return llm(MODEL_WRITE, RULES, user)


def mock_article(cand, texts, cat):
    t = cand["title"][:18]
    return {
        "category": cat if cat in ("怎么用", "新技术", "入门概念", "行业动态") else "新技术",
        "title": f"测试：{t}",
        "summary": "这是测试流程用的假摘要，用来确认程序从挑选、打开原文、写稿、检查到保存都能跑通。" * 2,
        "why_it_matters": "测试用的一句话。",
        "audiences": [{"who": "测试人群一", "value": "测试价值。"}, {"who": "测试人群二", "value": "测试价值。"}],
        "try_now": "测试：打开浏览器，随便看看这条新闻的原文链接。",
        "body": ("这是测试正文，不是真的解读。" * 10 + "\n\n") * 3,
        "analogy": "测试比方。",
        "event_date": DAY,
        "credibility": "中",
        "china_access": {"status": "不涉及", "note": "测试"},
        "used_sources": list(range(len(texts))),
        "verification": [{"claim": "测试事实", "sources": [0], "credibility": "中"}],
        "flags": ["测试数据，不是真内容"],
    }


def materials(cand):
    """打开原文 + 其他报道。原文打不开就放弃这条。"""
    texts, problems = [], []
    links = [(cand["source"], cand["form"], cand["url"])]
    for a in cand.get("also", [])[:3]:
        links.append((a["source"], "媒体" if a["source"] not in ("Hacker News",) else "论坛", a["url"]))
    seen = set()
    for name, form, url in links:
        if url in seen:
            continue
        seen.add(url)
        try:
            txt = page_text(url)
            if len(txt) < 300:
                raise ValueError("正文太短")
            texts.append((name, form, url, txt))
        except Exception as e:
            problems.append(f"{name} {url} 打不开：{type(e).__name__}")
            if not texts:  # 原文都打不开
                return None, problems
    return texts, problems


def to_item(art, cand, texts, rank):
    """把 AI 写的稿子变成标准格式。链接一律用程序抓到的，不用 AI 写的，防止编造。"""
    used = [i for i in art.get("used_sources", []) if isinstance(i, int) and 0 <= i < len(texts)]
    name = lambda i: texts[i][0] if isinstance(i, int) and 0 <= i < len(texts) else str(i)
    ver = []
    for v in art.get("verification", []):
        if not isinstance(v, dict):
            continue
        srcs = v.get("sources", [])
        srcs = srcs if isinstance(srcs, list) else [srcs]
        ver.append({"claim": str(v.get("claim", "")), "sources": [name(i) for i in srcs],
                    "credibility": v.get("credibility", "中")})
    form0 = cand["form"] if cand["form"] in FORMS else "媒体"
    return {
        "id": f"{DAY}-{rank}",
        "rank": rank,
        "category": art.get("category", "新技术"),
        "title": art.get("title", ""),
        "summary": art.get("summary", ""),
        "why_it_matters": art.get("why_it_matters", ""),
        "audiences": art.get("audiences", []),
        "try_now": art.get("try_now", ""),
        "body": art.get("body", ""),
        "analogy": art.get("analogy", ""),
        "event_date": _date(art.get("event_date")) or _date(cand.get("date", "")) or DAY,
        "credibility": art.get("credibility", "中"),
        "china_access": art.get("china_access", {"status": "不涉及"}),
        "original": {"title": cand["title"], "url": cand["url"], "source": cand["source"], "form": form0},
        "sources": [{"name": texts[i][0], "url": texts[i][2], "form": texts[i][1] if texts[i][1] in FORMS else "媒体"}
                    for i in used if i != 0],
        "verification": ver,
        "flags": [str(f) for f in art.get("flags", [])] if isinstance(art.get("flags"), list) else [],
    }


def _date(v):
    """只认 YYYY-MM-DD，AI 写成别的样子就不用。"""
    m = re.match(r"\d{4}-\d{2}-\d{2}", str(v or ""))
    return m.group(0) if m else ""


# ---------------- 检查 ----------------
def run_checker():
    p = subprocess.run([sys.executable, str(HERE / "检查5篇.py"), DAY], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    errs = [l.strip()[2:] for l in p.stdout.splitlines() if l.strip().startswith("✗")]
    return p.returncode == 0, errs, p.stdout + (("\n检查程序报错：\n" + p.stderr) if p.stderr.strip() else "")


def save(items, watch, issues):
    d = {
        "version": 1, "date": DAY,
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "headline": "国外 AI 圈今天 5 件事",
        "items": items, "watchlist": watch, "issues": issues,
        "disclaimer": "内容由 AI 整理并核实来源，可能有错，以原文为准。",
    }
    (FOLDER / "今日5篇.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------- 主流程 ----------------
def main():
    if not MOCK and not API_KEY:
        print("没有设置 LLM_API_KEY，停止。")
        sys.exit(1)
    pool = load_candidates()
    print(f"候选 {len(pool)} 条，开始挑选……")
    picks = [p for p in pick(pool).get("picks", []) if isinstance(p.get("index"), int) and 0 <= p["index"] < len(pool)]
    queue = [(pool[p["index"]], p.get("category", "新技术"), p.get("reason", "")) for p in picks]
    # 备用：挑选之外的高分候选也排在后面，防止都打不开
    chosen_urls = {c["url"] for c, _, _ in queue}
    # 2026-12-12：备用里去掉被标成「像公司宣传/活动/案例合集」的，宁可少也不拿宣传稿凑数
    queue += [(c, "新技术", "备用") for c in pool if c["url"] not in chosen_urls
              and not any(f.startswith("像公司宣传") for f in c.get("flags", []))][:6]

    items, issues, skipped = [], [], []
    for cand, cat, reason in queue:
        if len(items) == 5:
            skipped.append((cand, reason))
            continue
        # 保证形式多样：前 4 条凑不齐 3 种时，第 5 条优先换形式
        forms = {i["original"]["form"] for i in items}
        if len(items) == 4 and len(forms) < 2 and cand["form"] in forms:
            skipped.append((cand, reason))
            continue
        if len(items) >= 3 and len(forms) < 3 and cand["form"] in forms and 5 - len(items) <= 3 - len(forms):
            skipped.append((cand, reason))
            continue
        print(f"写第 {len(items) + 1} 篇：{cand['title'][:50]}")
        texts, probs = materials(cand)
        issues += probs
        if not texts:
            print("  原文打不开，换下一条")
            continue
        try:
            art = write_one(cand, texts, cat)
        except Exception as e:
            issues.append(f"写稿失败：{cand['title'][:40]}（{e}）")
            continue
        rank = len(items) + 1
        item = to_item(art, cand, texts, rank)
        mine, _ = CHECK.check_item(item, rank)
        if mine:
            print(f"  没通过检查，让 AI 改：{mine}")
            try:
                art = write_one(cand, texts, cat, fix_errors=mine, previous=art)
                item = to_item(art, cand, texts, rank)
                mine, _ = CHECK.check_item(item, rank)
            except Exception as e:
                mine = [str(e)]
            if mine:
                issues.append(f"「{cand['title'][:40]}」改了还没通过检查，已换掉：{'；'.join(mine)[:150]}")
                continue
        if item["credibility"] == "低":
            issues.append(f"「{cand['title'][:40]}」可信度低，已换掉")
            continue
        items.append(item)

    watch = [{"title": c["title"], "url": c["url"], "reason": r or "备选"} for c, r in skipped[:3]]
    issues.append("这份内容由云端程序自动生成，没有人工复核；没有查看 X、Reddit 等要登录的网站")
    save(items, watch, issues)
    ok, errs, out = run_checker()
    print(out)
    if not ok:
        print(f"最终没凑齐合格的 5 篇（现在 {len(items)} 篇），今天不发布。")
        sys.exit(1)
    print("今日 5 篇完成。")


if __name__ == "__main__":
    main()
