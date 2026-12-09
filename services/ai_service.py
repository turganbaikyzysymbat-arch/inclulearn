"""Single entry point for every AI feature.

Routes and templates call `get_ai()` and never care which mode is active:
  * DEMO MODE  – no API key (or AI_MODE=demo): prepared examples + local rules.
  * LIVE AI    – AI_API_KEY set and AI_MODE=auto|live: real model calls.
"""
from flask import current_app, has_app_context

from core.config import Config


class _ActiveConfig:
    """Reads AI settings from the running Flask app (so tests/instances can override them), else from Config."""
    def __getattr__(self, name):
        if has_app_context() and name in current_app.config:
            return current_app.config[name]
        return getattr(Config, name)


ACTIVE = _ActiveConfig()
from services.demo_service import DemoAIService
from services.live_ai_service import LiveAIService, LiveAIError, provider_settings  # noqa: F401  (re-export)


def current_mode(cfg=ACTIVE):
    mode = (cfg.AI_MODE or "auto").lower()
    if mode == "demo" or not cfg.AI_API_KEY:
        return "demo"
    return "live"  # 'auto' or 'live' with a key


def mode_info(cfg=ACTIVE):
    m = current_mode(cfg)
    prov, _base, model = provider_settings(cfg)
    return {
        "mode": m,
        "is_demo": m == "demo",
        "model": model if m == "live" else None,
        "provider": prov if m == "live" else None,
        "key_configured": bool(cfg.AI_API_KEY),
        "requested": (cfg.AI_MODE or "auto").lower(),
    }


def get_ai(cfg=ACTIVE, force_demo=False):
    """force_demo lets the teacher fall back to the labelled demo after a live AI error."""
    if force_demo:
        return DemoAIService()
    return LiveAIService(cfg) if current_mode(cfg) == "live" else DemoAIService()


def get_demo():
    return DemoAIService()
