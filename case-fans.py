#!/usr/bin/env python3
"""Ramp case fans with the GPU as well as the CPU (Nuvoton NCT6798D, needs root).

Each fan runs at max(board curve on CPU temp, GPU curve), so it is never slower
than the BIOS Smart Fan setting. Stopping the script hands fans back to Smart Fan.

  case-fans.py            loop
  case-fans.py --dry-run  print what it would set, change nothing
  case-fans.py --restore  hand fans back to the board's Smart Fan
"""
import ctypes, glob, os, signal, sys, time

FANS = [1, 3, 4]          # headers with a fan attached
POLL, COOLDOWN = 2, 15
# (temp C, pwm 0-255). Board curve: 153 at 30C -> 255 at 70C (copied from BIOS).
CPU_CURVE = [(30, 153), (70, 255)]
GPU_CURVE = [(50, 153), (60, 185), (68, 215), (74, 240), (78, 255)]


def curve(pts, t):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
        if t <= t1:
            return round(p0 + (p1 - p0) * (t - t0) / (t1 - t0))
    return pts[-1][1]


hw = next(os.path.dirname(p) for p in glob.glob("/sys/class/hwmon/*/name") if open(p).read().strip() == "nct6798")
nvml = ctypes.CDLL("libnvidia-ml.so.1"); nvml.nvmlInit_v2()
gpu = ctypes.c_void_p(); nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(gpu))


def w(name, v):
    with open(f"{hw}/{name}", "w") as f:
        f.write(str(v))


def restore(*_):
    for i in FANS:
        w(f"pwm{i}_enable", 5)
    sys.exit(0)


def gpu_temp():
    t = ctypes.c_uint()
    return t.value if nvml.nvmlDeviceGetTemperature(gpu, 0, ctypes.byref(t)) == 0 else 100


if "--restore" in sys.argv:
    restore()
dry = "--dry-run" in sys.argv
for s in (signal.SIGTERM, signal.SIGINT):
    signal.signal(s, restore)
cur, low_since = 153, None
try:
    while True:
        cpu = int(open(f"{hw}/temp8_input").read()) / 1000
        want = max(curve(CPU_CURVE, cpu), curve(GPU_CURVE, gpu_temp()))
        if want >= cur:
            cur, low_since = want, None
        else:
            low_since = low_since or time.time()
            if time.time() - low_since >= COOLDOWN:
                cur, low_since = want, None
        if dry:
            print(f"cpu {cpu:.0f}C gpu {gpu_temp()}C -> pwm {cur} ({cur*100//255}%)"); break
        for i in FANS:
            w(f"pwm{i}_enable", 1); w(f"pwm{i}", cur)
        time.sleep(POLL)
except BaseException:
    if not dry:
        restore()
    raise
