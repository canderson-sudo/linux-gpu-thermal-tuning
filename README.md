# linux-gpu-thermal-tuning

Linux NVIDIA performance tuning as first-class systemd services: a custom fan curve via NVML, case-fan control off the GPU temperature, and clock/power-limit management — with clean restore when the service stops.

## Why this exists

The default driver fan curve lets an NVIDIA card sit near 83°C before it starts moving air. On a machine used for local LLM inference and gaming, that's loud, hot, and throttling. These scripts take control of cooling at the NVML level and prove out a repeatable pattern: probe hardware via its API, tune it, wrap it in systemd, verify with stress tests.

## What's here

- `gpu-fan.py` — temperature-driven fan curve over NVML (ctypes, no dependencies). Linear interpolation between points, hysteresis cooldown so the fan doesn't oscillate, `--dry-run` and `--restore` modes. Curve tuned to stay ahead of the driver's 83°C slowdown.
- `case-fans.py` — ramps case fans off GPU temperature via the Nuvoton NCT6798D hardware monitor (lm-sensors style PWM writes).
- `gpu-oc.py` — clock offsets, clock cap, and power limit via NVML; deliberately non-persistent (nothing survives a reboot — safe by design).
- `syslog.py`, `memtest_vulkan.log` — logging + a Vulkan memory stress test used to validate stability after tuning.
- `install.sh` + `.service` units — idempotent install: copies scripts to `/usr/local/lib`, enables the service, and `ExecStopPost` restores driver fan control automatically on stop.

## Skills demonstrated

- Linux systems programming: NVML via ctypes, hardware sensor/PWM control, systemd unit design
- Operational safety: dry-run modes, restore-on-stop, non-persistent OC by default
- Validation discipline: memtest under load to confirm stability before trusting the tuning

## Results

- GPU held well below the driver's thermal slowdown point under sustained load, at lower acoustic output
- The service pattern (probe → tune → wrap in systemd → stress-test) reused for every future tuning task

## Running it

```
sudo bash install.sh        # installs + enables gpu-fan service
python3 gpu-fan.py --dry-run
python3 gpu-fan.py --restore
```
