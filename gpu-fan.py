#!/usr/bin/env python3
"""Performance-first NVIDIA fan curve via NVML (needs root, works on Wayland).

Run:      gpu-fan.py            (loop, sets fan from temperature)
Dry run:  gpu-fan.py --dry-run  (print what it would do, change nothing)
Restore:  gpu-fan.py --restore  (give fan control back to the driver)
"""
import ctypes, signal, sys, time

# (temp C, fan %) - linear between points. Card starts slowing down at 83 C,
# so the curve hits 100% by 78 C to stay ahead of that.
CURVE = [(40, 40), (50, 50), (60, 62), (68, 75), (73, 88), (78, 100)]
POLL = 2          # seconds between checks
COOLDOWN = 15     # seconds temp must stay lower before the fan eases off
FLOOR = 40        # never go below this while in manual mode

nvml = ctypes.CDLL("libnvidia-ml.so.1")
POLICY_AUTO, POLICY_MANUAL = 0, 1


def check(rc, what):
    if rc != 0:
        raise RuntimeError(f"NVML {what} failed (code {rc})")


def curve(t):
    if t <= CURVE[0][0]:
        return CURVE[0][1]
    for (t0, f0), (t1, f1) in zip(CURVE, CURVE[1:]):
        if t <= t1:
            return round(f0 + (f1 - f0) * (t - t0) / (t1 - t0))
    return 100


def open_gpu():
    check(nvml.nvmlInit_v2(), "init")
    h = ctypes.c_void_p()
    check(nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h)), "get handle")
    n = ctypes.c_uint()
    check(nvml.nvmlDeviceGetNumFans(h, ctypes.byref(n)), "fan count")
    return h, n.value


def temp(h):
    t = ctypes.c_uint()
    check(nvml.nvmlDeviceGetTemperature(h, 0, ctypes.byref(t)), "temperature")
    return t.value


def set_policy(h, fans, policy):
    for i in range(fans):
        check(nvml.nvmlDeviceSetFanControlPolicy(h, i, policy), "set fan policy")


def main():
    h, fans = open_gpu()
    if "--restore" in sys.argv:
        set_policy(h, fans, POLICY_AUTO)
        print("fan control returned to driver")
        return
    dry = "--dry-run" in sys.argv

    def restore(*_):
        try:
            set_policy(h, fans, POLICY_AUTO)
        finally:
            sys.exit(0)

    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, restore)

    if not dry:
        set_policy(h, fans, POLICY_MANUAL)
    current, lower_since = FLOOR, None
    try:
        while True:
            t = temp(h)
            want = max(FLOOR, curve(t))
            if want >= current:
                current, lower_since = want, None
            else:  # ease off only after temps stay lower for COOLDOWN
                lower_since = lower_since or time.time()
                if time.time() - lower_since >= COOLDOWN:
                    current, lower_since = want, None
            if dry:
                print(f"{t} C -> would set {current}%")
                if "--once" in sys.argv:
                    return
            else:
                for i in range(fans):
                    check(nvml.nvmlDeviceSetFanSpeed_v2(h, i, current), "set fan speed")
            time.sleep(POLL)
    except BaseException:
        if not dry:
            set_policy(h, fans, POLICY_AUTO)
        raise


if __name__ == "__main__":
    main()
