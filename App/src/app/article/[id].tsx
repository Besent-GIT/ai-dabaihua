import { Stack, useLocalSearchParams } from 'expo-router';
import * as Clipboard from 'expo-clipboard';
import * as Linking from 'expo-linking';
import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { CategoryChip, CredChip, Screen, SectionTitle } from '@/components/ui';
import { findArticle, formatShortDate, useIssues } from '@/data';
import { C, credColor } from '@/theme';

export default function ArticleScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { issues } = useIssues();
  const [copied, setCopied] = useState(false);
  const found = findArticle(issues, String(id));

  if (!found) {
    return (
      <Screen top={false}>
        <Text style={st.p}>找不到这篇内容。</Text>
      </Screen>
    );
  }
  const { article: a, issue } = found;
  const copy = async () => {
    // 文中用「」括起来的是可以直接复制的那句话，只复制它；没有就复制整段
    const m = a.try_now.match(/「([\s\S]+?)」/);
    await Clipboard.setStringAsync(m ? m[1] : a.try_now);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  const paragraphs = a.body.split(/\n\s*\n/).map((x) => x.trim()).filter(Boolean);
  const open = (url: string) => Linking.openURL(url);

  return (
    <Screen top={false}>
      <Stack.Screen options={{ title: `${formatShortDate(issue.date)} · 第 ${a.rank} 篇` }} />

      <View style={st.meta}>
        <CategoryChip c={a.category} />
        <CredChip c={a.credibility} />
        <Text style={st.metaText}>{formatShortDate(a.event_date)}</Text>
      </View>
      <Text style={st.title}>{a.title}</Text>
      <Text style={st.summary}>{a.summary}</Text>

      <View style={st.why}>
        <Text style={st.label}>对你意味着什么</Text>
        <Text style={st.whyText}>{a.why_it_matters}</Text>
      </View>

      <SectionTitle>对谁有用</SectionTitle>
      <View style={st.card}>
        {a.audiences.map((x, i) => (
          <View key={x.who} style={i > 0 ? st.audRowLine : st.audRow}>
            <Text style={st.audWho}>{x.who}</Text>
            <Text style={st.audValue}>{x.value}</Text>
          </View>
        ))}
      </View>

      <View style={st.try}>
        <View style={st.tryHead}>
          <Text style={st.tryLabel}>✅ 现在就能做</Text>
          <Pressable onPress={copy} style={st.copyBtn}>
            <Text style={st.copyText}>{copied ? '已复制' : '复制'}</Text>
          </Pressable>
        </View>
        <Text style={st.tryText}>{a.try_now}</Text>
      </View>

      <SectionTitle>详细解读</SectionTitle>
      {paragraphs.map((p, i) => (
        <Text key={i} style={st.body}>
          {p}
        </Text>
      ))}

      <View style={st.analogy}>
        <Text style={[st.label, { color: '#0E7C86' }]}>打个比方</Text>
        <Text style={st.whyText}>{a.analogy}</Text>
      </View>

      <View style={st.box}>
        <Text style={st.boxLabel}>国内能用吗</Text>
        <Text style={st.boxValue}>{a.china_access.status}</Text>
        {a.china_access.note ? <Text style={st.p}>{a.china_access.note}</Text> : null}
      </View>

      {a.flags && a.flags.length > 0 && (
        <View style={st.flag}>
          {a.flags.map((f) => (
            <Text key={f} style={st.flagText}>
              ⚠️ {f}
            </Text>
          ))}
        </View>
      )}

      <SectionTitle>原文和来源</SectionTitle>
      <View style={st.card}>
        <Pressable onPress={() => open(a.original.url)} style={st.link}>
          <Text style={st.linkTag}>原文 · {a.original.form}</Text>
          <Text style={st.linkTitle}>{a.original.source}</Text>
          <Text style={st.linkSub} numberOfLines={1}>
            {a.original.title}
          </Text>
        </Pressable>
        {a.sources.map((src) => (
          <Pressable key={src.url} onPress={() => open(src.url)} style={[st.link, st.linkLine]}>
            <Text style={st.linkTag}>{src.form}</Text>
            <Text style={st.linkTitle}>{src.name}</Text>
          </Pressable>
        ))}
      </View>

      <SectionTitle>核实记录</SectionTitle>
      <View style={st.card}>
        {a.verification.map((v, i) => (
          <View key={i} style={[st.ver, i > 0 && st.linkLine]}>
            <View style={st.verTop}>
              <Text style={[st.verCred, { color: credColor[v.credibility].fg, backgroundColor: credColor[v.credibility].bg }]}>
                {v.credibility}
              </Text>
              <Text style={st.verClaim}>{v.claim}</Text>
            </View>
            <Text style={st.verSrc}>依据：{v.sources.join('、')}</Text>
          </View>
        ))}
      </View>

      <Text style={st.disclaimer}>{issue.disclaimer}</Text>
    </Screen>
  );
}

