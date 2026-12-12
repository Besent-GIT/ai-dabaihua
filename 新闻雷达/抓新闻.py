# -*- coding: utf-8 -*-
"""
AI 新闻雷达：从国外靠谱来源抓最近 48 小时的 AI 新闻，打分、去重、排序，
存成 每日新闻/日期/候选.md 和 候选.json。

只用 Python 自带的库，不用装任何东西。
用法：双击 运行.bat，或在命令行里  python 抓新闻.py  [小时数，默认48]
"""
import concurrent.futures as cf
import datetime as dt
import email.utils
import gzip
import html
import json
import math
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HOURS = int(sys.argv[1]) if len(sys.argv) > 1 else 48
NOW = dt.datetime.now(dt.timezone.utc)
SINCE = NOW - dt.timedelta(hours=HOURS)
ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.datetime.now().strftime("%Y-%m-%d")
OUT_DIR = ROOT / "每日新闻" / TODAY
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ai-news-radar/1.0"

# ---------------- 来源清单（想加减来源，改这里） ----------------
# 形式: 官方 / 研究 / 媒体 / 博主 / GitHub / 论坛 / 视频
# ai_only=True 表示这个来源本来就只发 AI 内容，不用再按关键词筛
RSS_SOURCES = [
    # 官方
    ("OpenAI 官方", "官方", "https://openai.com/news/rss.xml", True),
    ("Google AI 官方博客", "官方", "https://blog.google/technology/ai/rss/", True),
    ("Google DeepMind", "官方", "https://deepmind.google/blog/rss.xml", True),
    ("Google Research", "官方", "https://research.google/blog/rss/", False),
    ("Hugging Face 博客", "官方", "https://huggingface.co/blog/feed.xml", True),
    ("Microsoft Research", "官方", "https://www.microsoft.com/en-us/research/feed/", False),
    ("NVIDIA 博客", "官方", "https://blogs.nvidia.com/feed/", False),
    # 媒体
    ("The Verge AI", "媒体", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", True),
    ("TechCrunch AI", "媒体", "https://techcrunch.com/category/artificial-intelligence/feed/", True),
    ("MIT 科技评论 AI", "媒体", "https://www.technologyreview.com/topic/artificial-intelligence/feed", True),
    ("Ars Technica AI", "媒体", "https://arstechnica.com/ai/feed/", True),
    # 博主（一线实践者）
    ("Simon Willison 博客", "博主", "https://simonwillison.net/atom/everything/", False),
    # 论坛：Hacker News 在下面单独抓。Reddit 现在不登录就拒绝程序访问（2026-12 测过），所以不放在这里。
    # 视频（YouTube 频道）
    ("YouTube Two Minute Papers", "视频", "https://www.youtube.com/feeds/videos.xml?channel_id=UCbfYPyITQ-7l4upoX8nvctg", True),
    ("YouTube AI Explained", "视频", "https://www.youtube.com/feeds/videos.xml?channel_id=UCNJ1Ymd5yFuUPtn21xtRbbw", True),
    ("YouTube Yannic Kilcher", "视频", "https://www.youtube.com/feeds/videos.xml?channel_id=UCZHmQk67mSJgfCCTn7xBfew", True),
    ("YouTube Matthew Berman", "视频", "https://www.youtube.com/feeds/videos.xml?channel_id=UCawZsQWqfGSbCI5yjkdVkTA", True),
]

# 每种形式的基础分：第一手的官方、研究分高；论坛只当线索，分低
BASE = {"官方": 26, "研究": 22, "媒体": 16, "博主": 16, "GitHub": 14, "视频": 12, "论坛": 8}

AI_WORDS = re.compile(
    r"\b(AI|A\.I\.|LLMs?|GPT[-\w]*|ChatGPT|Claude|Gemini|Llama|Mistral|Qwen|DeepSeek|OpenAI|Anthropic|"
    r"DeepMind|neural|machine learning|deep learning|agents?|agentic|chatbots?|diffusion|transformers?|"
    r"Copilot|Grok|Sora|Veo|Midjourney|Stable Diffusion|multimodal|reasoning model|inference|fine-?tun\w*|"
    r"RAG|embeddings?|prompt\w*|vibe cod\w*|MCP|Hugging ?Face|Nano Banana|Kimi|GLM)\b",
    re.I,
)
# 普通人能上手的信号：加分
# 2026-12-12 收紧：去掉 new / update / app / feature / available 这类几乎每条都有的词，否则加分没有区分度
USEFUL_WORDS = re.compile(
    r"\b(launch\w*|releas\w*|introduc\w*|now available|rolling out|free|open[- ]source|"
    r"how to|tutorial|guide)\b",
    re.I,
)
# 2026-12-12 新增：像公司宣传、活动、案例合集、公益表态的内容，降权（“官方发的”不等于“值得讲”）
PROMO_WORDS = re.compile(
    r"(Into the Omniverse|customer stor\w*|case stud\w*|\bhow [\w\s-]{1,40} uses?\b|\bat (NeurIPS|ICML|CVPR|re:Invent|CES)\b|"
    r"webinar|\brecap\b|round-?up|this week in|\bweekly\b|investing in|our work with|honou?ring|celebrat\w*|"
    r"\baward\w*|partnership|careers?\b|we.re hiring|year in review)",
    re.I,
)
# 不讲的话题（政治、监管、军事、官司、融资八卦）：降权并打标记
AVOID_WORDS = re.compile(
    r"\b(senate|congress|regulat\w*|lawsuit|sue[sd]?|court|military|pentagon|defense|war|election|"
    r"trump|tariff|export control|china|chinese|funding|raises|valuation|IPO|layoffs?|stock|"
    r"legislat\w*|lawmakers?|politic\w*|lobby\w*|antitrust|govt|government|federal|white house|KYC)\b",
    re.I,
)
# 法案名要区分大小写（比如 TRACE Act），否则会把普通的 act 也算进去
AVOID_CASE = re.compile(r"\b[A-Z][A-Za-z]*[A-Z] Act\b|\b(Bill|Senator|Congressman|Governor)\b|\bHouse (bills?|Republicans|Democrats|committee)\b")


# ---------------- 工具函数 ----------------
def fetch(url, timeout=20):
    """先用 Python 自己下载，失败了重试一次，再改用 Windows 自带的 curl（有的网站只认 curl）。"""
    last = None
    for _ in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if data[:2] == b"\x1f\x8b":  # 有的网站不管要不要都发压缩数据，解压一下
                data = gzip.decompress(data)
            data = data.removeprefix(b"\xef\xbb\xbf")
            if data.lstrip()[:1] in (b"<", b"{", b"["):
                return data
            last = ValueError("返回内容不像网页数据")
        except Exception as e:
            last = e
    try:
        p = subprocess.run(["curl", "-sL", "-m", str(timeout), "-A", "Mozilla/5.0 ai-news-radar", url],
                           capture_output=True, timeout=timeout + 5)
        if p.returncode == 0 and p.stdout.lstrip()[:1] in (b"<", b"{", b"["):
            return p.stdout
    except Exception:
        pass
    raise last


def strip_html(s, n=220):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(re.sub(r"\s+", " ", s)).strip()
    return s[:n] + ("…" if len(s) > n else "")


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d


def norm_url(u):
    p = urllib.parse.urlsplit(u)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.startswith("utm_")]
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip("/"), urllib.parse.urlencode(q), ""))


