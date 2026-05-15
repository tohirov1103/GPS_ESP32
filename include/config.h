#pragma once

#include <cstdint>

// Runtime configuration. Edit values here only — no magic numbers in .cpp.
namespace config {

// --- GPS -----------------------------------------------------------------
// NEO-6M factory default is 9600 baud, 1 Hz update rate.
constexpr uint32_t GPS_BAUD = 9600;

// --- Geofence ------------------------------------------------------------
// Dev-time centre: first fix acquired at home on 2026-04-22. For the demo,
// update to the actual reference location (Dr. Qureshi's office / parking
// spot / wherever the vehicle is based).
constexpr double FENCE_LAT       = 41.328250;
constexpr double FENCE_LON       = 69.427350;
constexpr float  FENCE_RADIUS_M  = 50.0f;   // tight so inFence toggles on a short walk

// --- Motion detection ----------------------------------------------------
// |a| − 1g threshold that counts as "the vehicle is moving". 0.08 g ~=
// noticeable bump or start of acceleration; tune after a few drive tests.
constexpr float MOTION_THRESHOLD_G = 0.08f;

// --- Reporting cadence ---------------------------------------------------
constexpr uint32_t STATUS_INTERVAL_MS = 1000;   // one JSON line per second
constexpr uint32_t IMU_INTERVAL_MS    = 20;     // 50 Hz IMU read
constexpr uint32_t FIX_MAX_AGE_MS     = 5000;   // treat GPS fix as stale after this

}  // namespace config
