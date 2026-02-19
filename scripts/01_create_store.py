from __future__ import annotations

import datetime
from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    client = OpenFGAHTTPClient(cfg)

    store_name = f"demo-store-{datetime.datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
    res = client.create_store(store_name)
    store_id = res.get("id")
    if not store_id:
        raise RuntimeError(f"Unexpected create_store response: {res}")

    print("✅ Store created")
    print(f"STORE_NAME={store_name}")
    print(f"STORE_ID={store_id}")
    print("\n➡️  Suggerimento: salva in .env")
    print(f"OPENFGA_STORE_ID={store_id}")


if __name__ == "__main__":
    main()
