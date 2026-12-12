import type { Category, Credibility } from './data/types';

export const C = {
  bg: '#F4F5F7',
  card: '#FFFFFF',
  text: '#16181D',
  sub: '#5B6170',
  faint: '#9AA0AC',
  line: '#E6E8EC',
  accent: '#2F5BEA',
  accentSoft: '#EAF0FF',
  warn: '#B45309',
  warnSoft: '#FFF5E6',
};

export const credColor: Record<Credibility, { fg: string; bg: string }> = {
  高: { fg: '#11795A', bg: '#E5F6EF' },
  中: { fg: '#A15C07', bg: '#FFF3DD' },
  低: { fg: '#B42318', bg: '#FDECEA' },
};

export const catColor: Record<Category, { fg: string; bg: string }> = {
  怎么用: { fg: '#2F5BEA', bg: '#EAF0FF' },
  新技术: { fg: '#6D3FD6', bg: '#F1EBFF' },
  入门概念: { fg: '#0E7C86', bg: '#E3F5F6' },
  行业动态: { fg: '#5B6170', bg: '#EEF0F3' },
};

export const maxWidth = 720; // 在电脑浏览器里预览时，内容不要拉得太宽
