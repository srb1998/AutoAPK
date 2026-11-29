FROM eclipse-temurin:21-jdk-jammy

LABEL org.opencontainers.image.source="https://github.com/srb1998/AutoAPK" \
      org.opencontainers.image.description="AutoAPK headless Android SDK + Gradle APK/AAB builder"

ENV DEBIAN_FRONTEND=noninteractive \
    ANDROID_SDK_ROOT=/opt/android-sdk \
    ANDROID_HOME=/opt/android-sdk \
    GRADLE_VERSION=8.13 \
    CMDLINE_TOOLS_ZIP=commandlinetools-linux-15859902_latest.zip \
    PATH="/opt/gradle/bin:/opt/android-sdk/cmdline-tools/latest/bin:/opt/android-sdk/platform-tools:${PATH}"

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    unzip \
    git \
    python3 \
    && rm -rf /var/lib/apt/lists/*

# Install Gradle
RUN curl -fsSL "https://services.gradle.org/distributions/gradle-${GRADLE_VERSION}-bin.zip" -o /tmp/gradle.zip && \
    unzip -q /tmp/gradle.zip -d /opt && \
    mv "/opt/gradle-${GRADLE_VERSION}" /opt/gradle && \
    rm -f /tmp/gradle.zip

# Install Android SDK Command-Line Tools (headless — no Android Studio required)
RUN mkdir -p "${ANDROID_SDK_ROOT}/cmdline-tools" && \
    curl -fsSL "https://dl.google.com/android/repository/${CMDLINE_TOOLS_ZIP}" -o /tmp/cmdline-tools.zip && \
    unzip -q /tmp/cmdline-tools.zip -d "${ANDROID_SDK_ROOT}/cmdline-tools" && \
    mv "${ANDROID_SDK_ROOT}/cmdline-tools/cmdline-tools" "${ANDROID_SDK_ROOT}/cmdline-tools/latest" && \
    rm -f /tmp/cmdline-tools.zip

# Accept licenses and install Android 16 (API 36) SDK + Build Tools
RUN yes | sdkmanager --licenses >/dev/null 2>&1 || true && \
    sdkmanager \
        "platform-tools" \
        "platforms;android-36" \
        "build-tools;36.0.0"

WORKDIR /work

COPY scripts /app/scripts
RUN chmod +x /app/scripts/build_apk.sh /app/scripts/create_keystore.sh

ENTRYPOINT []
CMD ["bash"]
