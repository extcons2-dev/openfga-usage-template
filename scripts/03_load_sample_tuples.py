from __future__ import annotations

import json
from pathlib import Path

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    if not cfg.store_id:
        raise RuntimeError("OPENFGA_STORE_ID missing.")
    if not cfg.model_id:
        raise RuntimeError("OPENFGA_MODEL_ID missing. Run scripts/02_write_model.py or set it in .env")

    client = OpenFGAHTTPClient(cfg)

    tuples_path = Path(__file__).resolve().parents[1] / "data" / "tuples_demo.json"
    tuples = json.loads(tuples_path.read_text(encoding="utf-8"))

    res = client.write_tuples(store_id=cfg.store_id, model_id=cfg.model_id, writes=tuples)
    print("✅ Tuples written")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
