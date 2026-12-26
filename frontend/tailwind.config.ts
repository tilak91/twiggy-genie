import type { Config } from 'tailwindcss'
import designTokens from './src/styles/design-tokens'

export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      // Color palette
      colors: {
        orange: designTokens.colors.orange,
        zinc: designTokens.colors.zinc,
        success: designTokens.colors.success,
        error: designTokens.colors.error,
        warning: designTokens.colors.warning,
        info: designTokens.colors.info,
      },
      // Typography
      fontFamily: {
        base: designTokens.typography.fontFamily.base,
        mono: designTokens.typography.fontFamily.mono,
      },
      // Spacing
      spacing: {
        '4.5': '18px',
        '5.5': '22px',
        '7.5': '30px',
      },
      // Border radius
      borderRadius: {
        xs: designTokens.borderRadius.xs,
        sm: designTokens.borderRadius.sm,
        md: designTokens.borderRadius.md,
        lg: designTokens.borderRadius.lg,
        xl: designTokens.borderRadius.xl,
        '2xl': designTokens.borderRadius['2xl'],
      },
      // Shadows
      boxShadow: {
        xs: designTokens.shadows.xs,
        sm: designTokens.shadows.sm,
        md: designTokens.shadows.md,
        lg: designTokens.shadows.lg,
        xl: designTokens.shadows.xl,
        '2xl': designTokens.shadows['2xl'],
        inner: designTokens.shadows.inner,
        'orange-sm': designTokens.shadows.orange.sm,
        'orange-md': designTokens.shadows.orange.md,
        'orange-lg': designTokens.shadows.orange.lg,
      },
      // Animations
      animation: {
        fadeIn: 'fadeIn 300ms ease-in-out forwards',
        fadeOut: 'fadeOut 300ms ease-in-out forwards',
        slideInUp: 'slideInUp 350ms ease-out forwards',
        slideInDown: 'slideInDown 350ms ease-out forwards',
        slideInLeft: 'slideInLeft 350ms ease-out forwards',
        slideInRight: 'slideInRight 350ms ease-out forwards',
        slideOutUp: 'slideOutUp 300ms ease-in forwards',
        slideOutDown: 'slideOutDown 300ms ease-in forwards',
        slideOutLeft: 'slideOutLeft 300ms ease-in forwards',
        slideOutRight: 'slideOutRight 300ms ease-in forwards',
        scaleIn: 'scaleIn 250ms ease-out forwards',
        scaleOut: 'scaleOut 250ms ease-in forwards',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        shimmer: 'shimmer 2s infinite',
      },
      // Keyframes
      keyframes: {
        fadeIn: {
          from: { opacity: '0' },
          to: { opacity: '1' },
        },
        fadeOut: {
          from: { opacity: '1' },
          to: { opacity: '0' },
        },
        slideInUp: {
          from: {
            transform: 'translateY(16px)',
            opacity: '0',
          },
          to: {
            transform: 'translateY(0)',
            opacity: '1',
          },
        },
        slideInDown: {
          from: {
            transform: 'translateY(-16px)',
            opacity: '0',
          },
          to: {
            transform: 'translateY(0)',
            opacity: '1',
          },
        },
        slideInLeft: {
          from: {
            transform: 'translateX(-16px)',
            opacity: '0',
          },
          to: {
            transform: 'translateX(0)',
            opacity: '1',
          },
        },
        slideInRight: {
          from: {
            transform: 'translateX(16px)',
            opacity: '0',
          },
          to: {
            transform: 'translateX(0)',
            opacity: '1',
          },
        },
        slideOutUp: {
          from: {
            transform: 'translateY(0)',
            opacity: '1',
          },
          to: {
            transform: 'translateY(-16px)',
            opacity: '0',
          },
        },
        slideOutDown: {
          from: {
            transform: 'translateY(0)',
            opacity: '1',
          },
          to: {
            transform: 'translateY(16px)',
            opacity: '0',
          },
        },
        slideOutLeft: {
          from: {
            transform: 'translateX(0)',
            opacity: '1',
          },
          to: {
            transform: 'translateX(-16px)',
            opacity: '0',
          },
        },
        slideOutRight: {
          from: {
            transform: 'translateX(0)',
            opacity: '1',
          },
          to: {
            transform: 'translateX(16px)',
            opacity: '0',
          },
        },
        scaleIn: {
          from: {
            transform: 'scale(0.95)',
            opacity: '0',
          },
          to: {
            transform: 'scale(1)',
            opacity: '1',
          },
        },
        scaleOut: {
          from: {
            transform: 'scale(1)',
            opacity: '1',
          },
          to: {
            transform: 'scale(0.95)',
            opacity: '0',
          },
        },
        shimmer: {
          '0%': {
            backgroundPosition: '-1000px 0',
          },
          '100%': {
            backgroundPosition: '1000px 0',
          },
        },
        pulse: {
          '0%, 100%': {
            opacity: '1',
          },
          '50%': {
            opacity: '0.5',
          },
        },
      },
      // Z-index scale
      zIndex: designTokens.zIndex as Record<string, number>,
      // Transition timing
      transitionTimingFunction: {
        'ease-in-out-custom': 'cubic-bezier(0.4, 0, 0.2, 1)',
      },
      // Opacity
      opacity: {
        '2.5': '0.025',
        '5': '0.05',
        '7.5': '0.075',
      },
      // Backdrop blur
      backdropBlur: {
        xs: '2px',
        sm: '4px',
      },
    },
  },
  plugins: [],
  important: false,
} satisfies Config
