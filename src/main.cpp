// NightOwls GPS + GSM Tracker — main firmware.
//
// Responsibilities of this build:
//   - Read NEO-6M NMEA on UART2 and parse with TinyGPS++.
//   - Read MPU-6500 accelerometer + gyro over I2C (manual register access).
//   - Detect "moving" vs "parked" from accelerometer magnitude.
//   - Compute Haversine distance from a configured geofence centre;
//     flag breach events.
//   - Drive status LEDs (green = have fix, red = breach or no fix).
//   - Emit one JSON telemetry line per second to the USB serial port AND
//     publish the same JSON to the Mosquitto MQTT broker, where the
//     custom dashboard subscribes via WebSockets.

#include "secrets.h"          // WIFI_*, MQTT_*

#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <TinyGPS++.h>
#include <cmath>
#include <cstdarg>

#include "pins.h"
#include "config.h"

// ---------------------------------------------------------------------------
// Globals
// ---------------------------------------------------------------------------

namespace {

TinyGPSPlus     gps;
HardwareSerial  gpsSerial(2);   // UART2 → NEO-6M

WiFiClientSecure  g_wifiClient;
PubSubClient      g_mqtt(g_wifiClient);

struct ImuSample {
  float ax, ay, az;   // g
  float gx, gy, gz;   // deg/s
  float aMag;         // |a|, g
};

ImuSample g_imu{};
bool      g_imuReady             = false;   // init() succeeded at boot
bool      g_imuReadOk            = false;   // most recent sample read succeeded
bool      g_moving               = false;
bool      g_inFence              = true;    // assume inside until proven otherwise
uint32_t  g_lastImuMs            = 0;
uint32_t  g_lastFenceMs          = 0;
uint32_t  g_lastStatusMs         = 0;
uint32_t  g_lastMqttReconnectMs  = 0;
char      g_jsonBuf[512];                   // shared serial + MQTT line buffer

}  // namespace

// ---------------------------------------------------------------------------
// MPU-6500 — minimal driver (I2C address 0x68, register-compatible with 6050)
// ---------------------------------------------------------------------------

namespace mpu {

constexpr uint8_t ADDR              = 0x68;
constexpr uint8_t REG_SMPLRT_DIV    = 0x19;
constexpr uint8_t REG_CONFIG        = 0x1A;
constexpr uint8_t REG_GYRO_CONFIG   = 0x1B;
constexpr uint8_t REG_ACCEL_CONFIG  = 0x1C;
constexpr uint8_t REG_ACCEL_XOUT_H  = 0x3B;
constexpr uint8_t REG_PWR_MGMT_1    = 0x6B;
constexpr uint8_t REG_WHO_AM_I      = 0x75;

bool write1(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

bool readN(uint8_t reg, uint8_t* dst, size_t n) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) {
    return false;
  }
  const size_t got = Wire.requestFrom(static_cast<uint8_t>(ADDR),
                                      static_cast<uint8_t>(n));
  if (got != n) {
    return false;
  }
  for (size_t i = 0; i < n; ++i) {
    dst[i] = Wire.read();
  }
  return true;
}

void scanBus() {
  Serial.print(F("[I2C] scan 0x08..0x77:"));
  int found = 0;
  for (uint8_t addr = 0x08; addr <= 0x77; ++addr) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      Serial.printf(" 0x%02X", addr);
      ++found;
    }
  }
  Serial.printf("  (%d device%s)\n", found, found == 1 ? "" : "s");
}

bool init() {
  Wire.begin(pins::I2C_SDA, pins::I2C_SCL, 400000);
  scanBus();

  uint8_t who = 0;
  if (!readN(REG_WHO_AM_I, &who, 1)) {
    Serial.println(F("[IMU] WHO_AM_I read failed — check SDA/SCL/VCC/GND."));
    return false;
  }
  // Known values: 0x68 (MPU-6050), 0x70 (MPU-6500), 0x71 (MPU-9250).
  // Many clones return unexpected IDs but are still functional, so we
  // log and continue rather than abort.
  Serial.printf("[IMU] WHO_AM_I = 0x%02X\n", who);

  write1(REG_PWR_MGMT_1, 0x80);   // reset
  delay(100);
  write1(REG_PWR_MGMT_1, 0x01);   // auto clock from gyro X PLL
  write1(REG_CONFIG,       0x03); // DLPF ~41 Hz
  write1(REG_SMPLRT_DIV,   0x04); // 1 kHz / (1+4) = 200 Hz sample rate
  write1(REG_GYRO_CONFIG,  0x00); // ±250 dps
  write1(REG_ACCEL_CONFIG, 0x00); // ±2 g
  return true;
}