const card = {
  backgroundColor: C.card,
  borderRadius: 14,
  borderWidth: StyleSheet.hairlineWidth,
  borderColor: C.line,
};

const st = StyleSheet.create({
  meta: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 4 },
  metaText: { fontSize: 13, color: C.faint },
  title: { fontSize: 26, fontWeight: '800', color: C.text, lineHeight: 35, marginTop: 12 },
  summary: { fontSize: 16, color: C.sub, lineHeight: 25, marginTop: 10 },
  why: { marginTop: 16, backgroundColor: C.accentSoft, borderRadius: 12, padding: 14 },
  analogy: { marginTop: 8, backgroundColor: '#E3F5F6', borderRadius: 12, padding: 14 },
  label: { fontSize: 12, fontWeight: '700', color: C.accent, marginBottom: 4 },
  audRow: { paddingVertical: 12, gap: 4 },
  audRowLine: { paddingVertical: 12, gap: 4, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: C.line },
  audWho: { fontSize: 15, fontWeight: '700', color: C.text },
  audValue: { fontSize: 15, color: C.sub, lineHeight: 23 },
  try: { marginTop: 14, backgroundColor: '#E8F7EE', borderRadius: 12, padding: 14, gap: 8 },
  tryHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  tryLabel: { fontSize: 14, fontWeight: '800', color: '#11795A' },
  copyBtn: { backgroundColor: '#11795A', borderRadius: 999, paddingHorizontal: 14, paddingVertical: 5 },
  copyText: { color: '#FFFFFF', fontSize: 13, fontWeight: '700' },
  tryText: { fontSize: 16, color: C.text, lineHeight: 25 },
  whyText: { fontSize: 16, color: C.text, lineHeight: 24 },
  body: { fontSize: 17, color: C.text, lineHeight: 29, marginBottom: 14 },
  box: { ...card, padding: 14, marginTop: 14, gap: 4 },
  boxLabel: { fontSize: 12, fontWeight: '700', color: C.faint },
  boxValue: { fontSize: 17, fontWeight: '700', color: C.text },
  p: { fontSize: 14, color: C.sub, lineHeight: 21 },
  flag: { marginTop: 12, backgroundColor: C.warnSoft, borderRadius: 12, padding: 12, gap: 4 },
  flagText: { fontSize: 14, color: C.warn, lineHeight: 20 },
  card: { ...card, paddingHorizontal: 14 },
  link: { paddingVertical: 12 },
  linkLine: { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: C.line },
  linkTag: { fontSize: 11, color: C.faint, fontWeight: '700', marginBottom: 2 },
  linkTitle: { fontSize: 15, color: C.accent, fontWeight: '600' },
  linkSub: { fontSize: 13, color: C.sub, marginTop: 2 },
  ver: { paddingVertical: 12, gap: 6 },
  verTop: { flexDirection: 'row', gap: 8, alignItems: 'flex-start' },
  verCred: { fontSize: 12, fontWeight: '700', paddingHorizontal: 6, paddingVertical: 2, borderRadius: 5, overflow: 'hidden' },
  verClaim: { flex: 1, fontSize: 15, color: C.text, lineHeight: 22 },
  verSrc: { fontSize: 13, color: C.faint, lineHeight: 19 },
  disclaimer: { fontSize: 12, color: C.faint, textAlign: 'center', marginTop: 20 },
});
