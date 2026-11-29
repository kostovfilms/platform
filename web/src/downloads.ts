/** Direct Android download offered on the marketing site.
 *
 * Set VITE_ANDROID_APK_URL (plus version and size) at build time once a build
 * is hosted; while the URL is empty the download button stays hidden.
 */
export const ANDROID_APK = {
  url: import.meta.env.VITE_ANDROID_APK_URL ?? "",
  version: import.meta.env.VITE_ANDROID_APK_VERSION ?? "",
  size: import.meta.env.VITE_ANDROID_APK_SIZE ?? "",
};

/** Minimum Android the current Flutter toolchain targets (minSdk 24). */
export const ANDROID_MIN = "7.0";
