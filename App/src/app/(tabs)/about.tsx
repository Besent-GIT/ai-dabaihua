import Constants from 'expo-constants';
import { StyleSheet, Text, View } from 'react-native';
import { Chip, Screen, SectionTitle } from '@/components/ui';
import { C, credColor } from '@/theme';

export default function About() {
  return (
    <Screen>
      <Text style={st.title}>关于</Text>

      <View style={st.card}>
        <Text style={st.h}>AI 大白话是什么</Text>
        <Text style={st.p}>
          每天追踪全球 AI 公司官网、论文、科技媒体、开源项目和技术论坛，挑出最值得知道的 5 件事，用谁都听得懂的话讲清楚：它是什么、跟你有什么关系、国内能不能用。
        </Text>
      </View>

      <SectionTitle>内容是怎么来的</SectionTitle>
      <View style={st.card}>
        {[
          ['1', '程序每天抓取 19 个国外来源最近 48 小时的内容，自动打分、去重。'],
          ['2', 'AI 挑出 5 篇，逐篇打开原文核实：重要事实至少两个来源对上。'],
          ['3', '用自己的话重新讲，不搬运原文全文和图片，每篇都附原文链接。'],
          ['4', '不讲政治、监管争议，不讲没核实的传闻。'],
        ].map(([n, t]) => (
          <View key={n} style={st.step}>
            <Text style={st.stepN}>{n}</Text>
            <Text style={[st.p, { flex: 1 }]}>{t}</Text>
          </View>
        ))}
      </View>

      <SectionTitle>可信度是什么意思</SectionTitle>
      <View style={st.card}>
        {(
          [
            ['高', '官方原文和独立来源都对得上。'],
            ['中', '主要来自一方说法，或者部分细节查不到。'],
            ['低', '核实不了。可信度低的不会放进每天的 5 篇。'],
          ] as const
        ).map(([c, t]) => (
          <View key={c} style={st.step}>
            <Chip label={c} {...credColor[c]} />
            <Text style={[st.p, { flex: 1 }]}>{t}</Text>
          </View>
        ))}
      </View>

      <SectionTitle>提醒</SectionTitle>
      <View style={st.card}>
        <Text style={st.p}>内容由 AI 整理并核实来源，可能有错，请以原文为准。文中提到的境外服务，国内不一定能直接使用；我们会尽量给出国内能合法使用的替代工具。</Text>
      </View>

      <Text style={st.ver}>版本 {Constants.expoConfig?.version ?? '1.0.0'} · 测试版</Text>
    </Screen>
  );
}

const st = StyleSheet.create({
  title: { fontSize: 28, fontWeight: '800', color: C.text, marginBottom: 12 },
  card: {
    backgroundColor: C.card,
    borderRadius: 16,
    padding: 16,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: C.line,
    gap: 12,
  },
  h: { fontSize: 17, fontWeight: '700', color: C.text },
  p: { fontSize: 15, color: C.sub, lineHeight: 23 },
  step: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  stepN: {
    width: 22,
    height: 22,
    borderRadius: 11,
    backgroundColor: C.accentSoft,
    color: C.accent,
    textAlign: 'center',
    lineHeight: 22,
    fontSize: 12,
    fontWeight: '700',
    overflow: 'hidden',
  },
  ver: { fontSize: 12, color: C.faint, textAlign: 'center', marginTop: 24 },
});
