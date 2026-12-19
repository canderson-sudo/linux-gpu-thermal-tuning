#!/usr/bin/env python3
"""Log CPU/GPU/board temps and clocks once a second. Usage: syslog.py OUT.csv SECONDS"""
import json, subprocess, sys, time

out, dur = sys.argv[1], int(sys.argv[2])
GPU = "temperature.gpu,clocks.sm,clocks.mem,power.draw,utilization.gpu,fan.speed,clocks_throttle_reasons.active"


def cpu_stat():
    v = list(map(int, open("/proc/stat").readline().split()[1:]))
    return sum(v), v[3] + v[4]


def mhz():
    f = [float(l.split(":")[1]) for l in open("/proc/cpuinfo") if l.startswith("cpu MHz")]
    return sum(f) / len(f), max(f)


def sens():
    d = json.loads(subprocess.run(["sensors", "-j"], capture_output=True, text=True).stdout)
    g = lambda chip, key, sub: next((x[sub] for k, v in d.items() if k.startswith(chip)
                                     for kk, x in v.items() if kk == key), "")
    nv = [v["Composite"]["temp1_input"] for k, v in d.items() if k.startswith("nvme")]
    dimm = [v["temp1"]["temp1_input"] for k, v in d.items() if k.startswith("jc42")]
    return [g("k10temp", "Tctl", "temp1_input"), g("k10temp", "Tccd1", "temp3_input"),
            g("k10temp", "Tccd2", "temp4_input"), g("asusec", "Chipset", "temp1_input"),
            max(nv) if nv else "", max(dimm) if dimm else ""]


import glob, os
NCT = next((os.path.dirname(q) for q in glob.glob("/sys/class/hwmon/*/name") if open(q).read().strip() == "nct6798"), None)


def case_fans():
    if not NCT:
        return ["", "", ""]
    return [open(f"{NCT}/fan{i}_input").read().strip() for i in (1, 3, 4)]


f = open(out, "w", buffering=1)
f.write("time,cpu_tctl,cpu_ccd1,cpu_ccd2,chipset_C,nvme_max_C,dimm_max_C,cpu_avg_MHz,cpu_max_MHz,cpu_util,"
        "fan1_rpm,fan3_rpm,fan4_rpm,gpu_temp,gpu_sm_MHz,gpu_mem_MHz,gpu_W,gpu_util,gpu_fan,gpu_throttle\n")
t0, (tot0, idle0) = time.time(), cpu_stat()
while time.time() - t0 < dur:
    time.sleep(1)
    tot, idle = cpu_stat()
    util = 100 * (1 - (idle - idle0) / max(1, tot - tot0)); tot0, idle0 = tot, idle
    a, m = mhz()
    gp = subprocess.run(["nvidia-smi", f"--query-gpu={GPU}", "--format=csv,noheader,nounits"],
                        capture_output=True, text=True).stdout.strip().replace(" ", "")
    f.write(",".join(map(str, [time.strftime("%T")] + sens() + [round(a), round(m), round(util)] + case_fans())) + "," + gp + "\n")