bool read(ImuSample& s) {
  uint8_t buf[14];
  if (!readN(REG_ACCEL_XOUT_H, buf, sizeof(buf))) {
    return false;
  }
  const int16_t ax = static_cast<int16_t>((buf[0]  << 8) | buf[1]);
  const int16_t ay = static_cast<int16_t>((buf[2]  << 8) | buf[3]);
  const int16_t az = static_cast<int16_t>((buf[4]  << 8) | buf[5]);
  // buf[6..7] is temperature — unused for now.
  const int16_t gx = static_cast<int16_t>((buf[8]  << 8) | buf[9]);
  const int16_t gy = static_cast<int16_t>((buf[10] << 8) | buf[11]);
  const int16_t gz = static_cast<int16_t>((buf[12] << 8) | buf[13]);

  constexpr float kAccelLSBperG   = 16384.0f;  // ±2 g full-scale
  constexpr float kGyroLSBperDPS  = 131.0f;    // ±250 dps full-scale

  s.ax = ax / kAccelLSBperG;
  s.ay = ay / kAccelLSBperG;
  s.az = az / kAccelLSBperG;
  s.gx = gx / kGyroLSBperDPS;
  s.gy = gy / kGyroLSBperDPS;
  s.gz = gz / kGyroLSBperDPS;
  s.aMag = sqrtf(s.ax * s.ax + s.ay * s.ay + s.az * s.az);
  return true;
}

}  // namespace mpu

// ---------------------------------------------------------------------------
// Haversine great-circle distance (metres) between two lat/lon points.
// ---------------------------------------------------------------------------

float haversineMetres(double lat1, double lon1, double lat2, double lon2) {
  constexpr double kEarthRadiusM = 6371000.0;
  constexpr double kDegToRad     = M_PI / 180.0;

  const double dLat = (lat2 - lat1) * kDegToRad;
  const double dLon = (lon2 - lon1) * kDegToRad;
  const double a    = sin(dLat * 0.5) * sin(dLat * 0.5) +
                      cos(lat1 * kDegToRad) * cos(lat2 * kDegToRad) *
                      sin(dLon * 0.5) * sin(dLon * 0.5);
  const double c    = 2.0 * atan2(sqrt(a), sqrt(1.0 - a));
  return static_cast<float>(kEarthRadiusM * c);
}

// ---------------------------------------------------------------------------
// LED status policy
// ---------------------------------------------------------------------------

void updateStatusLeds(bool hasFix, bool breach) {
  const uint32_t now = millis();

  if (breach) {
    // Fast red blink, 5 Hz. Green off.
    digitalWrite(pins::LED_RED,   (now / 100) & 1);
    digitalWrite(pins::LED_GREEN, LOW);
  } else if (hasFix) {
    digitalWrite(pins::LED_GREEN, HIGH);
    digitalWrite(pins::LED_RED,   LOW);
  } else {
    // Slow green blink, 1 Hz: "searching for GPS fix".
    digitalWrite(pins::LED_GREEN, (now / 500) & 1);
    digitalWrite(pins::LED_RED,   LOW);
  }
}

// ---------------------------------------------------------------------------
// JSON telemetry — fills g_jsonBuf with one line, ready for both serial
// output and MQTT publish. Each appendf call advances `n` while clamping
// to the buffer size so we can never overflow.
// ---------------------------------------------------------------------------

