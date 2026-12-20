FROM debian:trixie-slim
# Supervisor may supply an Alpine BUILD_FROM, but this Dockerfile requires Debian.
ARG BUILD_FROM
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium chromium-sandbox xvfb xauth x11-utils x11vnc openbox \
    novnc websockify nginx python3 tini dbus-x11 fonts-liberation \
    ca-certificates util-linux \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -o root -g root -m 1777 /tmp/.X11-unix \
    && groupadd --gid 1000 browser \
    && useradd --uid 1000 --gid 1000 --home-dir /data/home --no-create-home --shell /bin/bash browser
COPY nginx.conf /etc/nginx/nginx.conf
COPY start.py /usr/local/bin/start-desktop.py
COPY index.html /usr/share/novnc/index.html
COPY LICENSE /usr/share/doc/free-games-desktop/LICENSE
EXPOSE 8099
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["python3", "-u", "/usr/local/bin/start-desktop.py"]
