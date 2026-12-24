#include <Arduino.h>
#include <Wire.h>

void setup()
{
    Serial.begin(115200);

    // Initialise I2C using A4 (SDA) and A5 (SCL)
    Wire.begin();

    delay(2000);
    Serial.println("Robotic Arm - I2C Scanner");
}

void loop()
{
    int devices = 0;

    Serial.println("Scanning...");

    // Check each usable I2C address
    for (byte address = 8; address < 120; address++)
    {
        Wire.beginTransmission(address);

        byte error = Wire.endTransmission();

        // Acknowledgement received
        if (error == 0)
        {
            Serial.print("Device found at 0x");
            Serial.println(address, HEX);

            devices++;
        }
    }

    if (devices == 0)
    {
        Serial.println("No devices detected.");
    }

    Serial.println("Scan complete.\n");

    delay(3000);
}