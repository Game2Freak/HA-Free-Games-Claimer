#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Optional read-only MQTT discovery adapter, isolated from the desktop."""
import hashlib
import json
import os
import signal
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import paho.mqtt.client as mqtt
from native_host import validate

REPORT = Path("/usr/share/novnc/monitor-status.json")
FRESH_SECONDS = 180
TOPIC = "free_games_beta"
STORES = ("epic", "steam", "gog", "indiegala", "prime")
LABELS = {"epic": "Epic Games", "steam": "Steam", "gog": "GOG",
          "indiegala": "IndieGala", "prime": "Prime Gaming"}
STOP = False


def stop(*_):
    global STOP
    STOP = True


def fresh_report(path=REPORT, now=None):
    try:
        with path.open("rb") as stream:
            data = stream.read(262145)
        if len(data) > 262144:
            return None
        report = validate(json.loads(data))
        reported = datetime.fromisoformat(report["reportedAt"].replace("Z", "+00:00"))
        age = ((now or datetime.now(timezone.utc)) - reported).total_seconds()
        return report if -15 <= age <= FRESH_SECONDS else None
    except (OSError, ValueError, TypeError, OverflowError):
        return None


def definitions():
    result = {
        "heartbeat": ("Heartbeat", "mdi:heart-pulse", None),
        "confirmed_count": ("Confirmed count", "mdi:gamepad-variant", None),
        "last_report": ("Last report", "mdi:clock-outline", "timestamp"),
        "last_check": ("Last check", "mdi:clock-check-outline", "timestamp"),
        "next_check": ("Next check", "mdi:clock-start", "timestamp"),
        "recent_games": ("Recent games", "mdi:format-list-bulleted", None),
    }
    for key, label in LABELS.items():
        for stage, icon in (("login", "mdi:account-check"), ("check", "mdi:check-circle-outline"),
                            ("claim", "mdi:gift-outline")):
            result[f"{key}_{stage}"] = (f"{label} {stage}", icon, None)
    return result


def discovery(node):
    root = f"{TOPIC}/{node}"
    for key, (name, icon, device_class) in definitions().items():
        payload = {
            "name": name, "unique_id": f"{node}_{key}",
            "default_entity_id": f"sensor.free_games_beta_{key}",
            "state_topic": f"{root}/{key}",
            "availability_topic": f"{root}/availability",
            "expire_after": 90, "icon": icon,
            "device": {"identifiers": [node], "name": "Free Games Beta",
                       "manufacturer": "Game2Freak", "model": "Free Games Browser (Beta)"},
        }
        if device_class:
            payload["device_class"] = device_class
        if key == "recent_games":
            payload["json_attributes_topic"] = f"{root}/recent_games_attributes"
        yield f"homeassistant/sensor/{node}/{key}/config", payload


def states(report):
    out = {
        "heartbeat": "healthy", "confirmed_count": report["confirmedCount"],
        "last_report": report["reportedAt"], "last_check": report["lastCheckAt"],
        "next_check": report["nextCheckAt"],
    }
    rows = sorted(report["libraryHistory"], key=lambda row: row["recordedAt"], reverse=True)[:10]
    out["recent_games"] = len(rows)
    for store in STORES:
        row = report["stores"][store]
        for key in ("login", "check", "claim"):
            out[f"{store}_{key}"] = (
                (row[key] if key == "login" else row[key]["state"])
                if row["enabled"] else "disabled"
            )
    return out, {"games": rows}


def service():
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        raise ValueError("Supervisor service token unavailable")
    req = Request("http://supervisor/services/mqtt",
                  headers={"Authorization": "Bearer " + token})
    with urlopen(req, timeout=5) as response:
        data = json.load(response)
    broker = data.get("data")
    if data.get("result") != "ok" or not isinstance(broker, dict):
        raise ValueError("No MQTT service")
    if not isinstance(broker.get("host"), str) or not broker["host"]:
        raise ValueError("No MQTT broker host")
    if not isinstance(broker.get("port"), int) or not 1 <= broker["port"] <= 65535:
        raise ValueError("No MQTT broker port")
    return broker


def node_id():
    path = Path("/data/mqtt-node-id")
    try:
        saved = path.read_text().strip()
        if len(saved) == 16 and all(c in "0123456789abcdef" for c in saved):
            return "free_games_beta_" + saved
    except OSError:
        pass
    value = os.urandom(8).hex()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(value)
    return "free_games_beta_" + value


def publish(client, topic, payload, retain=False):
    if not isinstance(payload, str):
        payload = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    msg = client.publish(topic, payload, qos=1, retain=retain)
    if msg.rc != mqtt.MQTT_ERR_SUCCESS:
        raise ConnectionError("MQTT publish failed")
    msg.wait_for_publish(timeout=5)
    if not msg.is_published():
        raise ConnectionError("MQTT publish timed out")


def run_session(node):
    broker = service()
    root = f"{TOPIC}/{node}"
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id="fgb-" + hashlib.sha256(node.encode()).hexdigest()[:16])
    if broker.get("username"):
        client.username_pw_set(broker["username"], broker.get("password"))
    if broker.get("ssl") is True:
        client.tls_set()
    client.will_set(f"{root}/availability", "offline", qos=1, retain=True)
    client.connect(broker["host"], broker["port"], keepalive=30)
    client.loop_start()
    try:
        deadline = time.monotonic() + 10
        while not client.is_connected() and not STOP and time.monotonic() < deadline:
            time.sleep(.1)
        if not client.is_connected():
            raise ConnectionError("MQTT connection unavailable")
        print("MQTT reporting connected", flush=True)
        next_discovery = 0
        while not STOP and client.is_connected():
            if time.monotonic() >= next_discovery:
                for topic, payload in discovery(node):
                    publish(client, topic, payload, retain=True)
                next_discovery = time.monotonic() + 120
            report = fresh_report()
            if report is not None:
                values, attrs = states(report)
                for key, value in values.items():
                    publish(client, f"{root}/{key}", "None" if value is None else str(value))
                publish(client, f"{root}/recent_games_attributes", attrs)
            publish(client, f"{root}/availability", "online" if report is not None else "offline", retain=True)
            for _ in range(15):
                if STOP or not client.is_connected():
                    break
                time.sleep(1)
    finally:
        if client.is_connected():
            try:
                publish(client, f"{root}/availability", "offline", retain=True)
            except (RuntimeError, OSError):
                pass
        client.disconnect()
        client.loop_stop()


def main():
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not STOP:
        try:
            run_session(node_id())
        except Exception:
            # Don't log broker credentials or report contents.
            print("MQTT unavailable; retrying independently of desktop", flush=True)
        for _ in range(20):
            if STOP:
                return
            time.sleep(1)


if __name__ == "__main__":
    main()

