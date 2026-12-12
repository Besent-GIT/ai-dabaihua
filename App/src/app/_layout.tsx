import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { C } from '@/theme';

export default function RootLayout() {
  return (
    <>
      <StatusBar style="dark" />
      <Stack
        screenOptions={{
          headerTintColor: C.accent,
          headerStyle: { backgroundColor: C.bg },
          headerShadowVisible: false,
          headerTitleStyle: { color: C.text },
          contentStyle: { backgroundColor: C.bg },
          headerBackTitle: '返回',
        }}
      >
        <Stack.Screen name="(tabs)" options={{ headerShown: false, title: 'AI 大白话' }} />
        <Stack.Screen name="article/[id]" options={{ title: '详细解读' }} />
      </Stack>
    </>
  );
}
