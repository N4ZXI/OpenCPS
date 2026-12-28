plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

val repoRoot = rootProject.projectDir.parentFile

android {
    namespace = "com.n4zxi.opencps"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.n4zxi.opencps"
        minSdk = 26
        targetSdk = 35
        versionCode = 120
        versionName = "1.2.0"
        ndk {
            abiFilters += listOf("arm64-v8a", "armeabi-v7a")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // Fixed signing key for every OpenCPS build (debug and release).
    // The same key is used on every computer, so a new APK installs over an
    // older one and keeps the app data (backups, saved files, data).
    // The keystore is public on purpose. Use it only for OpenCPS.
    signingConfigs {
        create("opencps") {
            storeFile = rootProject.file("keystore/opencps-release.jks")
            storePassword = "opencps"
            keyAlias = "opencps"
            keyPassword = "opencps"
        }
    }

    buildTypes {
        debug {
            signingConfig = signingConfigs.getByName("opencps")
        }
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("opencps")
        }
    }
}

chaquopy {
    defaultConfig {
        version = "3.11"
    }
}

dependencies {
    implementation("com.github.mik3y:usb-serial-for-android:3.8.1")
}

// Copy the shared Python program and web UI into the Android module before each build.
val syncPython by tasks.registering(Copy::class) {
    into(layout.projectDirectory.dir("src/main/python"))
    from(repoRoot) { include("app.py") }
    from(File(repoRoot, "radioforge")) {
        into("radioforge")
        exclude("**/__pycache__/**", "**/*.pyc")
    }
    from(File(repoRoot, "web")) { into("web") }
    from(File(repoRoot, "android/python")) { include("android_main.py") }
}

tasks.named("preBuild") {
    dependsOn(syncPython)
}

tasks.matching { it.name.startsWith("merge") && it.name.endsWith("PythonSources") }.configureEach {
    dependsOn(syncPython)
}
