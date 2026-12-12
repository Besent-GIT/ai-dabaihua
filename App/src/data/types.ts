// 和 App需求/数据格式.md 保持一致
export type Credibility = '高' | '中' | '低';
export type Category = '怎么用' | '新技术' | '入门概念' | '行业动态';
export type Form = '官方' | '研究' | '媒体' | '博主' | 'GitHub' | '论坛' | '视频';

export interface SourceLink {
  name: string;
  url: string;
  form: Form;
}

export interface Article {
  id: string;
  rank: number;
  category: Category;
  title: string;
  summary: string;
  why_it_matters: string;
  audiences: { who: string; value: string }[];
  try_now: string;
  body: string;
  analogy: string;
  event_date: string;
  credibility: Credibility;
  china_access: { status: '能直接用' | '不能直接用' | '不涉及'; note?: string };
  original: { title: string; url: string; source: string; form: Form };
  sources: SourceLink[];
  verification: { claim: string; sources: string[]; credibility: Credibility }[];
  flags?: string[];
}

export interface Issue {
  version: number;
  date: string;
  generated_at: string;
  headline: string;
  items: Article[];
  watchlist?: { title: string; url: string; reason: string }[];
  issues?: string[];
  disclaimer?: string;
}
