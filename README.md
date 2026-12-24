# 3D-Printed Robotic Arm

A programmable robotic arm developed using Fusion 360,
3D printing, embedded C++ and an Arduino Nano ESP32.

The aim of this project is to develop my understanding of
robotics, mechanical design, embedded systems, electronics
and control engineering through building a functional
robotic arm.

## Project Status

🚧 In development

## Features

- [x] 3D modelling using Fusion 360
- [x] PETG component manufacturing
- [x] I2C communication
- [x] PCA9685 servo control
- [x] Individual servo testing and centring
- [ ] Mechanical assembly
- [ ] Rotary encoder joint control
- [ ] Dual OLED display integration
- [ ] Joint limit calibration
- [ ] Smooth multi-axis movement
- [ ] Programmable movement sequences
- [ ] Custom 3D-printed control console

## Hardware

| Component | Quantity |
|---|---:|
| Arduino Nano ESP32 | 1 |
| PCA9685 16-channel PWM driver | 1 |
| Miuzei MZ996 metal gear servo | 4 |
| SG90 micro servo | 2 |
| Rotary encoder | 6 |
| 1.3-inch OLED display | 2 |
| 5V 10A power supply | 1 |
| PETG HF filament | As required |

## Software and Tools

- Fusion 360
- Visual Studio Code
- Arduino CLI
- C++
- Git and GitHub
- ELEGOO Centauri Carbon

## System Architecture

The Arduino Nano ESP32 acts as the main controller,
processing user inputs and communicating with the
PCA9685 servo driver over I2C.

The PCA9685 generates PWM signals for the individual
servo motors. A separate 5V power supply provides
power to the motors.

Rotary encoders will provide manual joint control,
while two OLED displays will provide command and
system information.

## Communication

| Parameter | Value |
|---|---|
| Protocol | I2C |
| PCA9685 address | 0x40 |
| SDA | A4 |
| SCL | A5 |
| Logic voltage | 3.3V |
| Servo supply | 5V |
| PWM frequency | 50Hz |
| Neutral pulse width | 1500µs |

## Repository Structure

- `firmware/` — Embedded C++ programs
- `hardware/` — Components and circuit documentation
- `cad/` — Fusion 360 models and STL files
- `documentation/` — Assembly and calibration guides
- `media/` — Project photographs

## Firmware

The project uses Arduino CLI with the Arduino ESP32 core.

### Install dependencies

```powershell
arduino-cli core install arduino:esp32
arduino-cli lib install "Adafruit PWM Servo Driver Library"
```

### Compile

```powershell
arduino-cli compile --fqbn arduino:esp32:nano_nora .\firmware\Servo_Test
```

### Upload

```powershell
arduino-cli upload -p COM8 --fqbn arduino:esp32:nano_nora .\firmware\Servo_Test
```

Replace COM8 with the appropriate serial port.

## Engineering Concepts

- Computer-aided design
- Additive manufacturing
- Mechanical tolerances
- Pulse width modulation
- I2C communication
- Embedded programming
- Power distribution
- Polling and interrupts
- Servo calibration
- Modular software development

## Documentation

- [Bill of Materials](hardware/components/BOM.md)
- [Assembly Guide](documentation/assembly/Assembly.md)
- [Calibration](documentation/calibration/Calibration.md)
- [Troubleshooting](documentation/troubleshooting/Issues.md)
- [Development History](CHANGELOG.md)

## Future Development

- Inverse kinematics
- Wireless control
- Recorded movement playback
- Computer vision integration
- Automated object manipulation

## Acknowledgements

CAD tutorial references and third-party resources
will be documented as the project develops.