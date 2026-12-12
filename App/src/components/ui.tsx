import { Link } from 'expo-router';
import type { ReactNode } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { Article, Category, Credibility } from '@/data/types';
import { C, catColor, credColor, maxWidth } from '@/theme';

/** 页面外壳：浅灰底、居中、限制最大宽度、留出刘海和底部安全区 */
export function Screen({ children, top = true }: { children: ReactNode; top?: boolean }) {
  const insets = useSafeAreaInsets();
  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: C.bg }}
      contentContainerStyle={{
        paddingTop: top ? insets.top + 12 : 12,
        paddingBottom: insets.bottom + 32,
        paddingHorizontal: 16,
        width: '100%',
        maxWidth,
        alignSelf: 'center',
      }}
    >
      {children}
    </ScrollView>
  );
}

export function Chip({ label, fg, bg }: { label: string; fg: string; bg: string }) {
  return (
    <View style={[s.chip, { backgroundColor: bg }]}>
      <Text style={[s.chipText, { color: fg }]}>{label}</Text>
    </View>
  );
}

export const CategoryChip = ({ c }: { c: Category }) => <Chip label={c} {...catColor[c]} />;
export const CredChip = ({ c }: { c: Credibility }) => <Chip label={`可信度 ${c}`} {...credColor[c]} />;

/** 首页的一张新闻卡片 */
export function ArticleCard({ a }: { a: Article }) {
  return (
    <Link href={{ pathname: '/article/[id]', params: { id: a.id } }} asChild>
      <Pressable style={s.card}>
        <View style={s.cardTop}>
          <Text style={s.rank}>{a.rank}</Text>
          <CategoryChip c={a.category} />
          <CredChip c={a.credibility} />
        </View>
        <Text style={s.cardTitle}>{a.title}</Text>
        <View style={s.why}>
          <Text style={s.whyLabel}>对你意味着什么</Text>
          <Text style={s.whyText}>{a.why_it_matters}</Text>
        </View>
        <Text style={s.forLabel}>对谁有用</Text>
        <View style={s.forRow}>
          {a.audiences.map((x) => (
            <View key={x.who} style={s.forChip}>
              <Text style={s.forChipText}>{x.who}</Text>
            </View>
          ))}
        </View>
        <View style={s.cardFoot}>
          <Text style={s.foot} numberOfLines={1}>
            {a.original.source} · 国内{a.china_access.status === '不涉及' ? '：不涉及' : a.china_access.status}
          </Text>
          <Text style={s.more}>看详细 ›</Text>
        </View>
      </Pressable>
    </Link>
  );
}

export function SectionTitle({ children }: { children: ReactNode }) {
  return <Text style={s.section}>{children}</Text>;
}

export const s = StyleSheet.create({
  chip: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 6 },
  chipText: { fontSize: 12, fontWeight: '600' },
  card: {
    backgroundColor: C.card,
    borderRadius: 16,
    padding: 16,
    marginBottom: 14,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: C.line,
  },
  cardTop: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 10 },
  rank: { fontSize: 22, fontWeight: '800', color: C.accent, width: 22 },
  cardTitle: { fontSize: 19, fontWeight: '700', color: C.text, lineHeight: 27, marginBottom: 8 },
  cardSummary: { fontSize: 15, color: C.sub, lineHeight: 23 },
  why: { marginTop: 4, backgroundColor: C.accentSoft, borderRadius: 10, padding: 12 },
  whyLabel: { fontSize: 12, fontWeight: '700', color: C.accent, marginBottom: 4 },
  whyText: { fontSize: 15, color: C.text, lineHeight: 22 },
  forLabel: { fontSize: 12, fontWeight: '700', color: C.faint, marginTop: 12, marginBottom: 6 },
  forRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  forChip: { borderWidth: 1, borderColor: C.line, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4 },
  forChipText: { fontSize: 13, color: C.text },
  cardFoot: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 },
  foot: { fontSize: 12, color: C.faint, flex: 1, marginRight: 8 },
  more: { fontSize: 14, color: C.accent, fontWeight: '600' },
  section: { fontSize: 13, fontWeight: '700', color: C.faint, marginTop: 22, marginBottom: 8, letterSpacing: 1 },
});
