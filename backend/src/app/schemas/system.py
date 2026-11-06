from pydantic import BaseModel


class UsageStat(BaseModel):
    used_bytes: int
    total_bytes: int
    percent: float


class GpuStat(BaseModel):
    name: str
    #: None until a second reading exists to measure the load against.
    percent: float | None = None
    #: Dedicated video memory. None for integrated GPUs, which share system RAM.
    memory: UsageStat | None = None
    temperature_c: float | None = None
    clock_mhz: int | None = None


class SystemStats(BaseModel):
    cpu_percent: float
    cpu_cores: int
    #: 1, 5 and 15 minute load averages. None where the OS has no such figure.
    load_average: list[float] | None = None
    #: Hottest sensor in Celsius. None when the host exposes no sensors.
    temperature_c: float | None = None
    #: None when the host has no GPU this process can read.
    gpu: GpuStat | None = None
    memory: UsageStat
    swap: UsageStat
    disk: UsageStat
    uptime_seconds: int
