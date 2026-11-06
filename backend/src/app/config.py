from pathlib import Path

from pydantic_settings import BaseSettings


def _default_workspace() -> Path:
    """Keep documents out of /tmp, which every user on the box can list."""
    return Path.home() / ".local" / "share" / "yogan-toolz" / "workspace"


class Settings(BaseSettings):
    workspace_root: Path = _default_workspace()
    workspace_ttl_seconds: int = 900
    max_upload_bytes: int = 100 * 1024 * 1024
    cors_origins: list[str] = ["http://localhost:3000"]

    #: Path whose volume the system monitor reports as storage. Unset means the
    #: workspace volume. In a container, point it at a mounted host path.
    disk_probe_path: Path | None = None

    #: Where the audit trail is written. Created 0600. None logs to stdout only.
    audit_log_file: Path | None = _default_workspace().parent / "audit.log"

    #: Off by default: a filename like "Q4_Redundancies.pdf" is itself sensitive,
    #: and logs get copied around. When off, logs carry a short digest instead.
    log_filenames: bool = False

    model_config = {"env_prefix": "YOGAN_"}


settings = Settings()
