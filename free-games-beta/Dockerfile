FROM node:24-trixie-slim AS extension
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates python3 && rm -rf /var/lib/apt/lists/*
COPY monitoring /overlay
RUN UPSTREAM_REV="$(python3 /overlay/upstream_lock.py commit)" \
    && git init /upstream && git -C /upstream remote add origin https://github.com/spin311/epic-free-games-claim.git \
    && git -C /upstream fetch --depth 1 origin "$UPSTREAM_REV" \
    && git -C /upstream checkout --detach FETCH_HEAD \
    && test "$(git -C /upstream rev-parse HEAD)" = "$UPSTREAM_REV"
WORKDIR /upstream
RUN python3 /overlay/upstream_lock.py validate-source /upstream \
    && python3 /overlay/prepare.py /upstream --apply
WORKDIR /upstream/wxt-dev-wxt
RUN npm ci && npm run compile && npm run build \
    && test -f dist/chrome-mv3/manifest.json \
    && python3 /overlay/version_manifest.py dist/chrome-mv3/manifest.json
RUN mkdir -p /source && git -C /upstream rev-parse HEAD > /source/upstream-revision.txt \
    && tar -C /upstream --exclude=.git --exclude=node_modules --exclude=.wxt --exclude=dist -czf /source/upstream-modified-source.tar.gz . \
    && cp -R /overlay /source/reporting-overlay && cp /upstream/LICENSE /source/LICENSE
FROM debian:trixie-slim
# Supervisor may supply an Alpine BUILD_FROM, but this Dockerfile requires Debian.
ARG BUILD_FROM
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium chromium-sandbox xvfb xauth x11-utils x11vnc openbox \
    novnc websockify nginx python3 python3-paho-mqtt tini dbus-x11 fontconfig fonts-liberation \
    ca-certificates util-linux \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -o root -g root -m 1777 /tmp/.X11-unix \
    && groupadd --gid 1000 browser \
    && useradd --uid 1000 --gid 1000 --home-dir /data/home --no-create-home --shell /bin/bash browser
# The minimal desktop has an optional Debian menu include. Provide a harmless
# empty fallback when the distro menu generator has not supplied it.
COPY openbox-debian-menu.xml /tmp/openbox-debian-menu.xml
RUN install -d /var/lib/openbox \
    && if [ ! -e /var/lib/openbox/debian-menu.xml ]; then install -m 644 /tmp/openbox-debian-menu.xml /var/lib/openbox/debian-menu.xml; fi \
    && rm /tmp/openbox-debian-menu.xml \
    && test -r /etc/fonts/fonts.conf \
    && test -n "$(FONTCONFIG_FILE=/etc/fonts/fonts.conf FONTCONFIG_PATH=/etc/fonts fc-match -f '%{family}' sans-serif)"
COPY fix_chromium_shm.py /tmp/fix_chromium_shm.py
RUN python3 /tmp/fix_chromium_shm.py && rm /tmp/fix_chromium_shm.py
COPY nginx.conf /etc/nginx/nginx.conf
COPY start.py /usr/local/bin/start-desktop.py
COPY index.html /usr/share/novnc/index.html
COPY LICENSE /usr/share/doc/free-games-desktop/LICENSE
COPY --from=extension /upstream/wxt-dev-wxt/dist/chrome-mv3 /opt/free-games-monitor/extension
COPY --from=extension /source /usr/share/doc/free-games-monitor
COPY monitoring/prepare.py monitoring/native_host.py monitoring/upstream_lock.py monitoring/upstream-lock.json monitoring/verify_bundle.py /opt/free-games-monitor/
RUN python3 /opt/free-games-monitor/verify_bundle.py
COPY mqtt_reporter.py test_mqtt_reporter.py claim_history.py test_claim_history.py test_start_recovery.py /opt/free-games-monitor/
RUN cd /opt/free-games-monitor && python3 -m unittest test_mqtt_reporter test_claim_history test_start_recovery
RUN chmod 755 /opt/free-games-monitor/native_host.py \
    && PYTHONPATH=/opt/free-games-monitor python3 -c 'import json,pathlib; from native_host import HOST,ORIGIN; p=pathlib.Path("/etc/chromium/native-messaging-hosts"); p.mkdir(parents=True,exist_ok=True); (p/(HOST+".json")).write_text(json.dumps(dict(name=HOST,description="Local HA reporting",path="/opt/free-games-monitor/native_host.py",type="stdio",allowed_origins=[ORIGIN])))'
EXPOSE 8099
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["python3", "-u", "/usr/local/bin/start-desktop.py"]



