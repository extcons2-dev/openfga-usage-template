from __future__ import annotations

from functools import lru_cache
from typing import Optional, List, Dict, Any

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


@lru_cache(maxsize=1)
def get_cfg() -> OpenFGAConfig:
    # reuses the same env-loading logic
    return OpenFGAConfig.from_env()


@lru_cache(maxsize=1)
def get_client() -> OpenFGAHTTPClient:
    return OpenFGAHTTPClient(get_cfg())


def get_store_and_model_ids() -> tuple[str, Optional[str]]:
    cfg = get_cfg()
    if not cfg.store_id:
        raise RuntimeError("OPENFGA_STORE_ID missing (.env).")
    return cfg.store_id, cfg.model_id