namespace {

inline void appendf(char* buf, size_t bufSize, size_t& n, const char* fmt, ...) {
  if (n >= bufSize) return;
  va_list ap;
  va_start(ap, fmt);
  const int written = vsnprintf(buf + n, bufSize - n, fmt, ap);
  va_end(ap);
  if (written > 0) {
    n = (n + static_cast<size_t>(written) < bufSize)
          ? n + static_cast<size_t>(written)
          : bufSize - 1;
  }
}

}  // namespace

size_t buildTelemetryJson(bool hasFix) {
  size_t n = 0;
  g_jsonBuf[0] = '\0';
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, "{\"up\":%lu",
          static_cast<unsigned long>(millis() / 1000));
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"fix\":%d", hasFix ? 1 : 0);
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"sat\":%d",
          static_cast<int>(gps.satellites.value()));
  if (hasFix) {
    appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"lat\":%.6f", gps.location.lat());
    appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"lng\":%.6f", gps.location.lng());
  }
  if (gps.speed.isValid()) {
    appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"spd\":%.1f", gps.speed.kmph());
  }
  if (gps.course.isValid()) {
    appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"hdg\":%.1f", gps.course.deg());
  }
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"moving\":%d",  g_moving  ? 1 : 0);
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"inFence\":%d", g_inFence ? 1 : 0);
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"gpsRx\":%lu",
          static_cast<unsigned long>(gps.charsProcessed()));
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"gpsOk\":%lu",
          static_cast<unsigned long>(gps.passedChecksum()));
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"gpsBad\":%lu",
          static_cast<unsigned long>(gps.failedChecksum()));
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, ",\"imu\":%d",
          (g_imuReady && g_imuReadOk) ? 1 : 0);
  if (g_imuReady && g_imuReadOk) {
    appendf(g_jsonBuf, sizeof(g_jsonBuf), n,
            ",\"ax\":%.2f,\"ay\":%.2f,\"az\":%.2f",
            g_imu.ax, g_imu.ay, g_imu.az);
  }
  appendf(g_jsonBuf, sizeof(g_jsonBuf), n, "}");
  return n;
}

// ---------------------------------------------------------------------------
// MQTT — non-blocking reconnect attempt. Caller must check WiFi up first.
// ---------------------------------------------------------------------------

void mqttReconnectIfNeeded() {
  if (g_mqtt.connected()) return;
  const uint32_t now = millis();
  if (now - g_lastMqttReconnectMs < 3000) return;   // back off 3 s between tries
  g_lastMqttReconnectMs = now;
  Serial.printf("[MQTT] connecting to %s:%u as '%s' ... ",
                MQTT_HOST, MQTT_PORT, MQTT_USER);
  if (g_mqtt.connect(MQTT_CLIENT_ID, MQTT_USER, MQTT_PASS)) {
    Serial.println(F("ok"));
  } else {
    Serial.printf("failed (state=%d)\n", g_mqtt.state());
  }
}

// ---------------------------------------------------------------------------
// Arduino entry points
// ---------------------------------------------------------------------------

