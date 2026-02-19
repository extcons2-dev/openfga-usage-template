from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List


# -----------------------
# Document permissions
# -----------------------

class ShareRequest(BaseModel):
    """
    Add/grant a relation on a document.
    Examples:
      - user: "user:alice"
      - group userset: "group:engineering#member"
    relation examples: viewer, editor, owner
    """
    user: str = Field(..., examples=["user:alice", "group:engineering#member"])
    relation: str = Field(..., examples=["viewer", "editor", "owner"])


class ShareResponse(BaseModel):
    ok: bool
    written: int


class RevokeRequest(BaseModel):
    """
    Revoke a specific relation (direct tuple) from a subject to a document.
    """
    user: str = Field(..., examples=["user:alice", "group:engineering#member"])
    relation: str = Field(..., examples=["viewer", "editor", "owner"])


class RevokeResponse(BaseModel):
    ok: bool
    deleted: int


class SetRoleRequest(BaseModel):
    """
    Replace role-style relations for a subject on a document.

    It will:
      1) delete any existing direct tuples among {viewer, editor, owner} for that subject+document
      2) write the requested new role as a tuple

    This is the closest thing to an "update" in OpenFGA: tuples are immutable rows, so update = delete + write.
    """
    user: str = Field(..., examples=["user:alice"])
    role: str = Field(..., examples=["viewer", "editor", "owner"])


class SetRoleResponse(BaseModel):
    ok: bool
    deleted: int
    written: int


class RevokeAllOnObjectRequest(BaseModel):
    """
    Revoke all direct tuples for a subject on a given object for a defined set of relations.
    (Derived relations are not stored as tuples and therefore cannot be deleted directly.)
    """
    user: str = Field(..., examples=["user:alice"])
    relations: List[str] = Field(default_factory=lambda: ["viewer", "editor", "owner"])


class RevokeAllOnObjectResponse(BaseModel):
    ok: bool
    deleted: int


# -----------------------
# Group membership
# -----------------------

class AddMemberResponse(BaseModel):
    ok: bool


class RemoveMemberResponse(BaseModel):
    ok: bool


# -----------------------
# Queries / Debug
# -----------------------

class CheckResponse(BaseModel):
    allowed: bool
    user: str
    relation: str
    object: str


class ListObjectsResponse(BaseModel):
    objects: List[str]


class ReadTuplesResponse(BaseModel):
    # returning OpenFGA raw payload for debugging
    data: dict
