/** @type {import('tailwindcss').Config} */
import typography from '@tailwindcss/typography';

export default {
  content: ['./src/**/*.{astro,html,js,jsx,md,mdx,svelte,ts,tsx,vue}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // Paleta: #F4F0DD, #A88AED, #A6C261 + tonos derivados
        cream: '#F4F0DD',
        butter: '#E3EBC8',
        blush: '#CDBCF5',
        sage: '#A6C261',
        sky: '#A88AED',
        teal: '#C8DA9B',
        rose: '#6B46C1', // acento
        azure: '#A88AED', // superficies fuertes: portada, footer, bordes
        ink: '#2B2342', // texto
        night: '#2B2342',
        // Alias que usan las demás páginas
        background: '#F4F0DD',
        surface: '#E9E1FB', // cards
        border: '#D5C9F2',
        text: { primary: '#2B2342', secondary: '#52476B' },
        accent: { DEFAULT: '#6B46C1', hover: '#4F32A0' },
      },
      fontFamily: {
        heading: ['Fraunces', 'Georgia', 'serif'],
        body: ['Figtree', 'system-ui', 'sans-serif'],
      },
      maxWidth: { prose: '70ch' },
      typography: {
        DEFAULT: {
          css: {
            maxWidth: '70ch',
            '--tw-prose-body': '#2B2342',
            '--tw-prose-headings': '#2B2342',
            '--tw-prose-links': '#6B46C1',
            '--tw-prose-bold': '#2B2342',
            '--tw-prose-quotes': '#2B2342',
            '--tw-prose-quote-borders': '#CDBCF5',
            '--tw-prose-hr': '#D5C9F2',
            '--tw-prose-code': '#2B2342',
          },
        },
      },
    },
  },
  plugins: [typography],
};