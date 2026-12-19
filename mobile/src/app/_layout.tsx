import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors } from '../lib/appearance';
import { useResponsive } from '../lib/responsive';

export default function RootLayout() {
  const { size } = useResponsive();
  const insets = useSafeAreaInsets(); // Keeps tabs above the Android gesture bar and iOS home indicator
  const iconSize = Math.min(29, size(24));
  return (
    <Tabs
      screenOptions={{
        headerShown: true,
        headerStyle: { backgroundColor: '#F1F6FF' },
        headerShadowVisible: false,
        headerTitleAlign: 'center',
        headerTitleStyle: { fontSize: size(18), fontWeight: '700', color: colors.ink },
        headerTitleAllowFontScaling: true,
        tabBarActiveTintColor: colors.brand,
        tabBarInactiveTintColor: colors.secondary,
        tabBarLabelStyle: { fontSize: Math.min(size(12), 15), fontWeight: '600' },
        tabBarItemStyle: { paddingVertical: 3, borderRadius: 20 },
        tabBarStyle: { backgroundColor: '#F9FAFF', borderTopColor: '#E4E8F9', height: Math.min(size(66), 85) + insets.bottom, paddingBottom: insets.bottom, paddingTop: size(6) },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: 'Interpreter',
          tabBarLabel: 'Interpreter',
          tabBarAccessibilityLabel: 'Open the interpreter',
          tabBarIcon: ({ color, focused }) => (
            <Ionicons name={focused ? 'chatbubbles' : 'chatbubbles-outline'} size={iconSize} color={typeof color === 'string' ? color : colors.secondary} />
          ),
        }}
      />
      <Tabs.Screen
        name="studio"
        options={{
          title: 'Studio',
          tabBarLabel: 'Studio',
          tabBarAccessibilityLabel: 'Open the AI conversation studio',
          tabBarIcon: ({ color, focused }) => (
            <Ionicons name={focused ? 'sparkles' : 'sparkles-outline'} size={iconSize} color={typeof color === 'string' ? color : colors.secondary} />
          ),
        }}
      />
      <Tabs.Screen
        name="settings"
        options={{
          title: 'Settings',
          tabBarLabel: 'Settings',
          tabBarAccessibilityLabel: 'Open settings',
          tabBarIcon: ({ color, focused }) => (
            <Ionicons name={focused ? 'settings' : 'settings-outline'} size={iconSize} color={typeof color === 'string' ? color : colors.secondary} />
          ),
        }}
      />
    </Tabs>
  );
}
