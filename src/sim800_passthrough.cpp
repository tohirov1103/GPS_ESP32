// SIM800L AT-command passthrough — temporary bring-up firmware.
//
// Bridges USB serial (115200) <-> SIM800L UART (9600, on UART1) so you can
// type AT commands in the serial monitor and see the module's replies
// live. Lines are buffered until Enter, then shipped with CRLF so the
// SIM800L accepts them regardless of monitor line-ending settings.
//
// Build & flash:
//   pio run -e sim800passthrough -t upload
//   pio device monitor -e sim800passthrough
//
// When done, flash the real tracker firmware again:
//   pio run -e esp32doit-devkit-v1 -t upload
//
// First commands to try:
//   AT           -> OK                  (module alive, UART wired correctly)
//   ATE0         -> OK                  (turn off echo so output is cleaner)
//   ATI          -> model + firmware    (e.g. SIM800 R14.18)
//   AT+CSQ       -> e.g. "+CSQ: 14,0"   (xx,99 = no signal; with antenna,
//                                        xx should be roughly 10-31)
//   AT+CPIN?     -> READY / SIM PIN /   (no SIM yet -> "+CME ERROR: 10")
//                   NOT INSERTED
//   AT+CREG?     -> +CREG: 0,1 or 0,5   (registered home / roaming)

#include <Arduino.h>
#include "pins.h"

namespace {

HardwareSerial sim(1);                 // UART1 -> SIM800L
constexpr uint32_t SIM_BAUD = 9600;    // SIM800L factory default

}  // namespace

void setup() {
  Serial.begin(115200);
  delay(200);

  sim.begin(SIM_BAUD, SERIAL_8N1, pins::GSM_RX, pins::GSM_TX);

  Serial.println();
  Serial.println(F("=================================================="));
  Serial.println(F(" SIM800L AT passthrough"));
  Serial.println(F("=================================================="));
  Serial.printf("UART1  : RX=GPIO%d (<- SIM TXD), TX=GPIO%d (-> SIM RXD)\n",
                pins::GSM_RX, pins::GSM_TX);
  Serial.printf("Baud   : %lu (SIM800L factory default)\n",
                static_cast<unsigned long>(SIM_BAUD));
  Serial.println(F("Type AT commands and press Enter. CRLF is appended."));
  Serial.println(F("--------------------------------------------------"));
}

void loop() {
  // USB -> SIM: buffer a line, ship it with CRLF on newline.
  static String lineBuf;
  while (Serial.available()) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\r' || c == '\n') {
      if (lineBuf.length() > 0) {
        sim.print(lineBuf);
        sim.print("\r\n");
        lineBuf = "";
      }
    } else {
      lineBuf += c;
      if (lineBuf.length() >= 240) {    // safety: flush pathologically long input
        sim.print(lineBuf);
        sim.print("\r\n");
        lineBuf = "";
      }
    }
  }

  // SIM -> USB: straight pass-through.
  while (sim.available()) {
    Serial.write(sim.read());
  }
}
