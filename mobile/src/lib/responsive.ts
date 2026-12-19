import { useWindowDimensions } from 'react-native';

// Sizes are designed for a 390 pt wide phone and scale with the actual screen width.
const DESIGN_WIDTH = 390;
const MIN_SCALE = 0.95; // Never shrink text below the design size on small phones
const MAX_SCALE = 1.5; // Tablets get larger text, but not unbounded

export type Responsive = {
  width: number;
  height: number;
  isTablet: boolean;
  /** Scales a design-size value (font, spacing, icon, radius) to the current screen. */
  size: (value: number) => number;
  /** Largest content width, centred on tablets so lines stay readable. */
  contentWidth: number;
};

export function useResponsive(): Responsive {
  const { width, height } = useWindowDimensions();
  const scale = Math.min(MAX_SCALE, Math.max(MIN_SCALE, width / DESIGN_WIDTH));
  return {
    width,
    height,
    isTablet: width >= 768,
    size: (value: number) => Math.round(value * scale),
    contentWidth: Math.min(width, 720),
  };
}
