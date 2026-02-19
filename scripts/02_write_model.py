from __future__ import annotations

import json
from pathlib import Path

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    if not cfg.store_id:
        raise RuntimeError("OPENFGA_STORE_ID missing. Run scripts/01_create_store.py or set it in .env")

    client = OpenFGAHTTPClient(cfg)

    model_path = Path(__file__).resolve().parents[1] / "data" / "model_demo.json"
    model = json.loads(model_path.read_text(encoding="utf-8"))

    model_id = client.write_authorization_model(
        store_id=cfg.store_id,
        schema_version=model["schema_version"],
        type_definitions=model["type_definitions"],
    )

    print("✅ Authorization model written")
    print(f"MODEL_ID={model_id}")
    print("\n➡️  Suggerimento: salva in .env")
    print(f"OPENFGA_MODEL_ID={model_id}")


if __name__ == "__main__":
    main()
