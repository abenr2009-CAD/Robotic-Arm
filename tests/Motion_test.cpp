// PC test for the arm's motion planning. In a Visual Studio x64 command prompt:
//   cl /EHsc /W4 tests\Motion_test.cpp && Motion_test.exe
#include "../firmware/Arm_Control/Motion.h"
#include <cstdio>

static int failures = 0;
static void check(bool ok, const char *what)
{
    printf("%s  %s\n", ok ? "ok  " : "FAIL", what);
    if (!ok) failures++;
}

int main()
{
    Joint j[JOINT_COUNT];
    for (int i = 0; i < JOINT_COUNT; i++) j[i] = {"j", (uint8_t)i, 1000, 1500, 2000, 20.0f + 10 * i};

    check(fabsf(toMicros(j[0], 45) - 2000) < 0.01f, "45 degrees is 2000 us");
    check(inRange(j[0], 45) && inRange(j[0], -45), "limits themselves are allowed");
    check(!inRange(j[0], 45.5f) && !inRange(j[0], -45.5f), "beyond limits is refused");
    check(!inRange(j[0], NAN), "NaN is refused");

    const float target[JOINT_COUNT] = {45, -45, 30, 0, 10, -5};
    const uint32_t starts[] = {1000u, 0xFFFFFF00u};  // the second wraps millis()
    for (uint32_t start : starts)
    {
        Motion m;
        m.begin(j, target, 0.5f, start);
        bool speedOk = true, boundsOk = true, together = true;
        float previous[JOINT_COUNT] = {};
        for (uint32_t t = 0; t < m.duration(); t += 20)
        {
            m.update(start + t);
            const float progress = m.position[0] / target[0];
            for (int i = 0; i < JOINT_COUNT; i++)
            {
                if (fabsf(m.position[i] - previous[i]) / 0.02f > j[i].maxSpeed * 0.5f * 1.01f) speedOk = false;
                if (fabsf(m.position[i]) > fabsf(target[i]) + 0.001f) boundsOk = false;
                if (fabsf(m.position[i] - target[i] * progress) > 0.01f) together = false;
                previous[i] = m.position[i];
            }
        }
        check(m.moving(), "still moving before the end");
        m.update(start + m.duration());
        bool arrived = !m.moving();
        for (int i = 0; i < JOINT_COUNT; i++) arrived = arrived && m.position[i] == target[i];
        check(speedOk, "never exceeds the speed limit");
        check(boundsOk, "never overshoots");
        check(together, "joints stay in step");
        check(arrived, "finishes exactly on target");
    }

    Motion m;
    m.begin(j, target, 1.0f, 0);
    m.update(500);
    const float held = m.position[0];
    m.stop();
    m.update(5000);
    check(held > 0 && held < 45 && m.position[0] == held, "stop holds position mid-move");

    Motion still;
    const float zero[JOINT_COUNT] = {};
    still.begin(j, zero, 1.0f, 10);
    still.update(10);
    check(!still.moving() && still.position[0] == 0, "zero-length move finishes cleanly");

    printf("%d failure(s)\n", failures);
    return failures != 0;
}
