#pragma once

// Central pin map for the NightOwls tracker.
// Single source of truth — every module includes this header
// so a wiring change is a one-file edit.

namespace pins {

// UART2 — NEO-6M GPS (ESP32 only reads; TX reserved for future config cmds)
constexpr int GPS_RX = 16;
constexpr int GPS_TX = 17;

// UART1 — SIM800L GSM
constexpr int GSM_RX = 4;
constexpr int GSM_TX = 5;

// I2C — MPU-6500
constexpr int I2C_SDA = 21;
constexpr int I2C_SCL = 22;

// User feedback
constexpr int LED_GREEN = 15;
constexpr int LED_RED   = 13;

}  // namespace pins
