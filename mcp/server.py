#!/usr/bin/env python3
"""
MCP (Model Context Protocol) server for AutoAPK v2.
Exposes:
- Flexible static APK inspection (local file in workspace/input/ OR direct/F-Droid/Play Store URL)
- Offline Kotlin + Jetpack Compose app scaffolding with pre-bundled spring motion, Android haptics,
  Material Icons Extended, Lottie Compose, Edge-to-Edge, Adaptive Vector Icon, and Splash Screen
- Full-stack (Kotlin/Compose + FastAPI + PostgreSQL 18) app scaffolding
"""

import json
import re
import subprocess
import sys
from pathlib import Path

try:
    from mcp.server.mcpserver import MCPServer as FastMCP  # type: ignore
except ImportError:
    from mcp.server.fastmcp import FastMCP  # type: ignore

sys.path.insert(0, "/app/router")
import inspect_apk as apk_router  # noqa: E402

WORK_DIR = Path("/work")
INPUT_DIR = WORK_DIR / "input"
ANALYSIS_DIR = WORK_DIR / "analysis"
APPS_DIR = WORK_DIR / "apps"
SUPPORTED_EXTS = {".apk", ".apks", ".xapk", ".apkm"}

mcp = FastMCP("autoapk")


def _safe_resolve(base: Path, relative: str) -> Path:
    resolved = (base / relative).resolve()
    base_resolved = base.resolve()
    if resolved != base_resolved and base_resolved not in resolved.parents:
        raise ValueError("Path traversal detected.")
    return resolved


def _validate_names(app_name: str, package_name: str) -> str | None:
    if not re.match(r"^[A-Za-z0-9_-]+$", app_name):
        return "Error: app_name must only contain letters, numbers, hyphens, or underscores."
    if not re.match(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$", package_name):
        return "Error: package_name must be a valid Java/Kotlin package (e.g. com.example.myapp)."
    return None


def _write_adaptive_icons_and_theme(res_dir: Path) -> None:
    drawable_dir = res_dir / "drawable"
    mipmap_dir = res_dir / "mipmap-anydpi-v26"
    values_dir = res_dir / "values"
    drawable_dir.mkdir(parents=True, exist_ok=True)
    mipmap_dir.mkdir(parents=True, exist_ok=True)
    values_dir.mkdir(parents=True, exist_ok=True)

    (values_dir / "themes.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.AutoAPK.App" parent="android:Theme.Material.Light.NoActionBar" />

    <style name="Theme.AutoAPK.Starting" parent="Theme.SplashScreen">
        <item name="windowSplashScreenBackground">#0F1117</item>
        <item name="windowSplashScreenAnimatedIcon">@drawable/ic_launcher_foreground</item>
        <item name="postSplashScreenTheme">@style/Theme.AutoAPK.App</item>
    </style>
</resources>
""",
        encoding="utf-8",
    )

    adaptive_xml = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
    <monochrome android:drawable="@drawable/ic_launcher_monochrome" />
</adaptive-icon>
"""
    (mipmap_dir / "ic_launcher.xml").write_text(adaptive_xml, encoding="utf-8")
    (mipmap_dir / "ic_launcher_round.xml").write_text(adaptive_xml, encoding="utf-8")

    (drawable_dir / "ic_launcher_background.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#0F1117"
        android:pathData="M0,0h108v108h-108z" />
    <path
        android:fillColor="#1A2234"
        android:pathData="M54,12 A42,42 0 1,0 54,96 A42,42 0 1,0 54,12 Z" />
</vector>
""",
        encoding="utf-8",
    )

    # Geometric foreground mark strictly inside the 24..84 safe zone
    (drawable_dir / "ic_launcher_foreground.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#38BDF8"
        android:pathData="M54,28 L76,66 L62,66 L54,52 L46,66 L32,66 Z" />
    <path
        android:fillColor="#F8FAFC"
        android:pathData="M48,72 L60,72 L54,82 Z" />
</vector>
""",
        encoding="utf-8",
    )

    (drawable_dir / "ic_launcher_monochrome.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M54,28 L76,66 L62,66 L54,52 L46,66 L32,66 Z" />
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M48,72 L60,72 L54,82 Z" />
</vector>
""",
        encoding="utf-8",
    )


def _write_ui_feedback(ui_dir: Path, package_name: str) -> None:
    ui_dir.mkdir(parents=True, exist_ok=True)
    (ui_dir / "UiFeedback.kt").write_text(
        f"""package {package_name}.ui

import android.os.Build
import android.view.HapticFeedbackConstants
import android.view.View
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.composed
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalView

/**
 * Material 3 Expressive spring physics presets.
 * Prefer these over fixed-duration linear tweens for tactile, responsive motion.
 */
object ExpressiveMotion {{
    val bouncySpring = spring<Float>(
        dampingRatio = Spring.DampingRatioMediumBouncy,
        stiffness = Spring.StiffnessMedium,
    )
    val snappySpring = spring<Float>(
        dampingRatio = Spring.DampingRatioNoBouncy,
        stiffness = Spring.StiffnessMediumLow,
    )
    val gentleSpring = spring<Float>(
        dampingRatio = Spring.DampingRatioLowBouncy,
        stiffness = Spring.StiffnessLow,
    )
}}

/**
 * API-safe Android haptic feedback controller.
 * Uses native View.performHapticFeedback constants with clean fallbacks down to API 26.
 */
class AppHaptics(private val view: View) {{
    fun tap() {{
        view.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
    }}

    fun tick() {{
        view.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
    }}

    fun toggleOn() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {{
            HapticFeedbackConstants.TOGGLE_ON
        }} else {{
            HapticFeedbackConstants.CLOCK_TICK
        }}
        view.performHapticFeedback(code)
    }}

    fun toggleOff() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {{
            HapticFeedbackConstants.TOGGLE_OFF
        }} else {{
            HapticFeedbackConstants.KEYBOARD_TAP
        }}
        view.performHapticFeedback(code)
    }}

    fun confirm() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {{
            HapticFeedbackConstants.CONFIRM
        }} else {{
            HapticFeedbackConstants.KEYBOARD_TAP
        }}
        view.performHapticFeedback(code)
    }}

    fun reject() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {{
            HapticFeedbackConstants.REJECT
        }} else {{
            HapticFeedbackConstants.LONG_PRESS
        }}
        view.performHapticFeedback(code)
    }}
}}

