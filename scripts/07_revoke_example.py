from __future__ import annotations

"""
Example: revoke a permission (delete tuple) and then verify behavior via check.

Note:
- If access is granted via derived relationships (e.g. group membership),
  deleting a direct tuple might not remove the effective access.
"""

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    if not cfg.store_id or not cfg.model_id:
        raise RuntimeError("OPENFGA_STORE_ID and OPENFGA_MODEL_ID are required.")

    client = OpenFGAHTTPClient(cfg)

    # revoke group viewer on doc1
    delete_tuple = {"user": "group:engineering#member", "relation": "viewer", "object": "document:doc1"}
    client.write_tuples(cfg.store_id, cfg.model_id, deletes=[delete_tuple])
    print("✅ revoked tuple:", delete_tuple)

    # bob might still have access if he has other routes (in this demo, he was in engineering)
    allowed = client.check(cfg.store_id, cfg.model_id, user="user:bob", relation="can_view", obj="document:doc1")
    print("check bob can_view doc1 ->", allowed)


if __name__ == "__main__":
    main()
