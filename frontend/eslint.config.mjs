import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    "playwright-report/**", // Exclude generated browser reports
    "test-results/**", // Exclude generated test artifacts
    "playwright/.cache/**", // Exclude browser cache
    "coverage/**", // Exclude generated coverage
    "node_modules/**", // Exclude installed dependencies
  ]),
]);

export default eslintConfig;
