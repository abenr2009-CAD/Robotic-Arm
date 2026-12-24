# Engineering Troubleshooting Log

## 001 — Arduino header files not recognised

**Date:** 23 December 2026  
**Status:** Resolved

### Problem
VS Code IntelliSense could not locate Arduino.h
and Wire.h.

### Cause
The ESP32 board package was initially missing,
and IntelliSense was incorrectly configured.

### Solution
Installed the Arduino ESP32 core and configured
the compiler and include paths in c_cpp_properties.json.

---

## 002 — DFU firmware upload failure

**Date:** 23 December 2026  
**Status:** Resolved

### Problem
Firmware compilation succeeded, but uploading
failed with exit status 74.

### Error
LIBUSB_ERROR_NOT_FOUND

### Diagnosis
Windows identified the Arduino DFU interface
with Device Manager error code 28.

### Solution
Manually installed nanoesp32.inf using PnPUtil
with administrator privileges.

### Result
Firmware successfully uploaded through COM8.

---

## 003 — Adafruit library detection

**Date:** 23 December 2026  
**Status:** Resolved

### Problem
IntelliSense could not locate the Adafruit PWM
Servo Driver library.

### Cause
Arduino CLI installed the libraries inside the
OneDrive Documents directory.

### Solution
Updated the recursive library include path.

---

## 004 — Servo failed to move

**Date:** 23 December 2026  
**Status:** Resolved

### Problem
The servo remained stationary after uploading
the movement program.

### Cause
The updated source code had not been saved
before compilation.

### Solution
Saved the source file, recompiled and uploaded
the updated firmware.

### Lesson
Always verify the saved source code before
compilation and hardware testing.V