@Composable
fun rememberAppHaptics(): AppHaptics {{
    val view = LocalView.current
    return remember(view) {{ AppHaptics(view) }}
}}

/**
 * Hardware-accelerated spring press modifier using graphicsLayer (zero recomposition jank).
 */
fun Modifier.bouncyClick(
    enabled: Boolean = true,
    pressedScale: Float = 0.95f,
    onClick: () -> Unit,
): Modifier = composed {{
    val interactionSource = remember {{ MutableInteractionSource() }}
    val isPressed by interactionSource.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (isPressed && enabled) pressedScale else 1f,
        animationSpec = ExpressiveMotion.bouncySpring,
        label = "bouncy_click_scale",
    )
    this
        .graphicsLayer {{
            scaleX = scale
            scaleY = scale
        }}
        .clickable(
            interactionSource = interactionSource,
            indication = null,
            enabled = enabled,
            onClick = onClick,
        )
}}
""",
        encoding="utf-8",
    )


def _write_android_project(
    android_dir: Path,
    app_name: str,
    package_name: str,
    api_base_url: str | None = None,
) -> None:
    pkg_path = Path(*package_name.split("."))
    src_dir = android_dir / "app" / "src" / "main" / "java" / pkg_path
    res_dir = android_dir / "app" / "src" / "main" / "res"
    src_dir.mkdir(parents=True, exist_ok=True)
    _write_adaptive_icons_and_theme(res_dir)
    _write_ui_feedback(src_dir / "ui", package_name)

    (android_dir / "gradle.properties").write_text(
        """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
