import tomllib
from pathlib import Path

_DEFAULTS = {
    "fetch": {"interval_minutes": 30, "max_depth": 1, "request_delay_seconds": 2, "timeout_seconds": 10},
    "discovery": {"search_interval_hours": 6, "max_results_per_keyword": 10},
    "storage": {"output_dir": "data/knowledge", "db_path": "data/kf.db"},
}


def load_config() -> dict:
    config_path = Path("config.toml")
    if config_path.exists():
        with open(config_path, "rb") as f:
            return tomllib.load(f)
    return _DEFAULTS
