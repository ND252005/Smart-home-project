#include "config.h"

String SERVER_URL = "http://192.168.56.1:8080";
// String SERVER_URL = "http://192.168.31.136:8000";

#ifdef MAIN_SENSOR
    String HASHCODE = "0f612e8d8268c825";
#endif

#ifdef MAIN_CONTROL
    String HASHCODE = "c65c44e553b2d0cf";
    int device_pin[2]   = {22, 23};
    int read_pin[2]     = {19, 18};
    bool state_device[2] = {false, false};
#endif
