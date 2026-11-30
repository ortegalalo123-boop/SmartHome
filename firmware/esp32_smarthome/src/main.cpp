#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include "secrets.h"

// --- Pines del ESP32 ---
#define PIN_DHT 4
#define TIPO_DHT DHT11   // Cambia a DHT22 si tu sensor es blanco

#define PIN_TRIG 5
#define PIN_ECHO 18      // Recuerda usar divisor resistivo (5V -> 3.3V)

#define RELAY_HAB1 21    // Sala
#define RELAY_HAB2 22    // Recámara
#define RELAY_HAB3 23    // Cocina

// Cambia a true si tu módulo de relés enciende con señal LOW
const bool RELE_ACTIVO_BAJO = false;

DHT dht(PIN_DHT, TIPO_DHT);
WebServer server(80);

// --- Variables de Estado ---
float temperaturaActual = 0.0;
int conteoPersonas = 0;
bool hayPresenciaPuerta = false;
bool estadoLuces[3] = {false, false, false};

// --- Control de Tiempos ---
unsigned long ultimoTiempoTemp = 0;
unsigned long ultimoTiempoPuerta = 0;
unsigned long ultimoEnvioBackend = 0;

const unsigned long INTERVALO_TEMP = 3000;
const unsigned long COOLDOWN_PUERTA = 2000;
const float UMBRAL_PUERTA_CM = 50.0;

void aplicarEstadoLuz(int indice, bool encender) {
  estadoLuces[indice] = encender;
  int pin = (indice == 0) ? RELAY_HAB1 : (indice == 1) ? RELAY_HAB2 : RELAY_HAB3;
  bool nivel = RELE_ACTIVO_BAJO ? !encender : encender;
  digitalWrite(pin, nivel ? HIGH : LOW);
}

float medirDistanciaCm() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  long duracion = pulseIn(PIN_ECHO, HIGH, 30000);
  if (duracion == 0) return 999.0;
  return (duracion * 0.0343) / 2.0;
}

void manejarControlLuz() {
  if (!server.hasArg("hab") || !server.hasArg("estado")) {
    server.send(400, "application/json", "{\"error\":\"Faltan parametros hab o estado\"}");
    return;
  }

  int hab = server.arg("hab").toInt();
  int estado = server.arg("estado").toInt();
  bool encender = (estado == 1);

  if (hab == 0) {
    for (int i = 0; i < 3; i++) aplicarEstadoLuz(i, encender);
  } else if (hab >= 1 && hab <= 3) {
    aplicarEstadoLuz(hab - 1, encender);
  } else {
    server.send(400, "application/json", "{\"error\":\"Habitacion invalida\"}");
    return;
  }

  JsonDocument doc;
  doc["ok"] = true;
  doc["hab1"] = estadoLuces[0];
  doc["hab2"] = estadoLuces[1];
  doc["hab3"] = estadoLuces[2];

  String respuesta;
  serializeJson(doc, respuesta);
  server.send(200, "application/json", respuesta);
}

void manejarEstado() {
  JsonDocument doc;
  doc["temperatura"] = temperaturaActual;
  doc["presencia_puerta"] = hayPresenciaPuerta;
  doc["conteo_personas"] = conteoPersonas;
  doc["hab1"] = estadoLuces[0];
  doc["hab2"] = estadoLuces[1];
  doc["hab3"] = estadoLuces[2];

  String respuesta;
  serializeJson(doc, respuesta);
  server.send(200, "application/json", respuesta);
}

void enviarDatosBackend(bool nuevoIngreso) {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");

  JsonDocument doc;
  doc["temperatura"] = temperaturaActual;
  doc["presencia_puerta"] = hayPresenciaPuerta;
  doc["conteo_personas"] = conteoPersonas;
  doc["nuevo_ingreso"] = nuevoIngreso;
  doc["hab1"] = estadoLuces[0];
  doc["hab2"] = estadoLuces[1];
  doc["hab3"] = estadoLuces[2];

  String payload;
  serializeJson(doc, payload);
  http.POST(payload);
  http.end();
}

void setup() {
  Serial.begin(115200);
  dht.begin();

  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);

  pinMode(RELAY_HAB1, OUTPUT);
  pinMode(RELAY_HAB2, OUTPUT);
  pinMode(RELAY_HAB3, OUTPUT);

  for (int i = 0; i < 3; i++) aplicarEstadoLuz(i, false);

  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Conectando a WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nConectado! IP del ESP32: " + WiFi.localIP().toString());

  server.on("/luz", HTTP_GET, manejarControlLuz);
  server.on("/estado", HTTP_GET, manejarEstado);
  server.begin();
}

void loop() {
  server.handleClient();
  unsigned long ahora = millis();

  float dist = medirDistanciaCm();
  bool detectadoAhora = (dist > 2.0 && dist <= UMBRAL_PUERTA_CM);

  if (detectadoAhora && !hayPresenciaPuerta && (ahora - ultimoTiempoPuerta > COOLDOWN_PUERTA)) {
    hayPresenciaPuerta = true;
    conteoPersonas++;
    ultimoTiempoPuerta = ahora;
    Serial.printf("Ingreso detectado (%.1f cm). Total: %d\n", dist, conteoPersonas);
    enviarDatosBackend(true);
  } else if (!detectadoAhora && hayPresenciaPuerta) {
    hayPresenciaPuerta = false;
  }

  if (ahora - ultimoTiempoTemp >= INTERVALO_TEMP) {
    ultimoTiempoTemp = ahora;
    float t = dht.readTemperature();
    if (!isnan(t)) {
      temperaturaActual = t;
    }
  }

  if (ahora - ultimoEnvioBackend >= 5000) {
    ultimoEnvioBackend = ahora;
    enviarDatosBackend(false);
  }
}