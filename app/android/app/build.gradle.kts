import groovy.json.JsonSlurper

// Brand values come from brand/brand.json at the repository root; a BRAND_*
// environment variable overrides the matching JSON value (see brand/README.md).
@Suppress("UNCHECKED_CAST")
val brandApp = (JsonSlurper().parse(rootProject.file("../../brand/brand.json")) as Map<String, Any>)["app"] as Map<String, String>

fun brandValue(env: String, key: String): String =
    System.getenv(env)?.takeIf { it.isNotEmpty() } ?: brandApp.getValue(key)

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

android {
    // Code namespace only; the published id is applicationId below.
    namespace = "app.platform.client"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        applicationId = brandValue("BRAND_APP_ANDROID_APPLICATION_ID", "androidApplicationId")
        manifestPlaceholders["appLabel"] = brandValue("BRAND_APP_DISPLAY_NAME", "displayName")
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    buildTypes {
        release {
            // TODO: Add your own signing config for the release build.
            // Signing with the debug keys for now, so `flutter run --release` works.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