def item(title, url, date, source, form, summary="", heat=0, heat_label=""):
    return {
        "title": strip_html(title, 200),
        "url": url,
        "date": date.isoformat() if date else "",
        "source": source,
        "form": form,
        "summary": strip_html(summary),
        "heat": heat,
        "heat_label": heat_label,
    }


# ---------------- 各类来源 ----------------
def get_rss(name, form, url, ai_only):
    root = ET.fromstring(fetch(url))
    out = []
    # RSS 2.0
    for it in root.iter("item"):
        t = it.findtext("title") or ""
        link = it.findtext("link") or ""
        d = parse_date(it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date"))
        desc = it.findtext("description") or ""
        out.append((t, link, d, desc))
    # Atom
    A = "{http://www.w3.org/2005/Atom}"
    for e in root.iter(A + "entry"):
        t = e.findtext(A + "title") or ""
        link = ""
        for l in e.findall(A + "link"):
            if l.get("rel", "alternate") == "alternate":
                link = l.get("href", "")
                break
        d = parse_date(e.findtext(A + "published") or e.findtext(A + "updated"))
        desc = e.findtext(A + "summary") or e.findtext(A + "content") or ""
        mg = e.find("{http://search.yahoo.com/mrss/}group")
        if mg is not None:
            desc = mg.findtext("{http://search.yahoo.com/mrss/}description") or desc
        out.append((t, link, d, desc))
    res = []
    for t, link, d, desc in out:
        if not d or d < SINCE:
            continue
        if not ai_only and not AI_WORDS.search(t + " " + desc):
            continue
        res.append(item(t, link.strip(), d, name, form, desc))
    return res


def get_hn():
    ts = int(SINCE.timestamp())
    url = ("https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=500"
           f"&numericFilters=created_at_i>{ts},points>60")
    data = json.loads(fetch(url))
    res = []
    for h in data.get("hits", []):
        t = h.get("title") or ""
        if not AI_WORDS.search(t):
            continue
        link = h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
        d = dt.datetime.fromtimestamp(h["created_at_i"], dt.timezone.utc)
        pts, cm = h.get("points", 0), h.get("num_comments", 0) or 0
        it = item(t, link, d, "Hacker News", "论坛", "", pts, f"HN {pts} 分 · {cm} 评论")
        it["discuss"] = f"https://news.ycombinator.com/item?id={h['objectID']}"
        res.append(it)
    return res


def get_hf_papers():
    data = json.loads(fetch("https://huggingface.co/api/daily_papers?limit=100"))
    res = []
    for p in data:
        paper = p.get("paper", {})
        d = parse_date(p.get("publishedAt") or paper.get("publishedAt"))
        if not d or d < SINCE:
            continue
        up = paper.get("upvotes", 0)
        if up < 10:
            continue
        pid = paper.get("id", "")
        res.append(item(paper.get("title", ""), f"https://huggingface.co/papers/{pid}", d,
                        "Hugging Face 每日论文", "研究", paper.get("summary", ""), up, f"{up} 人点赞"))
    return res


def get_github():
    since = (NOW - dt.timedelta(days=7)).strftime("%Y-%m-%d")
    seen, res = set(), []
    for topic in ["llm", "ai-agents", "generative-ai", "mcp"]:
        q = urllib.parse.quote(f"topic:{topic} created:>{since} stars:>80")
        url = f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=10"
        try:
            data = json.loads(fetch(url))
        except Exception:
            continue
        for r in data.get("items", []):
            if r["full_name"] in seen:
                continue
            seen.add(r["full_name"])
            d = parse_date(r.get("created_at"))
            st = r.get("stargazers_count", 0)
            res.append(item(r["full_name"], r["html_url"], d, "GitHub 新项目", "GitHub",
                            r.get("description") or "", st, f"{st} 星（7 天内新建）"))
    return res


# ---------------- 打分、去重 ----------------
def words(t):
    return set(w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2)


def score(it):
    s = BASE.get(it["form"], 10)
    h = it["heat"]
    if it["form"] == "论坛":
        s += min(18, 4 * math.log2(1 + h / 10)) if h else 0  # 2026-12-12：论坛只当线索，热度加分上限从 25 降到 18
    elif it["form"] == "研究":
        s += min(20, 4 * math.log2(1 + h / 5))
    elif it["form"] == "GitHub":
        s += min(20, 3 * math.log2(1 + h / 50))
    text = it["title"] + " " + it["summary"]
    if USEFUL_WORDS.search(it["title"]):
        s += 6
    it["flags"] = []
    if it.get("used"):
        s -= 40
        it["flags"].append(f"{it['used']} 已经写进过「今日 5 条」")
    elif it.get("seen"):
        s -= 12
        it["flags"].append(f"{it['seen']} 已出现在候选里")
    if PROMO_WORDS.search(it["title"]):
        s -= 12
        it["flags"].append("像公司宣传/活动/案例合集，一般不选")
    if AVOID_WORDS.search(text) or AVOID_CASE.search(text):
        s -= 15
        it["flags"].append("敏感话题（政治/监管/官司/融资），一般不做")
    if re.search(r"\b(Anthropic|Claude)\b", text, re.I):
        it["flags"].append("涉及 Claude/Anthropic，注意别偏心")
    # 越新越好：48 小时内线性加分
    if it["date"]:
        age_h = (NOW - dt.datetime.fromisoformat(it["date"])).total_seconds() / 3600
        s += max(0, 8 * (1 - age_h / HOURS))
    # 多个来源都提到 = 更可信、更重要。2026-12-12 改：只数“不同的”其他来源，每家 +10，最多 +30；
    # 官方发布 + 有独立的媒体或研究来源也报了，再 +5（第一手 + 独立印证）
    others = {a["source"] for a in it.get("also", []) if a.get("source") != it["source"]}
    s += min(30, 10 * len(others))
    if others:
        it["flags"].append(f"{len(others)} 家其他来源也报了")
    forms = {it["form"]} | {a.get("form", "") for a in it.get("also", [])}
    if "官方" in forms and (forms & {"媒体", "研究"}):
        s += 5
    return round(s, 1)


def dedupe(items):
    merged = []
    for it in sorted(items, key=lambda x: BASE.get(x["form"], 0), reverse=True):
        nu, w = norm_url(it["url"]), words(it["title"])
        hit = None
        for m in merged:
            if norm_url(m["url"]) == nu:
                hit = m
                break
            mw = words(m["title"])
            if w and mw and len(w & mw) / len(w | mw) >= 0.5:
                hit = m
                break
        if hit:
            hit.setdefault("also", []).append({"source": it["source"], "form": it["form"], "url": it["url"], "heat": it["heat_label"]})
            if it["heat"] > hit["heat"] and it["form"] == hit["form"]:
                hit["heat"], hit["heat_label"] = it["heat"], it["heat_label"]
            if it.get("discuss"):
                hit["discuss"] = it["discuss"]
        else:
            merged.append(it)
    return merged


def load_history():
    """读以前几天的结果：seen = 前 3 天推荐过的链接；used = 以前写进「今日 5 条」的链接。"""
    seen, used = {}, {}
    base = ROOT / "每日新闻"
    if not base.exists():
        return seen, used
    days = sorted([p for p in base.iterdir() if p.is_dir() and p.name < TODAY], reverse=True)
    for p in days[:3]:
        try:
            data = json.loads((p / "候选.json").read_text(encoding="utf-8"))
            for it in data.get("推荐", []):
                seen.setdefault(norm_url(it["url"]), p.name)
        except Exception:
            pass
    for p in days[:30]:
        f = p / "今日5条.md"
        if f.exists():
            for u in re.findall(r"https?://[^\s)\]>|]+", f.read_text(encoding="utf-8")):
                used.setdefault(norm_url(u.rstrip("。，,.")), p.name)
    return seen, used


# ---------------- 主流程 ----------------
def main():
    jobs = {f"{n}": (get_rss, (n, f, u, a)) for n, f, u, a in RSS_SOURCES}
    jobs["Hacker News"] = (get_hn, ())
    jobs["Hugging Face 每日论文"] = (get_hf_papers, ())
    jobs["GitHub 新项目"] = (get_github, ())

    all_items, report = [], []
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fn, *args): name for name, (fn, args) in jobs.items()}
        for f in cf.as_completed(futs):
            name = futs[f]
            try:
                got = f.result()
                all_items += got
                report.append((name, "成功", len(got)))
            except Exception as e:
                report.append((name, f"失败：{type(e).__name__} {str(e)[:60]}", 0))

    items = dedupe(all_items)
    seen, used = load_history()
    for it in items:
        urls = [norm_url(it["url"])] + [norm_url(a["url"]) for a in it.get("also", [])]
        it["used"] = next((used[u] for u in urls if u in used), "")
        it["seen"] = next((seen[u] for u in urls if u in seen), "")
        it["score"] = score(it)
    items.sort(key=lambda x: x["score"], reverse=True)

    # 推荐区：前 15 条，同一个来源最多 3 条、同一种形式最多 5 条，保证形式多样
    picks, per_src, per_form = [], {}, {}
    for it in items:
        if it["used"] or any(f.startswith("敏感") for f in it["flags"]):
            continue
        if per_src.get(it["source"], 0) >= 3 or per_form.get(it["form"], 0) >= 5:
            continue
        per_src[it["source"]] = per_src.get(it["source"], 0) + 1
        per_form[it["form"]] = per_form.get(it["form"], 0) + 1
        picks.append(it)
        if len(picks) == 15:
            break
    pick_ids = {id(x) for x in picks}
    rest = [x for x in items if id(x) not in pick_ids][:60]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "候选.json").write_text(
        json.dumps({"生成时间": NOW.isoformat(), "时间范围小时": HOURS, "推荐": picks, "其余": rest,
                    "来源情况": report}, ensure_ascii=False, indent=2), encoding="utf-8")

    def row(i, it):
        date = it["date"][:16].replace("T", " ") if it["date"] else "?"
        also = "；".join(f"[{a['source']}]({a['url']})" for a in it.get("also", []))
        extra = f"<br>也报道了：{also}" if also else ""
        disc = f" · [讨论]({it['discuss']})" if it.get("discuss") else ""
        flags = ("<br>⚠️ " + "；".join(it["flags"])) if it["flags"] else ""
        summ = it["summary"].replace("|", "/")
        return (f"| {i} | [{it['title'].replace('|', '/')}]({it['url']}){disc} | {it['source']} | {it['form']} | "
                f"{date} UTC | {it['heat_label'] or '-'} | {it['score']} | {summ}{extra}{flags} |")

    forms = sorted({x["form"] for x in picks})
    lines = [
        f"# {TODAY} AI 新闻候选（最近 {HOURS} 小时，程序自动抓取）",
        "",
        "> 这是机器初筛，还没人核实。分数只看：来源是不是第一手、热度、新不新、几家都报了没有。",
        "> 论坛和 X 的内容只是线索，要找到官网或论文再用。",
        "",
        f"共抓到 {len(all_items)} 条，去重后 {len(items)} 条。推荐区形式：{'、'.join(forms)}。",
        "",
        "## 推荐（前 15 条，每个来源最多 3 条，已去掉敏感话题）",
        "",
        "| # | 标题 | 来源 | 形式 | 时间 | 热度 | 分数 | 摘要 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    lines += [row(i, it) for i, it in enumerate(picks, 1)]
    lines += ["", "## 其余候选", "", "| # | 标题 | 来源 | 形式 | 时间 | 热度 | 分数 | 摘要 |",
              "|---|---|---|---|---|---|---|---|"]
    lines += [row(i, it) for i, it in enumerate(rest, 1)]
    lines += ["", "## 各来源抓取情况", ""]
    lines += [f"- {n}：{s}，{c} 条" for n, s, c in sorted(report)]
    (OUT_DIR / "候选.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    ok = sum(1 for _, s, _ in report if s == "成功")
    print(f"完成：{ok}/{len(report)} 个来源成功，去重后 {len(items)} 条。")
    for n, s, c in sorted(report):
        if s != "成功":
            print(f"  {n}：{s}")
    print(f"结果在：{OUT_DIR / '候选.md'}")


if __name__ == "__main__":
    main()
