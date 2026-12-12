import { Link } from 'expo-router';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { CategoryChip, Screen } from '@/components/ui';
import { formatDate, useIssues, weekday } from '@/data';
import { C } from '@/theme';

export default function History() {
  const { issues } = useIssues();
  return (
    <Screen>
      <Text style={st.title}>往期</Text>
      <Text style={st.sub}>每天 5 篇，点标题看详细解读。</Text>
      {issues.length === 0 && <Text style={st.sub}>还没有往期内容。</Text>}
      {issues.map((issue) => (
        <View key={issue.date} style={st.day}>
          <Text style={st.dayTitle}>
            {formatDate(issue.date)} <Text style={st.week}>{weekday(issue.date)}</Text>
          </Text>
          {issue.items
            .slice()
            .sort((a, b) => a.rank - b.rank)
            .map((a, i) => (
              <Link key={a.id} href={{ pathname: '/article/[id]', params: { id: a.id } }} asChild>
                <Pressable style={i > 0 ? st.rowWithLine : st.row}>
                  <Text style={st.rank}>{a.rank}</Text>
                  <Text style={st.rowTitle} numberOfLines={2}>
                    {a.title}
                  </Text>
                  <CategoryChip c={a.category} />
                </Pressable>
              </Link>
            ))}
        </View>
      ))}
    </Screen>
  );
}

const st = StyleSheet.create({
  title: { fontSize: 28, fontWeight: '800', color: C.text },
  sub: { fontSize: 14, color: C.sub, marginTop: 4, marginBottom: 12 },
  day: {
    backgroundColor: C.card,
    borderRadius: 16,
    paddingHorizontal: 16,
    paddingVertical: 8,
    marginTop: 12,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: C.line,
  },
  dayTitle: { fontSize: 16, fontWeight: '700', color: C.text, paddingVertical: 8 },
  week: { fontSize: 13, color: C.faint, fontWeight: '400' },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 12 },
  rowWithLine: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingVertical: 12,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: C.line,
  },
  rank: { fontSize: 15, fontWeight: '800', color: C.accent, width: 16 },
  rowTitle: { flex: 1, fontSize: 15, color: C.text, lineHeight: 21 },
});
