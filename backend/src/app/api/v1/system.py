import os
import time

import psutil
from fastapi import APIRouter

from app.config import settings
from app.schemas.system import SystemStats, UsageStat
from app.services.gpu_service import read_gpu

router = APIRouter(prefix="/system", tags=["system"])

# The first non-blocking cpu_percent call has nothing to compare with and returns 0.
psutil.cpu_percent(interval=None)


def _hottest_sensor() -> float | None:
    """Highest temperature reported by any sensor, or None where there are none."""
    read_sensors = getattr(psutil, "sensors_temperatures", None)
    if read_sensors is None:
        return None
    readings = [
        reading.current
        for group in read_sensors().values()
        for reading in group
        if reading.current
    ]
    return round(max(readings), 1) if readings else None


def _disk_usage() -> UsageStat:
    """Usage of the probe volume, else the one holding the workspace."""
    path = settings.disk_probe_path or settings.workspace_root
    while not path.exists() and path != path.parent:
        path = path.parent
    disk = psutil.disk_usage(str(path))
    return UsageStat(used_bytes=disk.used, total_bytes=disk.total, percent=disk.percent)


@router.get("/stats", response_model=SystemStats)
def system_stats() -> SystemStats:
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return SystemStats(
        cpu_percent=psutil.cpu_percent(interval=None),
        cpu_cores=psutil.cpu_count(logical=True) or 1,
        load_average=[round(value, 2) for value in os.getloadavg()]
        if hasattr(os, "getloadavg")
        else None,
        temperature_c=_hottest_sensor(),
        gpu=read_gpu(),
        memory=UsageStat(
            used_bytes=memory.total - memory.available,
            total_bytes=memory.total,
            percent=memory.percent,
        ),
        swap=UsageStat(
            used_bytes=swap.used, total_bytes=swap.total, percent=swap.percent
        ),
        disk=_disk_usage(),
        uptime_seconds=int(time.time() - psutil.boot_time()),
    )
