from __future__ import annotations

import json
from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    if not cfg.store_id:
        raise RuntimeError("OPENFGA_STORE_ID required.")

    client = OpenFGAHTTPClient(cfg)

    print("\n--- Read: all tuples for document:doc1 ---")
    res1 = client.read_tuples(cfg.store_id, tuple_key={"object": "document:doc1"})
    print(json.dumps(res1, indent=2))

    print("\n--- Read: all viewers of document:doc1 ---")
    res2 = client.read_tuples(cfg.store_id, tuple_key={"object": "document:doc1", "relation": "viewer"})
    print(json.dumps(res2, indent=2))

    print("\n--- Read: all documents where user:bob is viewer (direct only) ---")
    res3 = client.read_tuples(cfg.store_id, tuple_key={"object": "document:", "relation": "viewer", "user": "user:bob"})
    print(json.dumps(res3, indent=2))


if __name__ == "__main__":
    main()
