"""Distributed observability initialization for Logfire and LangSmith."""

import logfire
from autointel.core.settings import get_platform_config


class TelemetryBootstrap:
    """Coordinates early initialization of OpenTelemetry/Logfire instrumentation."""

    _initialized: bool = False

    @classmethod
    def activate(cls, service_name: str = "autointel-gateway") -> bool:
        """Configure Logfire once per process before downstream module imports."""
        if cls._initialized:
            return True

        cfg = get_platform_config()
        try:
            kwargs = {"service_name": service_name}
            if cfg.logfire_write_key:
                kwargs["token"] = cfg.logfire_write_key
            logfire.configure(**kwargs)
            cls._initialized = True
            return True
        except Exception as exc:
            print(f"[TelemetryBootstrap] Logfire activation deferred: {exc}")
            return False
