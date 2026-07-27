// edge_node.ino - ESP32 firmware for a single telemetry node.
//
// Reads a DHT22 temperature/humidity sensor and publishes each reading as a JSON payload to
// edgesense/<NODE_ID>/<sensor> over MQTT, matching edgesense.models.TelemetryReading on the
// service side field-for-field (node_id, sensor, value, unit, ts).
//
// Board: any ESP32 dev board. Wiring: DHT22 data pin -> GPIO 4, VCC -> 3V3, GND -> GND.
// Libraries (Arduino Library Manager): "DHT sensor library" (Adafruit), "PubSubClient", "ArduinoJson".

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// --- fill these in for your network/broker before flashing ---
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* MQTT_BROKER = "192.168.1.100";
const uint16_t MQTT_PORT = 1883;
const char* NODE_ID = "edge-01";
// ---------------------------------------------------------------

#define DHT_PIN 4
#define DHT_TYPE DHT22
const unsigned long PUBLISH_INTERVAL_MS = 10000;

DHT dht(DHT_PIN, DHT_TYPE);
WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);
unsigned long lastPublish = 0;

void connectWifi() {
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("connecting to wifi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println(" connected, ip=" + WiFi.localIP().toString());
}

void connectMqtt() {
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  while (!mqtt.connected()) {
    Serial.print("connecting to mqtt broker...");
    String clientId = String(NODE_ID) + "-" + String(random(0xffff), HEX);
    if (mqtt.connect(clientId.c_str())) {
      Serial.println(" connected");
    } else {
      Serial.println(" failed, rc=" + String(mqtt.state()) + ", retrying in 5s");
      delay(5000);
    }
  }
}

void publishReading(const char* sensor, float value, const char* unit) {
  StaticJsonDocument<192> doc;
  doc["node_id"] = NODE_ID;
  doc["sensor"] = sensor;
  doc["value"] = value;
  doc["unit"] = unit;
  doc["ts"] = (double)millis() / 1000.0;  // real deployments should use NTP-synced epoch time

  char payload[192];
  size_t len = serializeJson(doc, payload);

  String topic = String("edgesense/") + NODE_ID + "/" + sensor;
  mqtt.publish(topic.c_str(), payload, len);
  Serial.println(String(topic) + " -> " + payload);
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  connectWifi();
}

void loop() {
  if (!mqtt.connected()) {
    connectMqtt();
  }
  mqtt.loop();

  unsigned long now = millis();
  if (now - lastPublish >= PUBLISH_INTERVAL_MS) {
    lastPublish = now;
    float temp = dht.readTemperature();
    float humidity = dht.readHumidity();
    if (isnan(temp) || isnan(humidity)) {
      Serial.println("DHT22 read failed, skipping this cycle");
      return;
    }
    publishReading("dht22_temp", temp, "celsius");
    publishReading("dht22_humidity", humidity, "percent");
  }
}
