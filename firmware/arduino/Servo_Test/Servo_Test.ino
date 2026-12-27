#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pwm(0x40);

const int SERVO_CHANNEL = 0;
const int SERVO_FREQUENCY = 50;
const int CENTRE_PULSE = 1500;

void setup()
{
    Serial.begin(115200);
    Wire.begin();

    if (!pwm.begin())
    {
        Serial.println("PCA9685 connection failed");

        while (true)
        {
            delay(1000);
        }
    }

    pwm.setPWMFreq(SERVO_FREQUENCY);
    delay(100);

    // Command neutral position
    pwm.writeMicroseconds(SERVO_CHANNEL, CENTRE_PULSE);
}

void loop()
{
    Serial.println("Neutral position commanded");
    delay(2000);
}