""",
        encoding="utf-8",
    )

    (android_dir / "settings.gradle.kts").write_text(
        f"""pluginManagement {{
    repositories {{
        google()
        mavenCentral()
        gradlePluginPortal()
    }}
}}
dependencyResolutionManagement {{
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {{
        google()
        mavenCentral()
    }}
}}
rootProject.name = "{app_name}"
include(":app")
""",
        encoding="utf-8",
    )

    (android_dir / "build.gradle.kts").write_text(
        """plugins {
    id("com.android.application") version "8.9.1" apply false
    id("org.jetbrains.kotlin.android") version "2.1.20" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.1.20" apply false
}
""",
        encoding="utf-8",
    )

    build_config_line = (
        f'        buildConfigField("String", "API_BASE_URL", "\\"{api_base_url}\\"")'
        if api_base_url
        else ""
    )
    extra_deps = (
        """    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")"""
        if api_base_url
        else ""
    )

    (android_dir / "app" / "proguard-rules.pro").write_text(
        """# AutoAPK R8 rules — keep Compose, SplashScreen, OkHttp, and Lottie safe
-dontwarn okhttp3.**
-dontwarn okio.**
-keepattributes *Annotation*,Signature,InnerClasses,EnclosingMethod
""",
        encoding="utf-8",
    )

    (android_dir / "app" / "build.gradle.kts").write_text(
        f"""plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}}

val autoApkKeystore: String? = project.findProperty("AUTOAPK_KEYSTORE") as String?
val autoApkStorePass: String? = project.findProperty("AUTOAPK_STORE_PASSWORD") as String?
val autoApkKeyAlias: String? = project.findProperty("AUTOAPK_KEY_ALIAS") as String?
val autoApkKeyPass: String? = project.findProperty("AUTOAPK_KEY_PASSWORD") as String?
val hasReleaseSigning = !autoApkKeystore.isNullOrBlank() && file(autoApkKeystore).exists()

android {{
    namespace = "{package_name}"
    compileSdk = 36

    defaultConfig {{
        applicationId = "{package_name}"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
{build_config_line}
    }}

    signingConfigs {{
        if (hasReleaseSigning) {{
            create("release") {{
                storeFile = file(autoApkKeystore!!)
                storePassword = autoApkStorePass
                keyAlias = autoApkKeyAlias
                keyPassword = autoApkKeyPass
            }}
        }}
    }}

    buildTypes {{
        release {{
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
            if (hasReleaseSigning) {{
                signingConfig = signingConfigs.getByName("release")
            }}
        }}
    }}

    packaging {{
        jniLibs {{
            useLegacyPackaging = false
        }}
    }}

    buildFeatures {{
        compose = true
        buildConfig = true
    }}

    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}

    kotlinOptions {{
        jvmTarget = "17"
    }}
}}

dependencies {{
    implementation(platform("androidx.compose:compose-bom:2025.04.01"))
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.core:core-splashscreen:1.2.0")
    implementation("com.airbnb.android:lottie-compose:6.6.7")
{extra_deps}
}}
""",
        encoding="utf-8",
    )

    internet_perm = (
        '    <uses-permission android:name="android.permission.INTERNET" />\n'
        if api_base_url
        else ""
    )
    cleartext_attr = (
        '\n        android:usesCleartextTraffic="true"'
        if api_base_url
        else ""
    )

    (android_dir / "app" / "src" / "main" / "AndroidManifest.xml").write_text(
        f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
{internet_perm}    <application
        android:label="{app_name}"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:theme="@style/Theme.AutoAPK.Starting"
        android:allowBackup="true"
        android:supportsRtl="true"{cleartext_attr}>
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
        encoding="utf-8",
    )

    if api_base_url:
        main_activity = f"""package {package_name}

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.CloudDone
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import {package_name}.ui.bouncyClick
import {package_name}.ui.rememberAppHaptics
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request

class MainActivity : ComponentActivity() {{
    override fun onCreate(savedInstanceState: Bundle?) {{
        installSplashScreen()
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {{
            MaterialTheme(
                colorScheme = darkColorScheme(
                    primary = Color(0xFF38BDF8),
                    background = Color(0xFF0F1117),
                    surface = Color(0xFF171B26),
                ),
            ) {{
                BackendHealthScreen()
            }}
        }}
    }}
}}

@Composable
fun BackendHealthScreen() {{
    val scope = rememberCoroutineScope()
    val haptics = rememberAppHaptics()
    val client = remember {{ OkHttpClient() }}
    var statusText by remember {{ mutableStateOf("API URL: ${{BuildConfig.API_BASE_URL}}") }}

    Scaffold(containerColor = MaterialTheme.colorScheme.background) {{ innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {{
            Icon(
                imageVector = Icons.Rounded.CloudDone,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.primary,
                modifier = Modifier.size(48.dp),
            )
            Spacer(modifier = Modifier.height(16.dp))
            Text(text = "{app_name}", style = MaterialTheme.typography.headlineMedium)
            Spacer(modifier = Modifier.height(12.dp))
            Text(
                text = statusText,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onBackground.copy(alpha = 0.78f),
            )
            Spacer(modifier = Modifier.height(24.dp))
            Surface(
                shape = RoundedCornerShape(16.dp),
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.bouncyClick {{
                    haptics.tap()
                    scope.launch {{
                        statusText = "Checking backend..."
                        val result = withContext(Dispatchers.IO) {{
                            try {{
                                val req = Request.Builder()
                                    .url("${{BuildConfig.API_BASE_URL}}/health")
                                    .build()
                                client.newCall(req).execute().use {{ resp ->
                                    Pair(resp.isSuccessful, "HTTP ${{resp.code}}: ${{resp.body?.string() ?: ""}}")
                                }}
                            }} catch (e: Exception) {{
                                Pair(false, "Error: ${{e.message}}")
                            }}
                        }}
                        statusText = result.second
                        if (result.first) haptics.confirm() else haptics.reject()
                    }}
                }},
            ) {{
                Text(
                    text = "Ping FastAPI Backend",
                    color = Color(0xFF081018),
                    style = MaterialTheme.typography.labelLarge,
                    modifier = Modifier.padding(horizontal = 24.dp, vertical = 14.dp),
                )
            }}
        }}
    }}
}}
"""
    else:
        main_activity = f"""package {package_name}

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Bolt
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import {package_name}.ui.bouncyClick
import {package_name}.ui.rememberAppHaptics

class MainActivity : ComponentActivity() {{
    override fun onCreate(savedInstanceState: Bundle?) {{
        installSplashScreen()
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {{
            MaterialTheme(
                colorScheme = darkColorScheme(
                    primary = Color(0xFF38BDF8),
                    background = Color(0xFF0F1117),
                    surface = Color(0xFF171B26),
                ),
            ) {{
                val haptics = rememberAppHaptics()
                var taps by remember {{ mutableIntStateOf(0) }}
                Scaffold(containerColor = MaterialTheme.colorScheme.background) {{ innerPadding ->
                    Column(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(innerPadding)
                            .padding(24.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center,
                    ) {{
                        Icon(
                            imageVector = Icons.Rounded.Bolt,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.size(48.dp),
                        )
                        Spacer(modifier = Modifier.height(16.dp))
                        Text(text = "{app_name}", style = MaterialTheme.typography.headlineMedium)
                        Spacer(modifier = Modifier.height(20.dp))
                        Surface(
                            shape = RoundedCornerShape(16.dp),
                            color = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.bouncyClick {{
                                taps += 1
                                haptics.toggleOn()
                            }},
                        ) {{
                            Text(
                                text = "Tactile Tap ($taps)",
                                color = Color(0xFF081018),
                                style = MaterialTheme.typography.labelLarge,
                                modifier = Modifier.padding(horizontal = 24.dp, vertical = 14.dp),
                            )
                        }}
                    }}
                }}
            }}
        }}
    }}
}}
"""

    (src_dir / "MainActivity.kt").write_text(main_activity, encoding="utf-8")


