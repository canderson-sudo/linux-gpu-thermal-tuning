#!/usr/bin/env python3
"""GPU clock offsets / clock cap / power limit via NVML. Nothing persists past a reboot.

  gpu-oc.py status
  sudo gpu-oc.py set [--gpc MHz] [--mem MHz] [--cap MHz] [--power W]
  sudo gpu-oc.py reset
"""
import argparse, ctypes, sys

LIMITS = {"gpc": (-300, 250), "mem": (-500, 1500), "cap": (1200, 2100), "power": (200, 400)}
n = ctypes.CDLL("libnvidia-ml.so.1")
n.nvmlInit_v2()
h = ctypes.c_void_p()
n.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h))


def ok(rc, what):
    if rc:
        sys.exit(f"{what} failed (NVML code {rc}) - need sudo?")


def geti(fn):
    v = ctypes.c_int(); getattr(n, fn)(h, ctypes.byref(v)); return v.value


def status():
    p = ctypes.c_uint(); n.nvmlDeviceGetPowerManagementLimit(h, ctypes.byref(p))
    print(f"gpc offset {geti('nvmlDeviceGetGpcClkVfOffset')} MHz, mem offset {geti('nvmlDeviceGetMemClkVfOffset')} MHz, power limit {p.value/1000:.0f} W")


def check(name, v):
    lo, hi = LIMITS[name]
    if not lo <= v <= hi:
        sys.exit(f"--{name} {v} outside the safe range {lo}..{hi}")


ap = argparse.ArgumentParser()
ap.add_argument("cmd", choices=["status", "set", "reset"])
ap.add_argument("--gpc", type=int); ap.add_argument("--mem", type=int)
ap.add_argument("--cap", type=int); ap.add_argument("--power", type=int)
a = ap.parse_args()

if a.cmd == "status":
    status()
elif a.cmd == "reset":
    ok(n.nvmlDeviceSetGpcClkVfOffset(h, 0), "gpc offset")
    ok(n.nvmlDeviceSetMemClkVfOffset(h, 0), "mem offset")
    ok(n.nvmlDeviceResetGpuLockedClocks(h), "unlock clocks")
    ok(n.nvmlDeviceSetPowerManagementLimit(h, 350000), "power limit")
    status()
else:
    for k in ("gpc", "mem", "cap", "power"):
        if getattr(a, k) is not None:
            check(k, getattr(a, k))
    if a.gpc is not None: ok(n.nvmlDeviceSetGpcClkVfOffset(h, a.gpc), "gpc offset")
    if a.mem is not None: ok(n.nvmlDeviceSetMemClkVfOffset(h, a.mem), "mem offset")
    if a.cap is not None: ok(n.nvmlDeviceSetGpuLockedClocks(h, 210, a.cap), "clock cap")
    if a.power is not None: ok(n.nvmlDeviceSetPowerManagementLimit(h, a.power * 1000), "power limit")
    status()
