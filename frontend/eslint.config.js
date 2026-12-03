import js from '@eslint/js';
import jsxA11y from 'eslint-plugin-jsx-a11y';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

const typescriptFiles = ['**/*.{ts,tsx}'];
const noFeatureImports = [
  {
    group: ['@/features/**', '@/app/**'],
    message: 'Shared modules must not import app or feature modules.',
  },
];
const noPrivateFeatureImports = (feature) => [
  {
    group: ['@/features/search/**', '@/features/watchlist/**', '@/features/dashboard/**'].filter(
      (pattern) => !pattern.startsWith(`@/features/${feature}/`),
    ),
    message: 'Import another feature only through its public index.ts surface.',
  },
];

export default tseslint.config(
  { ignores: ['dist/**', 'coverage/**', 'src/shared/api/schema.d.ts', 'node_modules/**'] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: typescriptFiles,
    plugins: {
      'jsx-a11y': jsxA11y,
      'react-hooks': reactHooks,
    },
    rules: {
      ...reactHooks.configs.flat.recommended.rules,
      ...jsxA11y.configs.recommended.rules,
      '@typescript-eslint/no-explicit-any': 'error',
    },
  },
  {
    files: ['src/shared/**/*.{ts,tsx}'],
    rules: {
      'no-restricted-imports': ['error', { patterns: noFeatureImports }],
    },
  },
  ...['search', 'watchlist', 'dashboard'].map((feature) => ({
    files: [`src/features/${feature}/**/*.{ts,tsx}`],
    rules: {
      'no-restricted-imports': ['error', { patterns: noPrivateFeatureImports(feature) }],
    },
  })),
);
