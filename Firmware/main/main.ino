#include <WiFi.h>
#include <WiFiManager.h>
#include <ArduinoJson.h>
#include <MQTTProtocol.h>
#include "config.h"

#ifdef MAIN_SENSOR
	#include <TFT_eSPI.h>
	TFT_eSPI tft = TFT_eSPI();
	#include "Dashboard.h"

	#include "DHT.h"
	#define DHT_TYPE DHT11
	#define DHT_PIN 4     // Chân kết nối với cảm biến nhiệt độ/ độ ẩm DHT
	DHT dht(DHT_PIN, DHT_TYPE); //khai báo thư viện dht

	#define MQ2_PIN 35    // Chân kết nối với cảm biến phát hiện khí gas MQ2

	//Biến thời gian sensor
	unsigned long last_time_sensor_status  	= 0; 
#endif

#ifdef MAIN_CONTROL
	// --- BIẾN TOÀN CỤC ---
	//Biến thời gian 
	unsigned long last_time_control_status 	= 0;
	unsigned long last_time_healthcheck  	= 0;

	// Biến đếm trong ngắt (volatile)
	volatile unsigned long changeCount1 = 0; 
	volatile unsigned long changeCount2 = 0; 

	// Biến lưu tần số hiển thị
	bool last_state_1 = false; 
	bool last_state_2 = false;

	portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED; 

	// --- HÀM NGẮT (ISR) ---
	// Ngắt cho Kênh 1
	void IRAM_ATTR onChange1() {
	changeCount1++;
	}

	// Ngắt cho Kênh 2
	void IRAM_ATTR onChange2() {
	changeCount2++;
	}

#endif


//Khai báo class MQTT
MQTT* mqtt;

void setup() {

	Serial.begin(115200);

#ifdef MAIN_SENSOR
	// Init monitor
	tft.init();
	tft.setRotation(1); // set landscape
	
	// Draw UI
	drawDashboardInterface();

	pinMode(MQ2_PIN, INPUT);
	dht.begin();
#endif

#ifdef MAIN_CONTROL
	//define pin out 
	for(int i = 0; i < DEVICE_CONTROL_LIMITS; i++) {
		pinMode(device_pin[i], OUTPUT);
		pinMode(read_pin[i], INPUT);
	}
	// --- SETUP KÊNH 1 ---
  	attachInterrupt(digitalPinToInterrupt(read_pin[0]), onChange1, RISING);
  	// --- SETUP KÊNH 2 ---
  	attachInterrupt(digitalPinToInterrupt(read_pin[1]), onChange2, RISING);
#endif


	WiFiManager wm;
	if (!wm.autoConnect(WIFI_SSID_AP, WIFI_PASSWORD_AP)) {
		Serial.println("Connected is not successful, esp will restart...");
		delay(3000);
		ESP.restart();
		}

	Serial.print("Connecting to WiFi ");
  	Serial.println(WiFi.localIP());
	while (WiFi.status() != WL_CONNECTED) {
		delay(500);
		Serial.print(".");
	}

	 	delay(1000);
		mqtt = new MQTT(MQTT_HOST, MQTT_PORT);
		mqtt->setCredentials(MQTT_USER, MQTT_PASSWORD);
		mqtt->begin();
}

void loop() {

	if(mqtt) mqtt->loop();

	#ifdef MAIN_SENSOR
		if(millis() - last_time_sensor_status > SENSOR_DATA_TIMEOUT) {
			int gas_dectect = analogRead(MQ2_PIN);
			int humidity = dht.readHumidity();
			int temperature = dht.readTemperature();
			updateDashboard(temperature, humidity, gas_dectect);
			mqtt->PublishStateSensor(temperature, humidity, gas_dectect);
			last_time_sensor_status = millis();
		}
	#endif

	#ifdef MAIN_CONTROL
		if(millis() - last_time_control_status > SAMPLE_TIMEOUT) {
			portENTER_CRITICAL(&mux);
			unsigned long count1 = changeCount1; changeCount1 = 0;
			unsigned long count2 = changeCount2; changeCount2 = 0;
			portEXIT_CRITICAL(&mux);
			
			state_device[0] = (count1>150) ? true : false;
			state_device[1] = (count2>150) ? true : false;
			
			if(last_state_1 != state_device[0] || last_state_2 != state_device[1]) {
				mqtt->PublishStateController("device_1", state_device[0], "device_2", state_device[1]);
				last_state_1 = state_device[0];
				last_state_2 = state_device[1];
			}
			last_time_control_status = millis();
		}

		if(millis() - last_time_healthcheck > PING_TIMEOUT) {
			mqtt->PublishStateController("device_1", state_device[0], "device_2", state_device[1]);
			last_time_healthcheck = millis();
		}
	#endif

}


