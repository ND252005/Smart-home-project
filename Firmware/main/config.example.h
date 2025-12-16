#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// ==========================================
// 1. CHỌN CHẾ ĐỘ HOẠT ĐỘNG
// ==========================================
// Uncomment dòng dưới để chọn chế độ mong muốn
// #define MAIN_CONTROL
// #define MAIN_SENSOR

// ==========================================
// 2. THÔNG TIN KẾT NỐI
// ==========================================
#define VERSION_CODE "v1.0.0"

// Điền thông tin WiFi của bạn
#define WIFI_SSID       "YOUR_WIFI_SSID"
#define WIFI_PASSWORD   "YOUR_WIFI_PASSWORD"
#define TRY_CONNECT_TIMEOUT 300

// IP của máy chủ chạy Backend (FastAPI)
// Ví dụ: "http://192.168.1.10:8080"
const String SERVER_URL = "http://YOUR_SERVER_IP:YOUR_PORT"; 

// ==========================================
// 3. CẤU HÌNH MQTT
// ==========================================
#define MQTT_HOST       "YOUR_MQTT_BROKER_IP"
#define MQTT_PORT       1883
#define MQTT_USER       "YOUR_MQTT_USER"
#define MQTT_PASSWORD   "YOUR_MQTT_PASSWORD"
#define MQTT_CLIENT_ID  "ESP32_Client_ID"

// ==========================================
// 4. CẤU HÌNH THIẾT BỊ
// ==========================================

#ifdef MAIN_SENSOR
    #define WIFI_SSID_AP        "ESP32_sensor_AP"
    #define WIFI_PASSWORD_AP    "12345678"
    #define SENSOR_DATA_TIMEOUT 5000
    
    String HASHCODE = "YOUR_SENSOR_HASHCODE"; 
#endif

#ifdef MAIN_CONTROL
    #define WIFI_SSID_AP        "ESP32_control_AP"
    #define WIFI_PASSWORD_AP    "12345678"
    #define SAMPLE_TIMEOUT      1000
    #define PING_TIMEOUT        300000
    #define DEVICE_CONTROL_LIMITS 2

    String HASHCODE = "YOUR_CONTROL_HASHCODE";

    // Cấu hình chân GPIO (Thay đổi tùy mạch thực tế)
    int device_pin[2]    = {22, 23};
    int read_pin[2]      = {19, 18};
    bool state_device[2] = {false, false};
#endif

#endif