from __future__ import annotations

"""
Example: "update" a relation by deleting old role relations and writing a new one.

OpenFGA tuples aren't updated in-place. Update = delete + write.
"""

from scripts.common import OpenFGAConfig, OpenFGAHTTPClient

ROLE_RELATIONS = {"viewer", "editor", "owner"}


def main() -> None:
    cfg = OpenFGAConfig.from_env()
    if not cfg.store_id or not cfg.model_id:
        raise RuntimeError("OPENFGA_STORE_ID and OPENFGA_MODEL_ID are required.")

    client = OpenFGAHTTPClient(cfg)

    subject = "user:alice"
    obj = "document:doc1"
    new_role = "editor"

    deletes = [{"user": subject, "relation": r, "object": obj} for r in ROLE_RELATIONS]
    writes = [{"user": subject, "relation": new_role, "object": obj}]

    client.write_tuples(cfg.store_id, cfg.model_id, writes=writes, deletes=deletes)
    print(f"✅ set role: {subject} -> {new_role} -> {obj}")

    allowed_edit = client.check(cfg.store_id, cfg.model_id, user=subject, relation="can_edit", obj=obj)
    print("check alice can_edit doc1 ->", allowed_edit)


if __name__ == "__main__":
    main()
