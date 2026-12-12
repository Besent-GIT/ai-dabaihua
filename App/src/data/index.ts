import { useEffect, useState } from 'react';
import bundled from './issues.json';
import type { Article, Issue } from './types';

import { DATA_URL } from '@/config';

/**
 * 内容从哪来：先显示打包在 App 里的 issues.json（新闻雷达/同步到App.py 生成），
 * 同时去 DATA_URL 取网上的最新内容，取到了就换上，取不到就继续用打包的。
 */
const REMOTE_URL = DATA_URL;

const local = (bundled as Issue[]).slice().sort((a, b) => b.date.localeCompare(a.date));
let cache: Issue[] = local;

export function useIssues() {
  const [issues, setIssues] = useState<Issue[]>(cache);
  const [loading, setLoading] = useState<boolean>(!!REMOTE_URL);

  useEffect(() => {
    if (!REMOTE_URL) return;
    let alive = true;
    fetch(REMOTE_URL)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((data: Issue[]) => {
        if (!alive || !Array.isArray(data) || data.length === 0) return;
        cache = data.slice().sort((a, b) => b.date.localeCompare(a.date));
        setIssues(cache);
      })
      .catch(() => {})
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, []);

  return { issues, loading };
}

export function findArticle(issues: Issue[], id: string): { article: Article; issue: Issue } | null {
  for (const issue of issues) {
    const article = issue.items.find((a) => a.id === id);
    if (article) return { article, issue };
  }
  return null;
}

export function formatDate(d: string): string {
  const [y, m, day] = d.split('-').map(Number);
  return `${y}年${m}月${day}日`;
}

export function formatShortDate(d: string): string {
  const [, m, day] = d.split('-').map(Number);
  return `${m}月${day}日`;
}

export function weekday(d: string): string {
  const [y, m, day] = d.split('-').map(Number);
  return '周' + '日一二三四五六'[new Date(y, m - 1, day).getDay()];
}
