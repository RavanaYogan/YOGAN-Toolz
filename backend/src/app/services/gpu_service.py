"""Reads GPU usage without extra tooling, for the home page monitor.

NVIDIA comes from nvidia-smi, AMD from sysfs. Intel (i915) exposes no busy
counter an unprivileged process can read, so its load is rebuilt from the
per-process engine time the driver publishes in /proc/<pid>/fdinfo. That covers
only processes this user may inspect, so it is a floor, not an exact figure.
Where no process is visible (a container) it falls back to the time the GPU
spent out of its RC6 sleep state, which is system wide but counts any wake-up
as busy, so it is a ceiling.
"""

import logging
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

from app.schemas.system import GpuStat, UsageStat

logger = logging.getLogger(__name__)

DRM_ROOT = Path("/sys/class/drm")
PROC_ROOT = Path("/proc")
CARD_NAME = re.compile(r"card\d+$")
ENGINE_TIME = re.compile(r"drm-engine-([\w-]+):\s+(\d+) ns")

VENDOR_AMD = "0x1002"
VENDOR_INTEL = "0x8086"


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text().strip()
    except OSError:
        return None


def _read_int(path: Path) -> int | None:
    text = _read_text(path)
    return int(text) if text and text.lstrip("-").isdigit() else None


def _drm_cards() -> list[Path]:
    """Device directories of the real GPUs, not their display connectors."""
    if not DRM_ROOT.exists():
        return []
    return [
        card / "device"
        for card in sorted(DRM_ROOT.iterdir())
        if CARD_NAME.match(card.name) and (card / "device").exists()
    ]


def _read_nvidia() -> GpuStat | None:
    if shutil.which("nvidia-smi") is None:
        return None
    try:
        output = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=3,
            check=True,
        ).stdout
        name, busy, used, total, temperature = (
            part.strip() for part in output.splitlines()[0].split(",")
        )
        used_bytes, total_bytes = int(used) * 1024**2, int(total) * 1024**2
        return GpuStat(
            name=name,
            percent=float(busy),
            memory=UsageStat(
                used_bytes=used_bytes,
                total_bytes=total_bytes,
                percent=round(used_bytes / total_bytes * 100, 1) if total_bytes else 0,
            ),
            temperature_c=float(temperature),
        )
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        logger.warning("nvidia-smi could not be read", exc_info=True)
        return None


def _read_amd(device: Path) -> GpuStat | None:
    busy = _read_int(device / "gpu_busy_percent")
    if busy is None:
        return None
    used = _read_int(device / "mem_info_vram_used")
    total = _read_int(device / "mem_info_vram_total")
    memory = (
        UsageStat(
            used_bytes=used, total_bytes=total, percent=round(used / total * 100, 1)
        )
        if used is not None and total
        else None
    )
    return GpuStat(name="AMD GPU", percent=float(busy), memory=memory)


class _IntelSampler:
    """Turns two readings of cumulative engine time into a busy percentage."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._previous_at: float | None = None
        self._previous_ns: dict[tuple[str, str], dict[str, int]] = {}
        self._previous_rc6_ms: int | None = None

    def _engine_time_by_client(self, bus_address: str) -> dict[tuple[str, str], dict[str, int]]:
        """Cumulative engine nanoseconds per (pid, drm client) on this GPU."""
        clients: dict[tuple[str, str], dict[str, int]] = {}
        for process in PROC_ROOT.iterdir():
            if not process.name.isdigit():
                continue
            try:
                descriptors = list((process / "fd").iterdir())
            except OSError:
                continue
            for descriptor in descriptors:
                try:
                    if not str(descriptor.readlink()).startswith("/dev/dri/"):
                        continue
                    info = (process / "fdinfo" / descriptor.name).read_text()
                except OSError:
                    continue
                if "drm-driver:\ti915" not in info or bus_address not in info:
                    continue
                client = re.search(r"drm-client-id:\s+(\d+)", info)
                if client is None:
                    continue
                clients[(process.name, client.group(1))] = {
                    engine: int(nanoseconds)
                    for engine, nanoseconds in ENGINE_TIME.findall(info)
                }
        return clients

    def sample(self, device: Path) -> GpuStat:
        bus_address = device.resolve().name
        now = time.monotonic()
        current = self._engine_time_by_client(bus_address)

        percent: float | None = None
        name = "Intel GPU"
        rc6_ms = _read_int(device.parent / "gt" / "gt0" / "rc6_residency_ms")
        with self._lock:
            elapsed_ns = (now - self._previous_at) * 1e9 if self._previous_at else 0
            if current and elapsed_ns:
                busy_ns: dict[str, int] = {}
                for key, engines in current.items():
                    # A client first seen now has no baseline, so it adds nothing yet.
                    before = self._previous_ns.get(key, engines)
                    for engine, total in engines.items():
                        busy_ns[engine] = busy_ns.get(engine, 0) + max(
                            total - before.get(engine, total), 0
                        )
                percent = round(
                    min(max(busy_ns.values(), default=0) / elapsed_ns * 100, 100), 1
                )
            elif elapsed_ns and rc6_ms is not None and self._previous_rc6_ms is not None:
                asleep_ns = max(rc6_ms - self._previous_rc6_ms, 0) * 1e6
                percent = round(min(max(100 - asleep_ns / elapsed_ns * 100, 0), 100), 1)
                name = "Intel GPU (awake time)"
            self._previous_at, self._previous_ns = now, current
            self._previous_rc6_ms = rc6_ms

        clock = _read_int(device.parent / "gt_act_freq_mhz")
        return GpuStat(
            name=name,
            percent=percent,
            clock_mhz=clock if clock else None,
        )


_intel_sampler = _IntelSampler()


def read_gpu() -> GpuStat | None:
    """Usage of the first GPU found, or None when the host has none readable."""
    gpu = _read_nvidia()
    if gpu is not None:
        return gpu
    for device in _drm_cards():
        vendor = _read_text(device / "vendor")
        if vendor == VENDOR_AMD:
            gpu = _read_amd(device)
        elif vendor == VENDOR_INTEL:
            gpu = _intel_sampler.sample(device)
        if gpu is not None:
            return gpu
    return None
