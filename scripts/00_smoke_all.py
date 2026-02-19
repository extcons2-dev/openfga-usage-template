from __future__ import annotations

import json
from pathlib import Path

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    client = OpenFGAHTTPClient(cfg)

    # 1) Store
    store_id = cfg.store_id
    if not store_id:
        res = client.create_store("openfga-demo-store")
        store_id = res.get("id")
        if not store_id:
            raise RuntimeError(f"Unexpected create_store response: {res}")
        print(f"✅ Created store: {store_id}")
        print(f"➡️  Save in .env: OPENFGA_STORE_ID={store_id}")
    else:
        print(f"ℹ️ Using existing store: {store_id}")

    # 2) Model
    model_id = cfg.model_id
    if not model_id:
        model_path = Path(__file__).resolve().parents[1] / "data" / "model_demo.json"
        model = json.loads(model_path.read_text(encoding="utf-8"))
        model_id = client.write_authorization_model(store_id, model["schema_version"], model["type_definitions"])
        print(f"✅ Wrote model: {model_id}")
        print(f"➡️  Save in .env: OPENFGA_MODEL_ID={model_id}")
    else:
        print(f"ℹ️ Using existing model: {model_id}")

    # 3) Load tuples
    tuples_path = Path(__file__).resolve().parents[1] / "data" / "tuples_demo.json"
    tuples = json.loads(tuples_path.read_text(encoding="utf-8"))
    client.write_tuples(store_id, model_id, writes=tuples)
    print("✅ Loaded demo tuples")

    # 4) Checks
    def check(user: str, relation: str, obj: str, expected: bool):
        allowed = client.check(store_id, model_id, user=user, relation=relation, obj=obj)
        ok = allowed == expected
        print(f"{'✅' if ok else '❌'} check({user}, {relation}, {obj}) -> {allowed} (expected {expected})")
        if not ok:
            raise SystemExit(2)

    check("user:alice", "can_view", "document:doc1", True)
    check("user:bob", "can_view", "document:doc1", True)
    check("user:carol", "can_view", "document:doc1", True)
    check("user:dave", "can_view", "document:doc1", False)

    # 5) List objects
    docs_bob = client.list_objects(store_id, model_id, user="user:bob", relation="can_view", type_name="document")
    print(f"✅ list-objects user:bob can_view document -> {docs_bob}")

    print("\n🎉 Smoke test completed.\n")
    print("IDs in use:")
    print(f"  STORE_ID={store_id}")
    print(f"  MODEL_ID={model_id}")


if __name__ == "__main__":
    main()
