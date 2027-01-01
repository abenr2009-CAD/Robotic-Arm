# Robotic arm test results

Record one row per run. Keep earlier results when repeating a test. Mark a check as **Pass** or **Fail** only after observing the result. Use **Pending** for checks that still need confirmation.

| ID | Date | Test | Expected result | Observed result | Status |
| --- | --- | --- | --- | --- | --- |
| Setup | 2026-12-26 | Nano ESP32 | Connect to the REPL and blink the onboard LED | MicroPython 1.29.0 on COM9. LED blink confirmed. | **Pass** |
| Bus | 2026-12-26 | MicroPython I²C scan | Detect the connected PCA9685 at 0x40 | No devices detected on this scan. The later servo script completed successfully. | **Fail** |
| 01a | 2026-12-26 | [SG90 script](../tests/micropython/servo_test.py) | Run three cycles on PCA9685 channel 0 and disable PWM | Terminal reported all three cycles and PWM shutdown without errors. | **Pass** |
| 01b | 2026-12-26 | SG90 movement | Move smoothly both ways and return to centre | Smooth movement confirmed during test 01. | **Pass** |
| 02a | 2026-12-26 | [Encoder](../tests/micropython/encoder_test.py) | Count both directions and reset on press | Counted up and down, crossed zero and reset on press. | **Pass** |
| 02b | 2026-12-26 | Encoder accuracy | Match ten physical clicks and reset once during a five-second hold | Click count and hold duration unconfirmed. | **Pending** |
| 03a | 2026-12-26 | [Manual control](../tests/micropython/manual_control_test.py) | Start at 1500 µs, step by 50 µs and stay within 1300-1700 µs | Four steps to each limit from centre. Both limits blocked further commands. Five centre resets reported. | **Pass** |
| 03b | 2026-12-26 | Manual control on the bench | Follow turns smoothly, centre on press, stay still at rest and disable PWM on exit | Physical response, idle behaviour and shutdown unconfirmed. | **Pending** |
| 03C | 2026-12-26 | [Three encoders and servos](../tests/micropython/test_03c.py) | Each encoder controls its own servo on channels 0–2. Turn for 50 µs steps, hold and turn for 10 µs steps, and tap to centre. | Independent control of all three servos confirmed on the bench. | **Pass** |
| 04A | 2026-12-26 | [SH1106 display](../tests/micropython/test_04a.py) | Show the test screen at 0x3C | OLED working on the bench. | **Pass** |
| 04B | 2026-12-26 | [Live servo commands](../tests/micropython/test_04b.py) | Update each motor's angle estimate and pulse width independently | All three controls worked and the OLED updated smoothly. | **Pass** |
| 04C | 2026-12-26 | [Animated servo dials](../tests/micropython/test_04c.py) | Turn each pointer with its encoder and tap to return it to 90 degrees | Animated dials and centre reset passed on the bench. | **Pass** |
| 04D | 2026-12-26 | [OLED arm simulation](../tests/micropython/test_04d.py) | Animate the arm on the OLED using three encoders | Animation worked on the OLED. | **Pass** |
| 05A | 2026-12-26 | [Six servo channels](../tests/micropython/test_05a.py) | Command each servo individually through the terminal | All six channels responded on the bench (CH0–2: 15 kg, CH3–5: SG90). | **Pass** |
| 05B | 2026-12-27 | [Three encoders, six servos](../tests/micropython/test_05b.py) | Switch between ARM and WRIST to control three channels at a time. | Both groups responded to the encoders after the step size was increased. | **Pass** |
| 05C | 2026-12-27 | [Servo calibration](../tests/micropython/test_05c.py) | Save the centre and endpoints of each unloaded servo. | Saved all six calibration files. CH0–5 centres were 1490, 1590, 1550, 1500, 1310 and 1370 µs respectively. All six used 500–2500 µs at 50 Hz. | **Pass** |
| 05D | 2026-12-27 | [Limited travel](../tests/micropython/test_05d.py) | Load the saved centres and restrict each channel to ±150 µs. | The base stopped at 1340 and 1640 µs, matching the test limits around its 1490 µs centre. | **Pass** |
| 05E | 2026-12-27 | [Full calibrated travel](../tests/micropython/test_05e.py) | Use each channel's saved endpoints without the 05D restriction. | All six servos responded with the wider range enabled. | **Pass** |
| 06A | 2026-12-27 | Shared I²C bus | Check whether the two OLEDs have distinct addresses on A4/A5. | The scan returned 0x3C, 0x40 and 0x70. Both OLEDs showed the same image, confirming a shared display address. | **Pass** |
| 06B | 2026-12-27 | [Independent OLEDs](../tests/micropython/test_06b.py) | Address each OLED at 0x3C on a separate bus. | Independent output confirmed during 06C on A4/A5 and A0/A1. | **Pass** |
| 06C | 2026-12-27 | [Dual OLED control and V4 simulation](../tests/micropython/test_06c.py) | Update joint controls and the simulated arm together during manual movement and pose playback. | Both displays updated during encoder control, recording and playback. The arm view used commanded pulses to estimate joint positions. | **Pass** |
| 06D | 2026-12-30 | Coordinated motion and smooth playback | Synchronise servo commands using smooth acceleration and deceleration | Bench test passed | **Pass** |
| 06E | 2026-12-31 | [Saved poses and playback](../tests/micropython/test_06e.py) | Reload saved poses after restarting the script and play them in order. | Loaded all three saved poses, played poses 1 to 3 and held the final pose. Bench test passed. | **Pass** |
| Planned | — | Six rotary encoders | Each encoder controls its assigned servo independently | — | Not run |
| 06 | — | Coordinated motion | Reach all targets together without overshooting or exceeding speed limits | — | Not run |
| 07 | — | Joint calibration | Record each joint’s centre and limits and verify that commands stay within them | — | Not run |

## Repeat test 01

Use one unloaded SG90 on channel 0. From the repository root, run the following command with the Nano connected. Replace COM9 if the port changes.

```powershell
mpremote connect COM9 mount firmware\micropython\drivers run tests\micropython\servo_test.py
```

The script starts at 1500 µs and repeats 1300 → 1700 → 1500 µs three times. Note any jitter, stalling or drift from centre in row 01b.
