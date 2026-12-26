/**
 * Design Tokens for Twiggy Genie
 * Centralized design system with colors, typography, spacing, shadows, and animations
 */

export const colors = {
  // Primary brand colors
  primary: {
    50: '#fffbeb',
    100: '#fef3c7',
    200: '#fde68a',
    300: '#fcd34d',
    400: '#fbbf24',
    500: '#f59e0b',
    600: '#d97706',
    700: '#b45309',
    800: '#92400e',
    900: '#78350f',
  },
  orange: {
    50: '#fff7ed',
    100: '#ffedd5',
    200: '#fed7aa',
    300: '#fdba74',
    400: '#fb923c',
    500: '#f97316',
    600: '#ea580c',
    700: '#c2410c',
    800: '#9a3412',
    900: '#7c2d12',
  },
  // Neutral colors
  neutral: {
    0: '#ffffff',
    50: '#fafafa',
    100: '#f3f3f3',
    200: '#e5e5e5',
    300: '#d4d4d4',
    400: '#a3a3a3',
    500: '#737373',
    600: '#525252',
    700: '#404040',
    800: '#262626',
    900: '#171717',
    950: '#0a0a0a',
  },
  zinc: {
    50: '#fafafa',
    100: '#f4f4f5',
    200: '#e4e4e7',
    300: '#d4d4d8',
    400: '#a1a1a6',
    500: '#71717a',
    600: '#52525b',
    700: '#3f3f46',
    800: '#27272a',
    900: '#18181b',
    950: '#09090b',
  },
  // Semantic colors
  success: {
    light: '#ecfdf5',
    main: '#10b981',
    dark: '#047857',
  },
  error: {
    light: '#fef2f2',
    main: '#ef4444',
    dark: '#dc2626',
  },
  warning: {
    light: '#fffbeb',
    main: '#f59e0b',
    dark: '#d97706',
  },
  info: {
    light: '#eff6ff',
    main: '#3b82f6',
    dark: '#1d4ed8',
  },
  // Dark mode colors
  dark: {
    bg: '#09090b',
    bg2: '#111114',
    bg3: '#151518',
    border: 'rgba(255, 255, 255, 0.07)',
    border2: 'rgba(255, 255, 255, 0.1)',
    text: '#ffffff',
    textMuted: '#a1a1a6',
  },
};

export const typography = {
  fontFamily: {
    base: 'Inter, system-ui, -apple-system, sans-serif',
    mono: 'JetBrains Mono, Fira Code, monospace',
  },
  sizes: {
    xs: { size: '12px', lineHeight: '16px', weight: 400 },
    sm: { size: '14px', lineHeight: '20px', weight: 400 },
    base: { size: '16px', lineHeight: '24px', weight: 400 },
    lg: { size: '18px', lineHeight: '28px', weight: 500 },
    xl: { size: '20px', lineHeight: '28px', weight: 600 },
    '2xl': { size: '24px', lineHeight: '32px', weight: 700 },
    '3xl': { size: '30px', lineHeight: '36px', weight: 700 },
    '4xl': { size: '36px', lineHeight: '44px', weight: 800 },
    '5xl': { size: '48px', lineHeight: '56px', weight: 800 },
    '6xl': { size: '60px', lineHeight: '72px', weight: 900 },
  },
  weights: {
    regular: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
    extrabold: 800,
    black: 900,
  },
};

export const spacing = {
  0: '0px',
  1: '4px',
  2: '8px',
  3: '12px',
  4: '16px',
  5: '20px',
  6: '24px',
  7: '28px',
  8: '32px',
  9: '36px',
  10: '40px',
  12: '48px',
  14: '56px',
  16: '64px',
  20: '80px',
  24: '96px',
  28: '112px',
  32: '128px',
  36: '144px',
  40: '160px',
  44: '176px',
  48: '192px',
  52: '208px',
  56: '224px',
  60: '240px',
  64: '256px',
  72: '288px',
  80: '320px',
  96: '384px',
};

