FROM eclipse-temurin:21-jdk-jammy

LABEL org.opencontainers.image.source="https://github.com/srb1998/AutoAPK" \
      org.opencontainers.image.description="AutoAPK static APK inspection toolkit, MCP server, and Audio/Sprite Studio helpers"

ENV DEBIAN_FRONTEND=noninteractive \
    VENV_PATH=/opt/venv \
    JADX_VERSION=1.5.1 \
    APKTOOL_VERSION=2.10.0 \
    SOUNDFONT_PATH=/usr/share/sounds/sf2/FluidR3_GM.sf2 \
    PATH="/opt/venv/bin:/opt/jadx/bin:/usr/local/bin:${PATH}"

RUN apt-get -o Acquire::Retries=5 update && \
    apt-get -o Acquire::Retries=5 install -y --no-install-recommends --fix-missing \
    python3 \
    python3-pip \
    python3-venv \
    curl \
    wget \
    unzip \
    git \
    file \
    jq \
    ripgrep \
    adb \
    fluidsynth \
    fluid-soundfont-gm \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Install JADX
RUN mkdir -p /opt/jadx && \
    curl -fsSL "https://github.com/skylot/jadx/releases/download/v${JADX_VERSION}/jadx-${JADX_VERSION}.zip" -o /tmp/jadx.zip && \
    unzip -q /tmp/jadx.zip -d /opt/jadx && \
    chmod +x /opt/jadx/bin/jadx /opt/jadx/bin/jadx-gui && \
    rm -f /tmp/jadx.zip

# Install Apktool
RUN curl -fsSL "https://raw.githubusercontent.com/iBotPeaches/Apktool/master/scripts/linux/apktool" -o /usr/local/bin/apktool && \
    curl -fsSL "https://github.com/iBotPeaches/Apktool/releases/download/v${APKTOOL_VERSION}/apktool_${APKTOOL_VERSION}.jar" -o /usr/local/bin/apktool.jar && \
    chmod +x /usr/local/bin/apktool /usr/local/bin/apktool.jar

# Install Python static analysis, MCP, and lightweight sprite-stacking dependencies
RUN python3 -m venv ${VENV_PATH} && \
    pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
        apkid \
        hermes-dec \
        "mcp<2" \
        pillow \
        numpy

WORKDIR /work

COPY router /app/router
COPY mcp /app/mcp
COPY skills /app/skills
COPY scripts /app/scripts

ENTRYPOINT []
CMD ["bash"]