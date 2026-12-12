import { Tabs } from 'expo-router';
import { Text, type ColorValue } from 'react-native';
import { C } from '@/theme';

// 先用文字符号当图标，不额外装图标库；正式上架前换成设计好的图标
const icon = (ch: string) => ({ color }: { color: ColorValue }) => (
  <Text style={{ color, fontSize: 18, fontWeight: '700' }}>{ch}</Text>
);

export default function TabLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: C.accent,
        tabBarInactiveTintColor: C.faint,
        tabBarStyle: { backgroundColor: C.card, borderTopColor: C.line },
        tabBarLabelStyle: { fontSize: 12, lineHeight: 16, fontWeight: '600' },
        tabBarItemStyle: { paddingVertical: 2 },
      }}
    >
      <Tabs.Screen name="index" options={{ title: '今天', tabBarIcon: icon('◉') }} />
      <Tabs.Screen name="history" options={{ title: '往期', tabBarIcon: icon('☰') }} />
      <Tabs.Screen name="about" options={{ title: '关于', tabBarIcon: icon('ⓘ') }} />
    </Tabs>
  );
}
