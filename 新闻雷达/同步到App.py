# -*- coding: utf-8 -*-
"""
把 每日新闻/*/今日5篇.json 合并起来，写到两个地方：
  1. App/src/data/issues.json —— 打包进 App，网上取不到时用它
  2. site/issues.json        —— 发布到网上，App 每次打开来这里取最新内容
用法：python 新闻雷达/同步到App.py
只收录 检查5篇.py 检查通过（已生成 今日5条.md）的日期。网上只放最近 60 天。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
APP_OUT = ROOT / "App" / "src" / "data" / "issues.json"
SITE = ROOT / "site"

issues = []
for day in sorted((ROOT / "每日新闻").iterdir(), reverse=True):
    f = day / "今日5篇.json"
    if not (f.exists() and (day / "今日5条.md").exists()):
        continue
    try:
        issues.append(json.loads(f.read_text(encoding="utf-8")))
    except json.JSONDecodeError as e:
        print(f"跳过 {day.name}：JSON 写错了（{e}）")

APP_OUT.parent.mkdir(parents=True, exist_ok=True)
APP_OUT.write_text(json.dumps(issues, ensure_ascii=False, indent=1), encoding="utf-8")

SITE.mkdir(exist_ok=True)
recent = issues[:60]
(SITE / "issues.json").write_text(json.dumps(recent, ensure_ascii=False), encoding="utf-8")
(SITE / "latest.json").write_text(json.dumps(recent[:1], ensure_ascii=False), encoding="utf-8")
(SITE / "index.html").write_text(
    "<!doctype html><meta charset='utf-8'><title>AI 大白话</title>"
    "<meta http-equiv='refresh' content='0; url=app/'>"
    "<p>正在打开「AI 大白话」……没有自动跳转就点 <a href='app/'>这里</a>。最新一期："
    + (recent[0]["date"] if recent else "暂无") + "。</p>",
    encoding="utf-8")
print(f"已同步 {len(issues)} 天的内容到 App，网上放 {len(recent)} 天。")