def _write_backend_project(backend_dir: Path, app_name: str) -> None:
    app_pkg = backend_dir / "app"
    app_pkg.mkdir(parents=True, exist_ok=True)
    db_name = re.sub(r"[^a-z0-9_]", "_", app_name.lower())

    (backend_dir / "requirements.txt").write_text(
        """fastapi>=0.115.0
uvicorn[standard]>=0.32.0
sqlalchemy>=2.0.36
psycopg[binary]>=3.2.0
pydantic-settings>=2.6.0
""",
        encoding="utf-8",
    )

    (backend_dir / "Dockerfile").write_text(
        """FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
""",
        encoding="utf-8",
    )

    (backend_dir / ".env.example").write_text(
        f"""POSTGRES_USER=appuser
POSTGRES_PASSWORD=change_me_in_production
POSTGRES_DB={db_name}
DATABASE_URL=postgresql+psycopg://appuser:change_me_in_production@db:5432/{db_name}
JWT_SECRET=replace_with_a_long_random_secret
""",
        encoding="utf-8",
    )

    # PostgreSQL 18 mounts data at /var/lib/postgresql
    (backend_dir / "docker-compose.yml").write_text(
        f"""services:
  db:
    image: postgres:18
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${{POSTGRES_USER:-appuser}}
      POSTGRES_PASSWORD: ${{POSTGRES_PASSWORD:-change_me_in_production}}
      POSTGRES_DB: ${{POSTGRES_DB:-{db_name}}}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U ${{POSTGRES_USER:-appuser}} -d ${{POSTGRES_DB:-{db_name}}}"]
      interval: 5s
      timeout: 5s
      retries: 10

  api:
    build: .
    restart: unless-stopped
    env_file:
      - path: .env
        required: false
    environment:
      DATABASE_URL: ${{DATABASE_URL:-postgresql+psycopg://appuser:change_me_in_production@db:5432/{db_name}}}
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy

volumes:
  pgdata:
""",
        encoding="utf-8",
    )

    (app_pkg / "__init__.py").write_text("", encoding="utf-8")

    (app_pkg / "db.py").write_text(
        """import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://appuser:change_me_in_production@db:5432/appdb",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
""",
        encoding="utf-8",
    )

    (app_pkg / "models.py").write_text(
        """from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    notes: Mapped[str] = mapped_column(String(500), default="")
""",
        encoding="utf-8",
    )

    (app_pkg / "main.py").write_text(
        f"""from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import Item


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="{app_name} API", lifespan=lifespan)


class ItemCreate(BaseModel):
    title: str
    notes: str = ""


class ItemOut(BaseModel):
    id: int
    title: str
    notes: str

    model_config = {{"from_attributes": True}}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {{"status": "ok", "service": "{app_name}", "db": "connected"}}


@app.get("/items", response_model=list[ItemOut])
def list_items(db: Session = Depends(get_db)):
    return db.query(Item).order_by(Item.id.desc()).all()


@app.post("/items", response_model=ItemOut)
def create_item(payload: ItemCreate, db: Session = Depends(get_db)):
    item = Item(title=payload.title, notes=payload.notes)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item
""",
        encoding="utf-8",
    )


@mcp.tool()
def list_workspace_apks() -> list[str]:
    """List all APK and split-APK archives (.apk, .apks, .xapk, .apkm) in workspace/input/."""
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(
        p.name for p in INPUT_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )


@mcp.tool()
def inspect_apk(source: str, decompile: bool = True) -> str:
    """
    Auto-detect an APK's framework (Java/Kotlin, Flutter, React Native, Unity, Xamarin)
    and run static inspection into workspace/analysis/<app_name>/.
    Accepts either a filename in workspace/input/ OR a direct / F-Droid / Play Store URL.
    """
    if source.startswith(("http://", "https://")):
        try:
            apk_path = apk_router.download_to_input(source, INPUT_DIR)
        except Exception as exc:
            return json.dumps({"error": str(exc)})
    else:
        apk_path = _safe_resolve(INPUT_DIR, source)
        if not apk_path.is_file():
            return json.dumps({"error": f"File not found in workspace/input/: {source}"})

    out_dir = ANALYSIS_DIR / apk_path.stem
    report = apk_router.run_pipeline(apk_path, out_dir, decompile=decompile)
    return json.dumps(report, indent=2)


@mcp.tool()
def read_analysis_file(app_name: str, relative_path: str, start_line: int = 1, max_lines: int = 200) -> str:
    """
    Read a specific file from workspace/analysis/<app_name>/ (e.g. SUMMARY.md or resources/AndroidManifest.xml).
    """
    app_dir = _safe_resolve(ANALYSIS_DIR, app_name)
    target = _safe_resolve(app_dir, relative_path)
    if not target.is_file():
        return f"Error: File not found: {relative_path}"

    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    start_idx = max(0, start_line - 1)
    end_idx = min(len(lines), start_idx + max_lines)
    snippet = "\n".join(f"{i + 1}: {line}" for i, line in enumerate(lines[start_idx:end_idx], start=start_idx))
    return f"--- {relative_path} (lines {start_idx + 1}-{end_idx} of {len(lines)}) ---\n{snippet}"


