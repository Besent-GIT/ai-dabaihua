import { StyleSheet, Text, View } from 'react-native';
import { ArticleCard, Screen } from '@/components/ui';
import { formatDate, useIssues, weekday } from '@/data';
import { C } from '@/theme';

export default function Today() {
  const { issues } = useIssues();
  const issue = issues[0];

  if (!issue) {
    return (
      <Screen>
        <Text style={st.brand}>AI 大白话</Text>
        <Text style={st.empty}>今天的内容还没整理好，晚点再来看看。</Text>
      </Screen>
    );
  }

  const items = issue.items.slice().sort((a, b) => a.rank - b.rank);
  return (
    <Screen>
      <Text style={st.brand}>AI 大白话</Text>
      <Text style={st.date}>
        {formatDate(issue.date)} · {weekday(issue.date)}
      </Text>
      <Text style={st.headline}>{issue.headline}</Text>
      <Text style={st.lead}>全球最前沿的 AI 新闻，挑出最值得知道的 5 件，用大白话讲清楚。</Text>
      <View style={{ height: 14 }} />
      {items.map((a) => (
        <ArticleCard key={a.id} a={a} />
      ))}
      <Text style={st.disclaimer}>{issue.disclaimer}</Text>
    </Screen>
  );
}

const st = StyleSheet.create({
  brand: { fontSize: 13, fontWeight: '800', color: C.accent, letterSpacing: 2 },
  date: { fontSize: 14, color: C.sub, marginTop: 10 },
  headline: { fontSize: 28, fontWeight: '800', color: C.text, marginTop: 4, lineHeight: 36 },
  lead: { fontSize: 15, color: C.sub, marginTop: 6, lineHeight: 22 },
  empty: { fontSize: 16, color: C.sub, marginTop: 40, textAlign: 'center' },
  disclaimer: { fontSize: 12, color: C.faint, textAlign: 'center', marginTop: 8, lineHeight: 18 },
});
