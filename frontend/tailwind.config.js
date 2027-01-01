/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        parchment: '#f5e6c8',
        ink: '#2c1810',
        gold: '#d4a843',
        blood: '#8b0000',
        mana: '#4169e1',
        forest: '#2d5a27',
        shadow: '#1a1a2e',
        mystic: '#6b21a8',
      },
      fontFamily: {
        quest: ['Georgia', 'serif'],
        ui: ['system-ui', 'sans-serif'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'float': 'float 3s ease-in-out infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-10px)' },
        },
      },
    },
  },
  plugins: [],
};
