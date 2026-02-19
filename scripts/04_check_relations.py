from __future__ import annotations

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def assert_check(client: OpenFGAHTTPClient, store_id: str, model_id: str | None, user: str, relation: str, obj: str, expected: bool) -> None:
    got = client.check(store_id=store_id, model_id=model_id, user=user, relation=relation, obj=obj)
    status = "✅" if got == expected else "❌"
    print(f"{status} check(user={user}, relation={relation}, object={obj}) = {got} (expected {expected})")
    if got != expected:
        raise SystemExit(2)


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    if not cfg.store_id or not cfg.model_id:
        raise RuntimeError("OPENFGA_STORE_ID and OPENFGA_MODEL_ID are required for this script.")

    client = OpenFGAHTTPClient(cfg)

    print("\n--- Checks (derived relations) ---")
    assert_check(client, cfg.store_id, cfg.model_id, "user:alice", "can_view", "document:doc1", True)
    assert_check(client, cfg.store_id, cfg.model_id, "user:bob", "can_view", "document:doc1", True)    # via group membership
    assert_check(client, cfg.store_id, cfg.model_id, "user:carol", "can_view", "document:doc1", True)  # via editor
    assert_check(client, cfg.store_id, cfg.model_id, "user:dave", "can_view", "document:doc1", False)

    print("\n--- Checks (direct relations) ---")
    assert_check(client, cfg.store_id, cfg.model_id, "user:alice", "owner", "document:doc1", True)
    assert_check(client, cfg.store_id, cfg.model_id, "group:engineering#member", "viewer", "document:doc1", True)


if __name__ == "__main__":
    main()
