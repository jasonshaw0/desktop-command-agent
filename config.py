import json
import os
from pathlib import Path
from typing import Any


CONFIG_DIR = Path.home() / ".computer_use_preview"
CONFIG_PATH = CONFIG_DIR / "config.json"


DEFAULT_CONFIG: dict[str, Any] = {
    "provider": "developer",  # one of: developer, vertexai
    "gemini_api_key": None,
    "use_vertexai": False,
    "vertexai_project": None,
    "vertexai_location": None,
    "default_model": "gemini-2.5-computer-use-preview-10-2025",
    "initial_url": "https://www.google.com",
    "highlight_mouse": False,
    "playwright_headless": False,  # headed by default for visibility
    "excluded_predefined_functions": [],
    # GUI prefs
    "always_on_top": False,
    "borderless_window": False,
    # Browser launch prefs
    "browser_maximized": False,
    "browser_fullscreen": False,
    # Performance
    "wait_after_actions": False,
    "render_delay_ms": 150,
    "highlight_ms": 200,
    "screen_type_interval_ms": 0,
}


def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return DEFAULT_CONFIG.copy()
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        # On any read/parse error, fall back to defaults.
        data = {}
    config = DEFAULT_CONFIG.copy()
    config.update(data or {})
    # Coerce types defensively
    config["use_vertexai"] = bool(config.get("use_vertexai", False))
    config["highlight_mouse"] = bool(config.get("highlight_mouse", False))
    config["playwright_headless"] = bool(config.get("playwright_headless", False))
    config["always_on_top"] = bool(config.get("always_on_top", False))
    config["borderless_window"] = bool(config.get("borderless_window", False))
    config["browser_maximized"] = bool(config.get("browser_maximized", False))
    config["browser_fullscreen"] = bool(config.get("browser_fullscreen", False))
    config["wait_after_actions"] = bool(config.get("wait_after_actions", False))
    try:
        config["render_delay_ms"] = int(config.get("render_delay_ms", 150))
    except Exception:
        config["render_delay_ms"] = 150
    try:
        config["highlight_ms"] = int(config.get("highlight_ms", 200))
    except Exception:
        config["highlight_ms"] = 200
    try:
        config["screen_type_interval_ms"] = int(config.get("screen_type_interval_ms", 0))
    except Exception:
        config["screen_type_interval_ms"] = 0
    if not isinstance(config.get("excluded_predefined_functions", []), list):
        config["excluded_predefined_functions"] = []
    return config


def save_config(config: dict[str, Any]) -> None:
    ensure_config_dir()
    # Only persist known keys
    to_save = {k: config.get(k, DEFAULT_CONFIG[k]) for k in DEFAULT_CONFIG.keys()}
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(to_save, f, indent=2, sort_keys=True)


def _bool_to_str(v: bool) -> str:
    return "true" if v else "false"


def apply_env(config: dict[str, Any]) -> None:
    """Apply config to process environment variables expected by this project."""
    if config.get("use_vertexai"):
        os.environ["USE_VERTEXAI"] = "true"
        if config.get("vertexai_project"):
            os.environ["VERTEXAI_PROJECT"] = str(config["vertexai_project"])  # noqa: E501
        if config.get("vertexai_location"):
            os.environ["VERTEXAI_LOCATION"] = str(config["vertexai_location"])  # noqa: E501
        # Clear GEMINI_API_KEY when using Vertex AI if not explicitly set
        if "GEMINI_API_KEY" not in os.environ:
            os.environ.pop("GEMINI_API_KEY", None)
    else:
        os.environ.pop("USE_VERTEXAI", None)
        if config.get("gemini_api_key"):
            os.environ["GEMINI_API_KEY"] = str(config["gemini_api_key"])  # noqa: E501

    # Playwright headless handling: set canonical string
    os.environ["PLAYWRIGHT_HEADLESS"] = _bool_to_str(bool(config.get("playwright_headless", False)))  # noqa: E501
    # Browser window options
    os.environ["PLAYWRIGHT_START_MAXIMIZED"] = _bool_to_str(bool(config.get("browser_maximized", False)))  # noqa: E501
    os.environ["PLAYWRIGHT_FULLSCREEN"] = _bool_to_str(bool(config.get("browser_fullscreen", False)))  # noqa: E501
    os.environ["PLAYWRIGHT_WAIT_AFTER_ACTIONS"] = _bool_to_str(bool(config.get("wait_after_actions", False)))  # noqa: E501
    os.environ["PLAYWRIGHT_RENDER_DELAY_MS"] = str(int(config.get("render_delay_ms", 150)))
    os.environ["PLAYWRIGHT_HIGHLIGHT_MS"] = str(int(config.get("highlight_ms", 200)))
    os.environ["SCREEN_TYPE_INTERVAL_MS"] = str(int(config.get("screen_type_interval_ms", 0)))


def merge_overrides(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    result = base.copy()
    for k, v in overrides.items():
        if v is None:
            continue
        result[k] = v
    return result


