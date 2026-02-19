from __future__ import annotations

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    if not cfg.store_id or not cfg.model_id:
        raise RuntimeError("OPENFGA_STORE_ID and OPENFGA_MODEL_ID are required.")

    client = OpenFGAHTTPClient(cfg)

    print("\n--- ListObjects: documents user:bob can_view ---")
    docs = client.list_objects(cfg.store_id, cfg.model_id, user="user:bob", relation="can_view", type_name="document")
    print(docs)

    print("\n--- ListObjects: documents user:alice can_edit ---")
    docs2 = client.list_objects(cfg.store_id, cfg.model_id, user="user:alice", relation="can_edit", type_name="document")
    print(docs2)


if __name__ == "__main__":
    main()
