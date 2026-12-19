import { StyleSheet } from 'react-native';

export const colors = {
  ink: '#182345',
  secondary: '#53617E',
  brand: '#454DD4',
  border: '#D5DEF2',
  danger: '#A61D40',
  success: '#09674E',
  paper: 'rgba(255,255,255,0.85)',
};

export const glass = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#EEF2FF',
    backgroundImage: 'linear-gradient(148deg, #DBEEFF 0%, #E7E5FF 39%, #FDEAF6 74%, #E8F5FF 100%)',
  },
  card: {
    borderRadius: 24,
    backgroundColor: colors.paper,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.95)',
    boxShadow: '0 7px 23px rgba(53, 65, 145, 0.08)',
    padding: 17,
    gap: 12,
  },
  action: {
    backgroundColor: colors.brand,
    backgroundImage: 'linear-gradient(119deg, #2469E1 0%, #4A4BD9 54%, #7543CF 100%)',
    borderRadius: 18,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 50,
    paddingHorizontal: 14,
    gap: 8,
    boxShadow: '0 5px 14px rgba(54, 58, 184, 0.19)',
  },
  field: {
    color: colors.ink,
    padding: 13,
    backgroundColor: '#F4F6FF',
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 15,
    minHeight: 48,
  },
  title: { fontWeight: '700', letterSpacing: -0.6, color: colors.ink },
  caption: { fontSize: 13, fontWeight: '600', color: colors.secondary },
  error: {
    color: colors.danger,
    borderRadius: 15,
    backgroundColor: '#FFF3F5',
    fontWeight: '500',
    padding: 13,
  },
});
