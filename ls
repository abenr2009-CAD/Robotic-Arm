[1mdiff --git a/tests/micropython/test_06c.py b/tests/micropython/test_06d.py[m
[1mindex 26c8f20..a666d30 100644[m
[1m--- a/tests/micropython/test_06c.py[m
[1m+++ b/tests/micropython/test_06d.py[m
[36m@@ -23,6 +23,11 @@[m [mFINE = 10[m
 RAMP = 10[m
 PERIOD_MS = 20[m
 [m
[32m+[m[32m# Coordinated playback settings[m
[32m+[m[32mMIN_MOVE_MS = 1000[m
[32m+[m[32mMAX_SPEED_US_S = 500[m
[32m+[m[32mPOSE_PAUSE_MS = 700[m
[32m+[m
 [m
 def calibration(root):[m
     files = os.listdir(root)[m
[36m@@ -179,6 +184,37 @@[m [mdef flush_part(screen, part):[m
     screen._commands(0xB0 | page, col & 15, 0x10 | (col >> 4))[m
     screen.bus.writeto(screen.address, b'\x40' + screen.pixels[start:start+16])[m
 [m
[32m+[m[32mdef plan_motion(values, goals, centres, now):[m
[32m+[m[32m    start = [[m
[32m+[m[32m        centres[ch] if values[ch] is None else values[ch][m
[32m+[m[32m        for ch in range(6)[m
[32m+[m[32m    ][m
[32m+[m
[32m+[m[32m    distance = max([m
[32m+[m[32m        abs(goals[ch] - start[ch])[m
[32m+[m[32m        if goals[ch] is not None else 0[m
[32m+[m[32m        for ch in range(6)[m
[32m+[m[32m    )[m
[32m+[m
[32m+[m[32m    duration = max([m
[32m+[m[32m        MIN_MOVE_MS,[m
[32m+[m[32m        (distance * 1500 + MAX_SPEED_US_S - 1)[m
[32m+[m[32m        // MAX_SPEED_US_S[m
[32m+[m[32m    )[m
[32m+[m
[32m+[m[32m    return start, now, duration[m
[32m+[m
[32m+[m
[32m+[m[32mdef motion_pulse(start, target, elapsed, duration):[m
[32m+[m[32m    if elapsed >= duration:[m
[32m+[m[32m        return target[m
[32m+[m
[32m+[m[32m    t = max(0, elapsed) / duration[m
[32m+[m
[32m+[m[32m    # Smoothstep acceleration and deceleration[m
[32m+[m[32m    progress = t * t * (3 - 2 * t)[m
[32m+[m
[32m+[m[32m    return round(start + (target - start) * progress)[m
 [m
 def main():[m
     bus = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)[m
[36m@@ -201,11 +237,12 @@[m [mdef main():[m
         poses = [][m
         playing = -1[m
         reached = None[m
[32m+[m[32m        motion = None[m
         draw(screen, mode, values, len(poses), playing)[m
         screen.show()[m
         simulate(view, values, centres, limits, active)[m
         view.show()[m
[31m-        print('06C READY - PWM off. Secure loose servos without horns. Switch servo power on.')[m
[32m+[m[32m        print('06D READY - PWM off. Secure loose servos without horns. Switch servo power on.')[m
         print('Tap to centre, turn to move. Turn: 50 us. Hold + turn: 10 us fine control. Hold 1 still for 1s to switch. Ctrl-C stops.')[m
         print('Hold 2 still for 1s to capture a pose. Hold 3 for 1s and release to play once.')[m
         print('Any button or turn stops playback and disables PWM. Up to 20 poses in RAM.')[m
[36m@@ -228,10 +265,10 @@[m [mdef main():[m
                     playing = -1[m
                     blocked = dirty = True[m
                     print('Stopped - all outputs off')[m
[31m-                elif goals == values:[m
[32m+[m[32m                elif goals == values and (motion is None or ticks_diff(now, motion[1]) >= motion[2]):[m
                     if reached is None:[m
                         reached = now[m
[31m-                    elif ticks_diff(now, reached) >= 700:[m
[32m+[m[32m                    elif ticks_diff(now, reached) >= POSE_PAUSE_MS:[m
                         playing += 1[m
                         reached = None[m
                         dirty = True[m
[36m@@ -240,6 +277,9 @@[m [mdef main():[m
                             print('Playback complete - holding final pose')[m
                         else:[m
                             goals = list(poses[playing])[m
[32m+[m[32m                            motion = plan_motion([m
[32m+[m[32m    values, goals, centres, now[m
[32m+[m[32m)[m
                             print('Playing pose', playing + 1)[m
             elif blocked:[m
                 if all(k.stable_button and k.last_button for k in enc):[m
[36m@@ -291,6 +331,9 @@[m [mdef main():[m
                                 playing = 0[m
                                 reached = None[m
                                 goals = list(poses[0])[m
[32m+[m[32m                                motion = plan_motion([m
[32m+[m[32m    values, goals, centres, now[m
[32m+[m[32m)[m
                                 print('Playing pose 1')[m
                             blocked = dirty = True[m
                             pressed = [None] * 3[m
[36m@@ -318,13 +361,30 @@[m [mdef main():[m
                         dirty = True[m
                     if goal is None or current == goal:[m
                         continue[m
[31m-                    pulse = centres[ch] if current is None else current + max(-RAMP, min(RAMP, goal-current))[m
[32m+[m[32m                    if current is None:[m
[32m+[m[32m                        pulse = centres[ch][m
[32m+[m
[32m+[m[32m                    elif playing >= 0 and motion is not None:[m
[32m+[m[32m                        start, started, duration = motion[m
[32m+[m
[32m+[m[32m                        pulse = motion_pulse([m
[32m+[m[32m                            start[ch],[m
[32m+[m[32m                            goal,[m
[32m+[m[32m                            ticks_diff(now, started),[m
[32m+[m[32m                            duration[m
[32m+[m[32m                        )[m
[32m+[m[32m                    else:[m
[32m+[m[32m                        pulse = current + max([m
[32m+[m[32m                            -RAMP,[m
[32m+[m[32m                            min(RAMP, goal - current)[m
[32m+[m[32m                        )[m
[32m+[m[32m                    lo, hi = limits[ch][m
[32m+[m[32m                    pulse = max(lo, min(hi, pulse))[m
                     if playing >= 0:[m
                         active = ch[m
                     driver.set_pulse(ch, pulse)[m
                     values[ch] = pulse[m
                     dirty = True[m
[31m-[m
             # Alternate 16-byte transfers so we poll the knobs between writes.[m
             if chunk == 128 and dirty:[m
                 draw(screen, mode, values, len(poses), playing)[m
[36m@@ -337,7 +397,7 @@[m [mdef main():[m
             else:[m
                 sleep_ms(1)[m
     except KeyboardInterrupt:[m
[31m-        print('Stopping 06C')[m
[32m+[m[32m        print('Stopping 06D')[m
     finally:[m
         disable_all(driver)[m
         print('CH0-5 PWM disabled. Switch servo supply off.')[m
