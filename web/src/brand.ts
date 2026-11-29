/** Brand values injected at build time by brand/vite-plugin.ts (brand/brand.json + BRAND_* env). */
export interface Brand {
  slug: string;
  name: string;
  legalName: string;
  domain: string;
  urls: { site: string; h5: string; admin: string; api: string };
  emails: { support: string; privacy: string };
  colors: { primary: string; primaryBright: string; accent: string; background: string };
  media: { imageCdnHost: string };
  app: { displayName: string; iosBundleId: string; androidApplicationId: string };
}

declare const __BRAND__: Brand;

export const brand: Brand = __BRAND__;

/** Publishes the brand colours as CSS variables; stylesheets read `--brand-*`. */
export function applyBrandTheme(root: HTMLElement = document.documentElement): void {
  root.style.setProperty("--brand-primary", brand.colors.primary);
  root.style.setProperty("--brand-primary-bright", brand.colors.primaryBright);
  root.style.setProperty("--brand-accent", brand.colors.accent);
  root.style.setProperty("--brand-background", brand.colors.background);
}
