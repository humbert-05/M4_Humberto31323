#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <LiquidCrystal_I2C.h>

// --- CONFIGURAÇÕES ---
const char* mqtt_server = "broker.hivemq.com";
const char* topic_input = "humberto/estufa/2026";        
const char* topic_command = "projeto/humberto/bomba";      

#define PIN_LED_VERDE 26   
#define PIN_LED_AZUL 27      
#define PIN_BOMBA_RELAY 25  

LiquidCrystal_I2C lcd(0x27, 16, 2);
WiFiClient espClient;
PubSubClient client(espClient);

// --- VARIÁVEIS DE CONTROLO ---
unsigned long ultimaMensagem = 0;
bool bombaAtiva = false;
bool ativo = false; // <--- AQUI ESTAVA O ERRO (DECLARAÇÃO)

void callback(char* topic, byte* payload, unsigned int length) {
  char msg[length + 1];
  memcpy(msg, payload, length);
  msg[length] = '\0';
  String message = String(msg);
  message.toUpperCase(); 

  // --- 1. COMANDO DA BOMBA (PRIORIDADE) ---
  if (String(topic) == topic_command) {
    if (message.indexOf("ON") >= 0) {
      bombaAtiva = true;
      digitalWrite(PIN_LED_AZUL, HIGH);
      digitalWrite(PIN_BOMBA_RELAY, HIGH);
      digitalWrite(PIN_LED_VERDE, LOW);
      
      lcd.clear();
      lcd.setCursor(0, 0);
      lcd.print("!!! ALERTA !!!");
      lcd.setCursor(0, 1);
      lcd.print("BOMBA: LIGADA");
    } 
    else if (message.indexOf("OFF") >= 0) {
      bombaAtiva = false;
      digitalWrite(PIN_LED_AZUL, LOW);
      digitalWrite(PIN_BOMBA_RELAY, LOW);
      lcd.clear();
      lcd.print("BOMBA: DESLIGADA");
    }
  }

  // --- 2. RECEÇÃO DE DADOS (H e T) ---
  if (String(topic) == topic_input) {
    ultimaMensagem = millis();
    ativo = true;

    if (!bombaAtiva) {
      digitalWrite(PIN_LED_VERDE, HIGH);
      StaticJsonDocument<200> doc;
      deserializeJson(doc, msg);
      float hum = doc["soil_moisture"] | 0.0;
      float temp = doc["soil_temperature"] | 0.0;

      lcd.setCursor(0, 0);
      lcd.print("H:"); lcd.print(hum, 1); lcd.print("% T:"); lcd.print(temp, 1); lcd.print("C  ");
      lcd.setCursor(0, 1);
      lcd.print("DADOS ENTRANDO  ");
    }
  }
}

void setup() {
  pinMode(PIN_LED_VERDE, OUTPUT);
  pinMode(PIN_LED_AZUL, OUTPUT);
  pinMode(PIN_BOMBA_RELAY, OUTPUT);
  
  lcd.init(); 
  lcd.backlight();

  // TESTE INICIAL
  lcd.print("SISTEMA INI...");
  digitalWrite(PIN_LED_VERDE, HIGH);
  digitalWrite(PIN_LED_AZUL, HIGH);
  digitalWrite(PIN_BOMBA_RELAY, HIGH);
  delay(2000);
  digitalWrite(PIN_LED_VERDE, LOW);
  digitalWrite(PIN_LED_AZUL, LOW);
  digitalWrite(PIN_BOMBA_RELAY, LOW);
  lcd.clear();

  WiFi.begin("Wokwi-GUEST", "");
  while (WiFi.status() != WL_CONNECTED) delay(100);
  
  client.setServer(mqtt_server, 1883);
  client.setCallback(callback);
}

void reconnect() {
  while (!client.connected()) {
    String clientId = "ESP32_Humberto_" + String(random(0xffff), HEX);
    if (client.connect(clientId.c_str())) {
      client.subscribe(topic_input);   
      client.subscribe(topic_command); 
    } else delay(5000);
  }
}

void loop() {
  if (!client.connected()) reconnect();
  client.loop();

  // --- 3. LOGICA DO "AGUARDANDO DADOS" ---
  // Se passarem mais de 10 segundos sem dados e a bomba estiver off
  if (millis() - ultimaMensagem > 10000 && !bombaAtiva) {
    if (ativo == true) { 
       lcd.clear();
       ativo = false;
    }
    digitalWrite(PIN_LED_VERDE, LOW);
    lcd.setCursor(0, 0);
    lcd.print("SISTEMA ONLINE  ");
    lcd.setCursor(0, 1);
    lcd.print("AGUARDANDO DADOS");
  }
}