@mcp.tool()
def search_decompiled_code(app_name: str, query: str, max_results: int = 30) -> str:
    """
    Search decompiled source and manifest files inside workspace/analysis/<app_name>/ using ripgrep.
    """
    app_dir = _safe_resolve(ANALYSIS_DIR, app_name)
    if not app_dir.is_dir():
        return f"Error: Analysis folder not found for '{app_name}'. Run inspect_apk first."

    proc = subprocess.run(
        ["rg", "-n", "--max-count", "5", "--fixed-strings", query, str(app_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    matches = proc.stdout.splitlines()[:max_results]
    if not matches:
        return f"No matches found for '{query}' in {app_name}."
    return "\n".join(matches)


@mcp.tool()
def scaffold_android_app(app_name: str, package_name: str = "com.example.myapp") -> str:
    """
    Create a standalone offline Kotlin + Jetpack Compose Android project in workspace/apps/<app_name>/
    with pre-bundled UiFeedback.kt (spring motion + Android haptics), Material Icons Extended,
    Lottie Compose, Edge-to-Edge, Adaptive Vector Icon, and Splash Screen.
    """
    err = _validate_names(app_name, package_name)
    if err:
        return err

    project_dir = _safe_resolve(APPS_DIR, app_name)
    if project_dir.exists():
        return f"Error: Project directory already exists: workspace/apps/{app_name}"

    _write_android_project(project_dir, app_name, package_name, api_base_url=None)
    return (
        f"Scaffolded offline Kotlin/Compose app at workspace/apps/{app_name} "
        f"(package: {package_name}) with UiFeedback.kt, Adaptive Icon, and Splash Screen.\n"
        f"Next: read skills/android-ui-craft/SKILL.md and skills/logo-design/SKILL.md, "
        f"write DESIGN.md, customize the logo & UI, then build with:\n"
        f"docker compose run --rm builder /app/scripts/build_apk.sh {app_name}"
    )


@mcp.tool()
def scaffold_fullstack_app(
    app_name: str,
    package_name: str = "com.example.myapp",
    api_base_url: str = "http://10.0.2.2:8000",
) -> str:
    """
    Create a complete full-stack app in workspace/apps/<app_name>/ containing:
    - android/: Kotlin + Compose client with UiFeedback.kt (spring motion + haptics),
      Adaptive Icon, Splash Screen, Material Icons Extended, Lottie, and BuildConfig.API_BASE_URL
    - backend/: Self-hosted FastAPI + PostgreSQL 18 Docker stack
    - SPEC.md: Feature and API contract template
    """
    err = _validate_names(app_name, package_name)
    if err:
        return err

    app_root = _safe_resolve(APPS_DIR, app_name)
    if app_root.exists():
        return f"Error: Project directory already exists: workspace/apps/{app_name}"

    _write_android_project(app_root / "android", app_name, package_name, api_base_url=api_base_url)
    _write_backend_project(app_root / "backend", app_name)

    (app_root / "SPEC.md").write_text(
        f"""# {app_name} — Full-Stack Specification

## 1. Core Features & User Flows
- [ ] Describe original screens, navigation, and user value.

## 2. Database Schema (PostgreSQL 18)
- `items(id, title, notes)` — extend `backend/app/models.py` with your domain tables.

## 3. REST API Contract (FastAPI)
- `GET /health` — verifies FastAPI + PostgreSQL connectivity
- `GET /items` — list records
- `POST /items` — create a record

## 4. Run & Deploy
- Start backend locally: `cd workspace/apps/{app_name}/backend && docker compose up --build`
- Build Android APK: `docker compose run --rm builder /app/scripts/build_apk.sh {app_name}`
- For testing on a real phone over Wi-Fi, update `API_BASE_URL` in `android/app/build.gradle.kts` to `http://<YOUR_LAPTOP_LAN_IP>:8000` (or your deployed HTTPS domain) and rebuild the APK.
""",
        encoding="utf-8",
    )

    return (
        f"Scaffolded full-stack app at workspace/apps/{app_name}/ (android/ + backend/ + SPEC.md).\n"
        f"1. Read skills/android-ui-craft/SKILL.md + skills/logo-design/SKILL.md and write DESIGN.md\n"
        f"2. Start FastAPI + Postgres 18: cd workspace/apps/{app_name}/backend && docker compose up --build\n"
        f"3. Compile Android APK: docker compose run --rm builder /app/scripts/build_apk.sh {app_name}"
    )




def _write_webgame_project(
    project_dir: Path,
    app_name: str,
    package_name: str,
    orientation: str = "portrait",
) -> None:
    pkg_path = Path(*package_name.split("."))
    src_dir = project_dir / "app" / "src" / "main" / "java" / pkg_path
    res_dir = project_dir / "app" / "src" / "main" / "res"
    web_dir = project_dir / "app" / "src" / "main" / "assets" / "web"
    src_dir.mkdir(parents=True, exist_ok=True)
    web_dir.mkdir(parents=True, exist_ok=True)

    _write_adaptive_icons_and_theme(res_dir)

    screen_orientation = "sensorLandscape" if orientation.lower() == "landscape" else "portrait"

    (project_dir / "gradle.properties").write_text(
        """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
""",
        encoding="utf-8",
    )

    (project_dir / "settings.gradle.kts").write_text(
        f"""pluginManagement {{
    repositories {{
        google()
        mavenCentral()
        gradlePluginPortal()
    }}
}}
dependencyResolutionManagement {{
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {{
        google()
        mavenCentral()
    }}
}}
rootProject.name = "{app_name}"
include(":app")
""",
        encoding="utf-8",
    )

    (project_dir / "build.gradle.kts").write_text(
        """plugins {
    id("com.android.application") version "8.9.1" apply false
    id("org.jetbrains.kotlin.android") version "2.1.20" apply false
}
""",
        encoding="utf-8",
    )

    (project_dir / "app" / "proguard-rules.pro").write_text(
        """# Keep JS bridge methods for AndroidHaptics
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}
-keepattributes *Annotation*,Signature,InnerClasses,EnclosingMethod
""",
        encoding="utf-8",
    )

    (project_dir / "app" / "build.gradle.kts").write_text(
        f"""plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}}

val autoApkKeystore: String? = project.findProperty("AUTOAPK_KEYSTORE") as String?
val autoApkStorePass: String? = project.findProperty("AUTOAPK_STORE_PASSWORD") as String?
val autoApkKeyAlias: String? = project.findProperty("AUTOAPK_KEY_ALIAS") as String?
val autoApkKeyPass: String? = project.findProperty("AUTOAPK_KEY_PASSWORD") as String?
val hasReleaseSigning = !autoApkKeystore.isNullOrBlank() && file(autoApkKeystore).exists()

android {{
    namespace = "{package_name}"
    compileSdk = 36

    defaultConfig {{
        applicationId = "{package_name}"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
    }}

    signingConfigs {{
        if (hasReleaseSigning) {{
            create("release") {{
                storeFile = file(autoApkKeystore!!)
                storePassword = autoApkStorePass
                keyAlias = autoApkKeyAlias
                keyPassword = autoApkKeyPass
            }}
        }}
    }}

    buildTypes {{
        release {{
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
            if (hasReleaseSigning) {{
                signingConfig = signingConfigs.getByName("release")
            }}
        }}
    }}

    packaging {{
        jniLibs {{
            useLegacyPackaging = false
        }}
    }}

    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}

    kotlinOptions {{
        jvmTarget = "17"
    }}
}}

dependencies {{
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-ktx:1.10.1")
    implementation("androidx.webkit:webkit:1.12.1")
    implementation("androidx.core:core-splashscreen:1.2.0")
}}
""",
        encoding="utf-8",
    )

    (project_dir / "app" / "src" / "main" / "AndroidManifest.xml").write_text(
        f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:label="{app_name}"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:theme="@style/Theme.AutoAPK.Starting"
        android:hardwareAccelerated="true"
        android:allowBackup="true"
        android:supportsRtl="true">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:screenOrientation="{screen_orientation}"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
        encoding="utf-8",
    )

    (src_dir / "MainActivity.kt").write_text(
        f"""package {package_name}

import android.annotation.SuppressLint
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.view.HapticFeedbackConstants
import android.view.View
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.webkit.WebViewAssetLoader

class AndroidHapticsBridge(private val view: View) {{
    private fun fire(code: Int) {{
        view.post {{ view.performHapticFeedback(code) }}
    }}

    @JavascriptInterface
    fun tap() = fire(HapticFeedbackConstants.KEYBOARD_TAP)

    @JavascriptInterface
    fun tick() = fire(HapticFeedbackConstants.CLOCK_TICK)

    @JavascriptInterface
    fun toggleOn() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {{
            HapticFeedbackConstants.TOGGLE_ON
        }} else {{
            HapticFeedbackConstants.CLOCK_TICK
        }}
        fire(code)
    }}

    @JavascriptInterface
    fun toggleOff() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {{
            HapticFeedbackConstants.TOGGLE_OFF
        }} else {{
            HapticFeedbackConstants.KEYBOARD_TAP
        }}
        fire(code)
    }}

    @JavascriptInterface
    fun confirm() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {{
            HapticFeedbackConstants.CONFIRM
        }} else {{
            HapticFeedbackConstants.KEYBOARD_TAP
        }}
        fire(code)
    }}

    @JavascriptInterface
    fun reject() {{
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {{
            HapticFeedbackConstants.REJECT
        }} else {{
            HapticFeedbackConstants.LONG_PRESS
        }}
        fire(code)
    }}
}}

class MainActivity : ComponentActivity() {{
    private lateinit var webView: WebView

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {{
        installSplashScreen()
        super.onCreate(savedInstanceState)

        WindowCompat.setDecorFitsSystemWindows(window, false)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        hideSystemBars()

        val assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        webView = WebView(this).apply {{
            setBackgroundColor(Color.parseColor("#0B0D12"))
            overScrollMode = View.OVER_SCROLL_NEVER
            isHorizontalScrollBarEnabled = false
            isVerticalScrollBarEnabled = false
            setLayerType(View.LAYER_TYPE_HARDWARE, null)

            settings.apply {{
                javaScriptEnabled = true
                domStorageEnabled = true
                databaseEnabled = true
                mediaPlaybackRequiresUserGesture = false
                cacheMode = WebSettings.LOAD_DEFAULT
                allowFileAccess = false
                allowContentAccess = false
            }}

            addJavascriptInterface(AndroidHapticsBridge(this), "AndroidHaptics")

            webViewClient = object : WebViewClient() {{
                override fun shouldInterceptRequest(
                    view: WebView,
                    request: WebResourceRequest,
                ): WebResourceResponse? = assetLoader.shouldInterceptRequest(request.url)
            }}
        }}

        setContentView(webView)
        webView.loadUrl("https://appassets.androidplatform.net/assets/web/index.html")
    }}

    private fun hideSystemBars() {{
        val controller = WindowInsetsControllerCompat(window, window.decorView)
        controller.systemBarsBehavior =
            WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        controller.hide(WindowInsetsCompat.Type.systemBars())
    }}

    override fun onWindowFocusChanged(hasFocus: Boolean) {{
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) hideSystemBars()
    }}

    override fun onPause() {{
        super.onPause()
        webView.onPause()
    }}

    override fun onResume() {{
        super.onResume()
        webView.onResume()
    }}

    override fun onDestroy() {{
        webView.destroy()
        super.onDestroy()
    }}
}}
""",
        encoding="utf-8",
    )

    (web_dir / "index.html").write_text(
        f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <title>{app_name}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body, canvas {{
      width: 100%; height: 100%; overflow: hidden;
      background: #0B0D12; color: #F8FAFC;
      font-family: system-ui, -apple-system, sans-serif;
      touch-action: none; user-select: none; -webkit-user-select: none;
    }}
    #hud {{
      position: fixed; top: env(safe-area-inset-top, 24px); left: 0; right: 0;
      display: flex; justify-content: space-between; padding: 16px 24px;
      pointer-events: none; font-weight: 700; letter-spacing: 0.04em;
    }}
  </style>
</head>
<body>
  <div id="hud"><span>{app_name}</span><span id="score">SCORE 0</span></div>
  <canvas id="game"></canvas>
  <script>
    const canvas = document.getElementById('game');
    const ctx = canvas.getContext('2d');
    const scoreEl = document.getElementById('score');
    let dpr = Math.min(window.devicePixelRatio || 1, 2);
    let w = 0, h = 0, score = 0;
    const target = {{ x: 0.5, y: 0.5, r: 34, pulse: 0 }};

    function resize() {{
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth; h = window.innerHeight;
      canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }}
    window.addEventListener('resize', resize);
    resize();

    canvas.addEventListener('pointerdown', (e) => {{
      const dx = e.clientX - target.x * w;
      const dy = e.clientY - target.y * h;
      if (Math.hypot(dx, dy) <= target.r + 24) {{
        score += 1;
        scoreEl.textContent = 'SCORE ' + score;
        target.x = 0.2 + Math.random() * 0.6;
        target.y = 0.25 + Math.random() * 0.55;
        target.pulse = 1;
        window.AndroidHaptics?.tick();
      }} else {{
        window.AndroidHaptics?.tap();
      }}
    }});

    function loop() {{
      ctx.fillStyle = '#0B0D12';
      ctx.fillRect(0, 0, w, h);
      target.pulse *= 0.88;
      const cx = target.x * w, cy = target.y * h;
      const rad = target.r * (1 + target.pulse * 0.35);
      const grad = ctx.createRadialGradient(cx, cy, 4, cx, cy, rad * 2.1);
      grad.addColorStop(0, 'rgba(56, 189, 248, 0.55)');
      grad.addColorStop(1, 'rgba(56, 189, 248, 0)');
      ctx.fillStyle = grad;
      ctx.beginPath(); ctx.arc(cx, cy, rad * 2.1, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#38BDF8';
      ctx.beginPath(); ctx.arc(cx, cy, rad, 0, Math.PI * 2); ctx.fill();
      requestAnimationFrame(loop);
    }}
    requestAnimationFrame(loop);
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )


def _write_godot_project(
    game_dir: Path,
    game_name: str,
    package_name: str,
    mode: str = "2d",
    orientation: str = "portrait",
) -> None:
    (game_dir / "scenes").mkdir(parents=True, exist_ok=True)
    (game_dir / "scripts").mkdir(parents=True, exist_ok=True)
    (game_dir / "assets" / "sprites").mkdir(parents=True, exist_ok=True)
    (game_dir / "assets" / "models").mkdir(parents=True, exist_ok=True)
    (game_dir / "assets" / "audio").mkdir(parents=True, exist_ok=True)

    is_landscape = orientation.lower() == "landscape"
    vw, vh = (1280, 720) if is_landscape else (720, 1280)
    godot_orient = 0 if is_landscape else 1
    renderer = "mobile"

    (game_dir / "icon.svg").write_text(
        """<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
  <rect width="128" height="128" rx="28" fill="#0F1117"/>
  <circle cx="64" cy="64" r="44" fill="#1A2234"/>
  <polygon points="64,30 92,80 74,80 64,62 54,80 36,80" fill="#38BDF8"/>
  <polygon points="56,86 72,86 64,98" fill="#F8FAFC"/>
</svg>
""",
        encoding="utf-8",
    )

    (game_dir / "project.godot").write_text(
        f"""; AutoAPK Godot 4 Starter Project
config_version=5

[application]
config/name="{game_name}"
run/main_scene="res://scenes/Main.tscn"
config/features=PackedStringArray("4.4", "Mobile")
config/icon="res://icon.svg"

[display]
window/size/viewport_width={vw}
window/size/viewport_height={vh}
window/handheld/orientation={godot_orient}
window/stretch/mode="canvas_items"
window/stretch/aspect="expand"

[input_devices]
pointing/emulate_touch_from_mouse=true
pointing/emulate_mouse_from_touch=true

[rendering]
renderer/rendering_method="{renderer}"
renderer/rendering_method.mobile="{renderer}"
textures/vram_compression/import_etc2_astc=true
""",
        encoding="utf-8",
    )

    (game_dir / "scenes" / "Main.tscn").write_text(
        f"""[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/Main.gd" id="1"]

[node name="Main" type="Control"]
layout_mode = 3
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
grow_horizontal = 2
grow_vertical = 2
script = ExtResource("1")

[node name="Background" type="ColorRect" parent="."]
layout_mode = 1
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
color = Color(0.0588, 0.0667, 0.0902, 1)

[node name="CenterBox" type="VBoxContainer" parent="."]
layout_mode = 1
anchors_preset = 8
anchor_left = 0.5
anchor_top = 0.5
anchor_right = 0.5
anchor_bottom = 0.5
offset_left = -220.0
offset_top = -120.0
offset_right = 220.0
offset_bottom = 120.0
alignment = 1
theme_override_constants/separation = 24

[node name="Title" type="Label" parent="CenterBox"]
layout_mode = 2
text = "{game_name}"
horizontal_alignment = 1
theme_override_font_sizes/font_size = 42

[node name="ScoreLabel" type="Label" parent="CenterBox"]
layout_mode = 2
text = "Tap to play — Score: 0"
horizontal_alignment = 1
theme_override_font_sizes/font_size = 24

[node name="ActionButton" type="Button" parent="CenterBox"]
custom_minimum_size = Vector2(260, 72)
layout_mode = 2
size_flags_horizontal = 4
text = "TAP +1"
theme_override_font_sizes/font_size = 26
""",
        encoding="utf-8",
    )

    (game_dir / "scripts" / "Main.gd").write_text(
        """extends Control

@onready var score_label: Label = $CenterBox/ScoreLabel
@onready var action_button: Button = $CenterBox/ActionButton

var score: int = 0


func _ready() -> void:
	action_button.pressed.connect(_on_action_pressed)


func _on_action_pressed() -> void:
	score += 1
	score_label.text = "Score: %d" % score
	Input.vibrate_handheld(20)
	var tween := create_tween()
	tween.tween_property(action_button, "scale", Vector2(0.94, 0.94), 0.05)
	tween.tween_property(action_button, "scale", Vector2.ONE, 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
""",
        encoding="utf-8",
    )

    (game_dir / "export_presets.cfg").write_text(
        f"""[preset.0]

name="Android APK"
platform="Android"
runnable=true
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter=""
exclude_filter=""
export_path="/work/output/{game_name}-debug.apk"
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false

[preset.0.options]

gradle_build/use_gradle_build=false
gradle_build/export_format=0
gradle_build/min_sdk="26"
gradle_build/target_sdk="35"
architectures/armeabi-v7a=true
architectures/arm64-v8a=true
architectures/x86=false
architectures/x86_64=false
version/code=1
version/name="1.0"
package/unique_name="{package_name}"
package/name="{game_name}"
package/signed=true
screen/immersive_mode=true
screen/support_small=true
screen/support_normal=true
screen/support_large=true
screen/support_xlarge=true
keystore/release=""
keystore/release_user=""
keystore/release_password=""

[preset.1]

name="Android AAB"
platform="Android"
runnable=false
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter=""
exclude_filter=""
export_path="/work/output/{game_name}-release.aab"
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false

[preset.1.options]

gradle_build/use_gradle_build=true
gradle_build/export_format=1
gradle_build/min_sdk="26"
gradle_build/target_sdk="35"
architectures/armeabi-v7a=true
architectures/arm64-v8a=true
architectures/x86=false
architectures/x86_64=false
version/code=1
version/name="1.0"
package/unique_name="{package_name}"
package/name="{game_name}"
package/signed=true
screen/immersive_mode=true
screen/support_small=true
screen/support_normal=true
screen/support_large=true
screen/support_xlarge=true
keystore/release=""
keystore/release_user=""
keystore/release_password=""
""",
        encoding="utf-8",
    )


@mcp.tool()
def scaffold_webgame_app(
    app_name: str,
    package_name: str = "com.example.mygame",
    orientation: str = "portrait",
) -> str:
    """
    Create a fast, 100% offline Android Web-Game Wrapper (WebViewAssetLoader + hardware-accelerated
    WebGL2/Canvas + native AndroidHaptics JS bridge + Adaptive Icon + Play Store R8/AAB support)
    in workspace/apps/<app_name>/. Ideal for OpenGame, Three.js, and 9:16 HTML5 mini-games.
    """
    err = _validate_names(app_name, package_name)
    if err:
        return err

    project_dir = _safe_resolve(APPS_DIR, app_name)
    if project_dir.exists():
        return f"Error: Project directory already exists: workspace/apps/{app_name}"

    _write_webgame_project(project_dir, app_name, package_name, orientation=orientation)
    return (
        f"Scaffolded offline Web-Game Wrapper at workspace/apps/{app_name}/ "
        f"(package: {package_name}, orientation: {orientation}).\n"
        f"Place your game assets in workspace/apps/{app_name}/app/src/main/assets/web/\n"
        f"Compile APK: docker compose run --rm builder /app/scripts/build_apk.sh {app_name} debug\n"
        f"Play Store AAB: docker compose run --rm builder /app/scripts/build_apk.sh {app_name} playstore"
    )


@mcp.tool()
def scaffold_godot_game(
    game_name: str,
    package_name: str = "com.example.mygame",
    mode: str = "2d",
    orientation: str = "portrait",
) -> str:
    """
    Create a native Godot 4 Android game project in workspace/apps/<game_name>/ with pre-configured
    Android APK & Play Store AAB export presets, touch input, and mobile scaling.
    """
    err = _validate_names(game_name, package_name)
    if err:
        return err

    game_dir = _safe_resolve(APPS_DIR, game_name)
    if game_dir.exists():
        return f"Error: Project directory already exists: workspace/apps/{game_name}"

    _write_godot_project(game_dir, game_name, package_name, mode=mode, orientation=orientation)
    return (
        f"Scaffolded Godot 4 ({mode}, {orientation}) game at workspace/apps/{game_name}/ "
        f"(package: {package_name}).\n"
        f"1. Read skills/godot-mobile/SKILL.md and skills/3d-assets-and-sprites/SKILL.md\n"
        f"2. Export APK: docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh {game_name} debug\n"
        f"3. Play Store AAB: docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh {game_name} playstore"
    )


if __name__ == "__main__":
    mcp.run()
