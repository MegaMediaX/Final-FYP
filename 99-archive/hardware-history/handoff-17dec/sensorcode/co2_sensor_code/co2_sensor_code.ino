/*
  ============================================================================
  Code of CO2 sensor (MH-Z14A)  -  FYP Mushroom Chamber, sensor controller
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Sensor   : Winsen MH-Z14A NDIR CO2 sensor, 0-5000 ppm, UART 9600 8N1
  Libraries: none (uses HardwareSerial UART2)
  Wiring   : 7-wire cable on connector J3 (Winsen pin table)
             RED    (pin 23, Vin)  -> 5V / VIN   (4.5-5.5 V, NOT 3V3)
             BLACK  (pin 22, GND)  -> GND
             GREEN  (pin 25, TXD)  -> GPIO16 (ESP32 RX2)
             BLUE   (pin 24, RXD)  -> GPIO17 (ESP32 TX2)
             YELLOW (PWM), WHITE (analog), BROWN (HD) -> not connected, taped
             (HD held LOW for 7 s forces a 400 ppm zero calibration)
  UART level is 3.3 V TTL, so no level shifter is needed.
  Final chamber supply: S-100-5 5 V through a 1 A fuse, 100 uF across Vin/GND.
  Shares the board with: DS18B20 (GPIO33), soil (GPIO26/34), DHT22 (GPIO27).

  HOW TO USE IN THE MAIN PROJECT
    1. Copy the "MH-Z14A CO2 MODULE" block into the main program.
    2. Call co2Begin() once in setup().
    3. Call co2Update() in every loop() pass (non-blocking, no delay()).
    4. Use the results:
         co2Ppm        -> CO2 concentration in ppm (-1 if no valid reading)
         co2SensorOk   -> true / false (fault after 3 bad replies in a row)
         co2WarmingUp  -> true during the first 3 minutes (values not final)
  ============================================================================
*/

// ======================== MH-Z14A CO2 MODULE ================================
// ---- configuration ----
const int      CO2_RX_PIN          = 16;      // ESP32 RX2  <- sensor TXD (green)
const int      CO2_TX_PIN          = 17;      // ESP32 TX2  -> sensor RXD (blue)
const uint32_t CO2_BAUD            = 9600;
const uint32_t CO2_READ_INTERVAL_MS = 5000;   // one reading every 5 s
const uint32_t CO2_REPLY_TIMEOUT_MS = 200;    // reply arrives in about 10 ms
const uint32_t CO2_WARMUP_MS       = 180000;  // 3 min preheat (datasheet)
const uint8_t  CO2_MAX_FAILS       = 3;
const bool     CO2_DISABLE_ABC     = true;    // closed chamber is not at 400 ppm daily

// ---- results ----
int  co2Ppm       = -1;
bool co2SensorOk  = false;
bool co2WarmingUp = true;

// ---- internal ----
HardwareSerial co2Serial(2);
static const uint8_t CO2_CMD_READ[9]    = {0xFF, 0x01, 0x86, 0, 0, 0, 0, 0, 0x79};
static const uint8_t CO2_CMD_ABC_OFF[9] = {0xFF, 0x01, 0x79, 0, 0, 0, 0, 0, 0x86};
enum Co2State { CO2_IDLE, CO2_WAIT_REPLY };
static Co2State co2State    = CO2_IDLE;
static uint32_t co2LastTime = 0;
static uint32_t co2StartMs  = 0;
static uint8_t  co2Buf[9];
static uint8_t  co2BufLen   = 0;
static uint8_t  co2FailCnt  = 0;

static uint8_t co2Checksum(const uint8_t *p) {   // datasheet: (~sum of bytes 1..7) + 1
  uint8_t s = 0;
  for (int i = 1; i < 8; i++) s += p[i];
  return (uint8_t)(~s + 1);
}

static void co2Fail() {
  if (++co2FailCnt >= CO2_MAX_FAILS) { co2Ppm = -1; co2SensorOk = false; }
}

void co2Begin() {
  co2Serial.begin(CO2_BAUD, SERIAL_8N1, CO2_RX_PIN, CO2_TX_PIN);
  co2StartMs = millis();
  if (CO2_DISABLE_ABC) co2Serial.write(CO2_CMD_ABC_OFF, 9);
  co2LastTime = millis() - CO2_READ_INTERVAL_MS + 1000;   // first request after 1 s
}

// Call every loop(). Returns true when a new reading (or failure) is available.
bool co2Update() {
  uint32_t now = millis();
  co2WarmingUp = (now - co2StartMs) < CO2_WARMUP_MS;

  if (co2State == CO2_IDLE) {
    if (now - co2LastTime < CO2_READ_INTERVAL_MS) return false;
    while (co2Serial.available()) co2Serial.read();         // flush old bytes
    co2Serial.write(CO2_CMD_READ, 9);
    co2LastTime = now; co2BufLen = 0; co2State = CO2_WAIT_REPLY;
    return false;
  }

  // CO2_WAIT_REPLY: collect 9 bytes starting with 0xFF 0x86
  while (co2Serial.available() && co2BufLen < 9) {
    uint8_t b = co2Serial.read();
    if (co2BufLen == 0 && b != 0xFF) continue;
    if (co2BufLen == 1 && b != 0x86) { co2BufLen = 0; continue; }
    co2Buf[co2BufLen++] = b;
  }
  if (co2BufLen == 9) {
    co2State = CO2_IDLE;
    if (co2Checksum(co2Buf) == co2Buf[8]) {
      int ppm = co2Buf[2] * 256 + co2Buf[3];
      if (ppm >= 0 && ppm <= 10000) { co2Ppm = ppm; co2SensorOk = true; co2FailCnt = 0; }
      else co2Fail();
    } else co2Fail();
    return true;
  }
  if (now - co2LastTime > CO2_REPLY_TIMEOUT_MS) {            // no / short reply
    co2State = CO2_IDLE; co2Fail();
    return true;
  }
  return false;
}
// ====================== END OF MH-Z14A CO2 MODULE ===========================


// ---------------------------------------------------------------------------
// Stand-alone use: one line per reading, e.g.  CO2,ppm=652,warmup=0
// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("MH-Z14A CO2 sensor (UART2 RX16/TX17) started - warm-up 3 min");
  co2Begin();
}

void loop() {
  if (co2Update()) {
    if (co2SensorOk) {
      Serial.printf("CO2,ppm=%d,warmup=%d\n", co2Ppm, co2WarmingUp ? 1 : 0);
    } else if (co2FailCnt >= CO2_MAX_FAILS) {
      Serial.println("CO2,ERROR=no valid reply (check GREEN->GPIO16, BLUE->GPIO17, RED->5V, BLACK->GND)");
    }
  }
}
