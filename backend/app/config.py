import os


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    """Runtime configuration, all from the environment."""

    app_name = "FlowFair"
    version = "0.2.0"

    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./flowfair.db")
    jwt_secret: str = os.getenv("JWT_SECRET", "flowfair-demo-secret-change-me")
    jwt_ttl_hours: int = int(os.getenv("JWT_TTL_HOURS", "12"))

    tick_seconds: float = float(os.getenv("TICK_SECONDS", "1.0"))
    mqtt_enabled: bool = _bool("MQTT_ENABLED", False)
    mqtt_url: str = os.getenv("MQTT_URL", "mqtt://127.0.0.1:1883")

    seed_on_start: bool = _bool("SEED_ON_START", True)
    demo_mode: bool = _bool("DEMO_MODE", True)


settings = Settings()
