#pragma once

// ---------------------------------------------------------------------------
// Credentials. Fill these in and DO NOT share this file publicly.
// ---------------------------------------------------------------------------

// 2.4 GHz WiFi only (ESP32 cannot see 5 GHz networks).
#define WIFI_SSID            "STAFF"
#define WIFI_PASS            "furor48VDTs"

// MQTT broker — HiveMQ Cloud (free tier), TLS-only.
//   Host:   per-cluster URL from the HiveMQ Cloud overview page.
//   Port:   8883 = MQTT-over-TLS for the ESP32 (firmware uses WiFiClientSecure).
//           Dashboard uses 8884 (WSS) separately, configured in dashboard/index.html.
//   Auth:   credentials are managed in HiveMQ Cloud → Access Management.
#define MQTT_HOST            "b190f1a959314b639a47391365f83f27.s1.eu.hivemq.cloud"
#define MQTT_PORT            8883
#define MQTT_USER            "nightowls"
#define MQTT_PASS            "Hikmat2005$"
#define MQTT_CLIENT_ID       "nightowls-tracker-01"

// Topic names used by the firmware. The dashboard subscribes to both.
#define MQTT_TOPIC_TELEMETRY "nightowls/tracker/telemetry"
#define MQTT_TOPIC_EVENT     "nightowls/tracker/event"
