import { dirname } from "path";
import { fileURLToPath } from "url";
import { FlatCompat } from "@eslint/eslintrc";
import tanstack from "@tanstack/eslint-plugin-query";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const compat = new FlatCompat({
  baseDirectory: __dirname,
});

const eslintConfig = [
  // Next.js recommended configs
  ...compat.extends("next/core-web-vitals", "next/typescript"),

  // React Query linting
  {
    files: ["**/*.{ts,tsx}"],
    plugins: {
      "@tanstack/query": tanstack,
    },
    rules: {
      ...tanstack.configs.recommended.rules,
    },
  },
];

export default eslintConfig;