void setup() {
  Serial.begin(115200);
  delay(100);

  pinMode(pins::LED_GREEN, OUTPUT);
  pinMode(pins::LED_RED,   OUTPUT);
  digitalWrite(pins::LED_GREEN, LOW);
  digitalWrite(pins::LED_RED,   LOW);

  Serial.println();
  Serial.println(F("========================================"));
  Serial.println(F(" NightOwls GPS Tracker — main firmware"));
  Serial.println(F("========================================"));
  Serial.printf("Build        : %s %s\n", __DATE__, __TIME__);
  Serial.printf("SDK          : %s\n",    ESP.getSdkVersion());
  Serial.printf("CPU          : %u MHz\n", ESP.getCpuFreqMHz());

  gpsSerial.begin(config::GPS_BAUD, SERIAL_8N1, pins::GPS_RX, pins::GPS_TX);
  Serial.printf("GPS UART2    : RX=GPIO%d, TX=GPIO%d, %lu baud\n",
                pins::GPS_RX, pins::GPS_TX,
                static_cast<unsigned long>(config::GPS_BAUD));

  g_imuReady = mpu::init();
  Serial.printf("IMU          : %s\n", g_imuReady ? "ok" : "FAILED");

  Serial.printf("Geofence     : (%.6f, %.6f), r=%.0f m\n",
                config::FENCE_LAT, config::FENCE_LON, config::FENCE_RADIUS_M);

  // --- WiFi + MQTT ---
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.printf("WiFi         : connecting to '%s' ", WIFI_SSID);
  for (int i = 0; i < 30 && WiFi.status() != WL_CONNECTED; ++i) {
    delay(500);
    Serial.print('.');
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("WiFi ok      : RSSI %d dBm, IP %s\n",
                  WiFi.RSSI(), WiFi.localIP().toString().c_str());
  } else {
    Serial.println(F("WiFi         : FAILED — will retry in loop"));
  }

  // Demo: skip server-cert validation. Acceptable for a school project on a
  // dedicated cluster, NOT for production. Replace with setCACert(rootCA)
  // pinning the HiveMQ Cloud Let's Encrypt chain if this ever ships.
  g_wifiClient.setInsecure();
  g_mqtt.setServer(MQTT_HOST, MQTT_PORT);
  g_mqtt.setBufferSize(512);
  g_mqtt.setKeepAlive(15);
  Serial.printf("MQTT         : broker %s:%u, topics %s | %s\n",
                MQTT_HOST, MQTT_PORT,
                MQTT_TOPIC_TELEMETRY, MQTT_TOPIC_EVENT);

  Serial.println(F("----------------------------------------"));
}

void loop() {
  // 1) Pump any bytes the GPS has produced into the parser.
  while (gpsSerial.available()) {
    gps.encode(gpsSerial.read());
  }

  const uint32_t now = millis();

  // 2) IMU sample at 50 Hz; update motion flag.
  if (g_imuReady && (now - g_lastImuMs) >= config::IMU_INTERVAL_MS) {
    g_lastImuMs = now;
    g_imuReadOk = mpu::read(g_imu);
    if (g_imuReadOk) {
      const float deltaG = fabsf(g_imu.aMag - 1.0f);
      g_moving = (deltaG > config::MOTION_THRESHOLD_G);
    }
  }

  // 3) Geofence check at 1 Hz (only when we have a usable fix).
  const bool hasFix = gps.location.isValid() &&
                      gps.location.age() < config::FIX_MAX_AGE_MS;

  if ((now - g_lastFenceMs) >= 1000) {
    g_lastFenceMs = now;
    if (hasFix) {
      const float d = haversineMetres(gps.location.lat(), gps.location.lng(),
                                      config::FENCE_LAT, config::FENCE_LON);
      const bool inside = (d <= config::FENCE_RADIUS_M);
      if (g_inFence && !inside) {
        Serial.printf("[FENCE] BREACH — distance %.1f m from centre\n", d);
        if (g_mqtt.connected()) {
          char eventBuf[128];
          const int en = snprintf(eventBuf, sizeof(eventBuf),
                                  "{\"event\":\"breach\",\"lat\":%.6f,\"lng\":%.6f,\"distM\":%.1f}",
                                  gps.location.lat(), gps.location.lng(), d);
          if (en > 0) {
            g_mqtt.publish(MQTT_TOPIC_EVENT, eventBuf, false);
          }
        }
      }
      g_inFence = inside;
    }
  }

  // 4) Telemetry line every STATUS_INTERVAL_MS — emit on USB serial AND
  //    publish the same JSON to the MQTT telemetry topic.
  if ((now - g_lastStatusMs) >= config::STATUS_INTERVAL_MS) {
    g_lastStatusMs = now;
    buildTelemetryJson(hasFix);
    Serial.println(g_jsonBuf);
    if (g_mqtt.connected()) {
      g_mqtt.publish(MQTT_TOPIC_TELEMETRY, g_jsonBuf, false);
    }
  }

  // 5) LEDs reflect current state every loop.
  updateStatusLeds(hasFix, hasFix && !g_inFence);

  // 6) Keep the MQTT client alive; reconnect when needed.
  if (WiFi.status() == WL_CONNECTED) {
    mqttReconnectIfNeeded();
    if (g_mqtt.connected()) {
      g_mqtt.loop();
    }
  }
}