export const borderRadius = {
  xs: '4px',
  sm: '6px',
  md: '8px',
  lg: '12px',
  xl: '16px',
  '2xl': '20px',
  full: '9999px',
};

export const shadows = {
  xs: '0 1px 2px rgba(0, 0, 0, 0.05)',
  sm: '0 1px 3px rgba(0, 0, 0, 0.1)',
  md: '0 4px 6px rgba(0, 0, 0, 0.1)',
  lg: '0 10px 15px rgba(0, 0, 0, 0.1)',
  xl: '0 20px 25px rgba(0, 0, 0, 0.15)',
  '2xl': '0 25px 50px rgba(0, 0, 0, 0.25)',
  inner: 'inset 0 2px 4px rgba(0, 0, 0, 0.05)',
  // Brand shadows with orange
  orange: {
    sm: '0 4px 6px rgba(249, 115, 22, 0.1)',
    md: '0 10px 15px rgba(249, 115, 22, 0.15)',
    lg: '0 20px 25px rgba(249, 115, 22, 0.2)',
  },
};

export const transitions = {
  fast: '150ms cubic-bezier(0.4, 0, 0.2, 1)',
  base: '250ms cubic-bezier(0.4, 0, 0.2, 1)',
  slow: '350ms cubic-bezier(0.4, 0, 0.2, 1)',
  slowest: '500ms cubic-bezier(0.4, 0, 0.2, 1)',
};

export const animations = {
  fadeIn: {
    name: 'fadeIn',
    duration: '300ms',
    timing: 'ease-in-out',
  },
  fadeOut: {
    name: 'fadeOut',
    duration: '300ms',
    timing: 'ease-in-out',
  },
  slideInUp: {
    name: 'slideInUp',
    duration: '350ms',
    timing: 'ease-out',
  },
  slideInDown: {
    name: 'slideInDown',
    duration: '350ms',
    timing: 'ease-out',
  },
  slideInLeft: {
    name: 'slideInLeft',
    duration: '350ms',
    timing: 'ease-out',
  },
  slideInRight: {
    name: 'slideInRight',
    duration: '350ms',
    timing: 'ease-out',
  },
  slideOutUp: {
    name: 'slideOutUp',
    duration: '300ms',
    timing: 'ease-in',
  },
  slideOutDown: {
    name: 'slideOutDown',
    duration: '300ms',
    timing: 'ease-in',
  },
  slideOutLeft: {
    name: 'slideOutLeft',
    duration: '300ms',
    timing: 'ease-in',
  },
  slideOutRight: {
    name: 'slideOutRight',
    duration: '300ms',
    timing: 'ease-in',
  },
  scaleIn: {
    name: 'scaleIn',
    duration: '250ms',
    timing: 'ease-out',
  },
  scaleOut: {
    name: 'scaleOut',
    duration: '250ms',
    timing: 'ease-in',
  },
  bounce: {
    name: 'bounce',
    duration: '1s',
    timing: 'infinite',
  },
  pulse: {
    name: 'pulse',
    duration: '2s',
    timing: 'cubic-bezier(0.4, 0, 0.6, 1)',
  },
};

export const breakpoints = {
  xs: '375px',
  sm: '640px',
  md: '768px',
  lg: '1024px',
  xl: '1280px',
  '2xl': '1536px',
};

export const zIndex = {
  hide: -1,
  base: 0,
  dropdown: 10,
  sticky: 20,
  fixed: 30,
  backdrop: 40,
  modal: 50,
  popover: 60,
  tooltip: 70,
  notification: 80,
};

// Gradient presets for brand aesthetic
export const gradients = {
  primaryGradient: 'linear-gradient(135deg, #f97316 0%, #f59e0b 100%)',
  primaryToAmber: 'linear-gradient(to right, #f97316, #fbbf24)',
  darkGradient: 'linear-gradient(135deg, #18181b 0%, #09090b 100%)',
  shimmer: 'linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.2) 50%, rgba(255,255,255,0) 100%)',
};

export default {
  colors,
  typography,
  spacing,
  borderRadius,
  shadows,
  transitions,
  animations,
  breakpoints,
  zIndex,
  gradients,
};
