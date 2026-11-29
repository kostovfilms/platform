// Shared Vite plugin: exposes brand/brand.json (plus BRAND_* env overrides)
// to every web client as the compile-time constant `__BRAND__`, and fills
// %BRAND_*% placeholders in HTML entry points.
//
// Override rule (identical in backend/app/brand.py and scripts/brand_sync.py):
// a JSON path such as `urls.site` or `app.iosBundleId` is overridden by the
// env variable BRAND_URLS_SITE / BRAND_APP_IOS_BUNDLE_ID.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

type Json = string | { [key: string]: Json };

const envKey = (path: string[]) =>
  "BRAND_" + path.map((p) => p.replace(/([a-z0-9])([A-Z])/g, "$1_$2").toUpperCase()).join("_");

function applyEnv(node: Json, path: string[], env: Record<string, string | undefined>): Json {
  if (typeof node === "string") return env[envKey(path)] || node;
  return Object.fromEntries(
    Object.entries(node).map(([key, value]) => [key, applyEnv(value, [...path, key], env)]),
  );
}

export function loadBrand(env: Record<string, string | undefined> = process.env) {
  const file = fileURLToPath(new URL("./brand.json", import.meta.url));
  return applyEnv(JSON.parse(readFileSync(file, "utf8")), [], env) as any;
}

const escapeHtml = (value: string) =>
  value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export function brandPlugin() {
  const brand = loadBrand();
  const icon = readFileSync(fileURLToPath(new URL("./assets/icon.svg", import.meta.url)), "utf8");
  const placeholders: Record<string, string> = {
    BRAND_NAME: brand.name,
    BRAND_LEGAL_NAME: brand.legalName,
    BRAND_DOMAIN: brand.domain,
    BRAND_SITE_URL: brand.urls.site,
    BRAND_H5_URL: brand.urls.h5,
    BRAND_SUPPORT_EMAIL: brand.emails.support,
    BRAND_PRIVACY_EMAIL: brand.emails.privacy,
    BRAND_SLUG: brand.slug,
    BRAND_COLOR_PRIMARY: brand.colors.primary,
    BRAND_COLOR_BACKGROUND: brand.colors.background,
  };
  return {
    name: "brand",
    config: () => ({ define: { __BRAND__: JSON.stringify(brand) } }),
    transformIndexHtml: {
      order: "pre" as const,
      handler: (html: string) =>
        html.replace(/%(BRAND_[A-Z0-9_]+)%/g, (match, key) =>
          key in placeholders ? escapeHtml(placeholders[key]) : match,
        ),
    },
    // The icon is served from memory so no brand artwork is copied into the apps.
    configureServer(server: any) {
      server.middlewares.use("/brand-icon.svg", (_req: any, res: any) => {
        res.setHeader("Content-Type", "image/svg+xml");
        res.end(icon);
      });
    },
    generateBundle(this: any) {
      this.emitFile({ type: "asset", fileName: "brand-icon.svg", source: icon });
    },
  };
}
