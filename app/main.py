from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from typing import List

from app.openfga_client import get_client, get_store_and_model_ids
from app.schemas import (
    ShareRequest,
    ShareResponse,
    RevokeRequest,
    RevokeResponse,
    SetRoleRequest,
    SetRoleResponse,
    RevokeAllOnObjectRequest,
    RevokeAllOnObjectResponse,
    AddMemberResponse,
    RemoveMemberResponse,
    CheckResponse,
    ListObjectsResponse,
    ReadTuplesResponse,
)

app = FastAPI(
    title="OpenFGA + FastAPI Template",
    version="0.2.0",
    description=(
        "Template di riferimento per integrare OpenFGA in endpoint FastAPI.\n\n"
        "Copre: grant, revoke, replace/update (delete+write), check, list-objects e read (debug).\n\n"
        "Nota concettuale importante:\n"
        "- in OpenFGA, un 'permesso' è una TUPLE (user, relation, object)\n"
        "- le relazioni DERIVATE (es. can_view) non sono tuple salvate, quindi non si 'cancellano' direttamente\n"
        "- un 'update' di una tuple non esiste: si fa DELETE della vecchia tuple e WRITE della nuova\n"
    ),
)


# -----------------------
# Helpers
# -----------------------

ROLE_RELATIONS = {"viewer", "editor", "owner"}  # role-like direct relations for the demo model


def _ensure_role(role: str) -> None:
    if role not in ROLE_RELATIONS:
        raise HTTPException(status_code=400, detail=f"Invalid role '{role}'. Allowed: {sorted(ROLE_RELATIONS)}")


# -----------------------
# Health
# -----------------------

@app.get("/health")
def health():
    return {"ok": True}


# -----------------------
# Document permissions (write)
# -----------------------

@app.post("/documents/{doc_id}/share", response_model=ShareResponse)
def share_document(doc_id: str, body: ShareRequest):
    """
    GRANT: assegna una relazione diretta (viewer/editor/owner) ad un user o group-userset su un document.

    Esempio tuple scritta:
      user=group:engineering#member, relation=viewer, object=document:doc1
    """
    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    obj = f"document:{doc_id}"
    write_tuple = {"user": body.user, "relation": body.relation, "object": obj}

    try:
        client.write_tuples(store_id=store_id, model_id=model_id, writes=[write_tuple])
        return ShareResponse(ok=True, written=1)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{doc_id}/share", response_model=RevokeResponse)
def revoke_document_permission(doc_id: str, body: RevokeRequest):
    """
    REVOKE: rimuove una relazione diretta (tuple) da un soggetto su un document.

    NB: elimina SOLO la tuple diretta. Se un utente continua ad avere accesso via relazioni derivate
    (es. è membro di un gruppo che ha viewer), il check su can_view può restare TRUE.
    """
    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    obj = f"document:{doc_id}"
    delete_tuple = {"user": body.user, "relation": body.relation, "object": obj}

    try:
        client.write_tuples(store_id=store_id, model_id=model_id, deletes=[delete_tuple])
        return RevokeResponse(ok=True, deleted=1)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/documents/{doc_id}/set-role", response_model=SetRoleResponse)
def set_document_role(doc_id: str, body: SetRoleRequest):
    """
    UPDATE/REPLACE: imposta una *singola* role-style relation (viewer/editor/owner) per un subject su un document.

    Implementazione:
      1) delete tutte le tuple dirette tra {viewer, editor, owner} per (subject, document)
      2) write la nuova tuple (subject, role, document)

    Questo rende l’endpoint 'idempotent' e simile a un aggiornamento.
    """
    _ensure_role(body.role)

    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    obj = f"document:{doc_id}"

    deletes = [{"user": body.user, "relation": r, "object": obj} for r in ROLE_RELATIONS]
    writes = [{"user": body.user, "relation": body.role, "object": obj}]

    try:
        client.write_tuples(store_id=store_id, model_id=model_id, writes=writes, deletes=deletes)
        return SetRoleResponse(ok=True, deleted=len(deletes), written=1)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{doc_id}/revoke-all", response_model=RevokeAllOnObjectResponse)
def revoke_all_direct_permissions_on_document(doc_id: str, body: RevokeAllOnObjectRequest):
    """
    REVOKE-ALL (direct): rimuove un set di tuple dirette (default viewer/editor/owner) per un subject su un document.

    Utile per "rimuovi tutti i permessi diretti di alice su doc1".
    """
    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    obj = f"document:{doc_id}"
    deletes = [{"user": body.user, "relation": rel, "object": obj} for rel in body.relations]

    try:
        client.write_tuples(store_id=store_id, model_id=model_id, deletes=deletes)
        return RevokeAllOnObjectResponse(ok=True, deleted=len(deletes))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------
# Group membership (write)
# -----------------------

@app.post("/groups/{group_id}/members/{user_id}", response_model=AddMemberResponse)
def add_group_member(group_id: str, user_id: str):
    """
    Aggiunge un utente al gruppo (group#member).
    Scrive: user:{user_id} member group:{group_id}
    """
    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    write_tuple = {"user": f"user:{user_id}", "relation": "member", "object": f"group:{group_id}"}

    try:
        client.write_tuples(store_id=store_id, model_id=model_id, writes=[write_tuple])
        return AddMemberResponse(ok=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/groups/{group_id}/members/{user_id}", response_model=RemoveMemberResponse)
def remove_group_member(group_id: str, user_id: str):
    """
    Rimuove un utente dal gruppo (group#member).
    Cancella: user:{user_id} member group:{group_id}
    """
    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    delete_tuple = {"user": f"user:{user_id}", "relation": "member", "object": f"group:{group_id}"}

    try:
        client.write_tuples(store_id=store_id, model_id=model_id, deletes=[delete_tuple])
        return RemoveMemberResponse(ok=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------
# Queries (read/check/list)
# -----------------------

@app.get("/documents/{doc_id}/check", response_model=CheckResponse)
def check_document_access(
    doc_id: str,
    user_id: str = Query(..., description="Esempio: alice (diventa user:alice)"),
    relation: str = Query("can_view", description="Esempio: can_view / can_edit / viewer / editor / owner"),
):
    """
    Verifica se un utente ha una certa relazione su un document.

    Tipico in applicazioni:
    - prima di eseguire un'azione sensibile, fai check( user, 'can_edit', object )
    - se allowed=false -> 403
    """
    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    user = f"user:{user_id}"
    obj = f"document:{doc_id}"

    try:
        allowed = client.check(store_id=store_id, model_id=model_id, user=user, relation=relation, obj=obj)
        return CheckResponse(allowed=allowed, user=user, relation=relation, object=obj)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/users/{user_id}/documents", response_model=ListObjectsResponse)
def list_documents_for_user(
    user_id: str,
    relation: str = Query("can_view", description="Relazione da usare per list-objects (es. can_view)"),
):
    """
    Ritorna tutti i documenti che l'utente può vedere (ListObjects).

    Nota:
    - ListObjects è molto utile per pagine tipo "I miei documenti".
    - In produzione valuta caching/paginazione lato app e scelte di modello.
    """
    client = get_client()
    store_id, model_id = get_store_and_model_ids()

    try:
        objs = client.list_objects(store_id, model_id, user=f"user:{user_id}", relation=relation, type_name="document")
        return ListObjectsResponse(objects=objs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tuples", response_model=ReadTuplesResponse)
def read_tuples(
    object: str = Query(..., description="Esempio: document:doc1 oppure document:"),
    relation: str | None = Query(None, description="Esempio: viewer (opzionale)"),
    user: str | None = Query(None, description="Esempio: user:alice (opzionale)"),
):
    """
    Debug endpoint: Read tuples (solo relazioni dirette).

    Attenzione:
    - Read non espande relazioni derivate.
    - Per sapere se un utente ha accesso effettivo, usa Check o ListObjects.
    """
    client = get_client()
    store_id, _model_id = get_store_and_model_ids()

    tuple_key = {"object": object}
    if relation:
        tuple_key["relation"] = relation
    if user:
        tuple_key["user"] = user

    try:
        data = client.read_tuples(store_id, tuple_key=tuple_key)
        return ReadTuplesResponse(data=data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------
# Esempi curl
# -----------------------
# Setup:
#   uvicorn app.main:app --reload --port 8000
#
# 1) Aggiungi bob al gruppo engineering
# curl -X POST "http://127.0.0.1:8000/groups/engineering/members/bob"
#
# 2) Condividi doc1 con il gruppo engineering (tramite userset group:engineering#member)
# curl -X POST "http://127.0.0.1:8000/documents/doc1/share" \
#   -H "content-type: application/json" \
#   -d '{"user":"group:engineering#member","relation":"viewer"}'
#
# 3) Aggiorna ruolo di alice su doc1 a editor (delete viewer/editor/owner + write editor)
# curl -X PUT "http://127.0.0.1:8000/documents/doc1/set-role" \
#   -H "content-type: application/json" \
#   -d '{"user":"user:alice","role":"editor"}'
#
# 4) Revoca permesso specifico (direct tuple)
# curl -X DELETE "http://127.0.0.1:8000/documents/doc1/share" \
#   -H "content-type: application/json" \
#   -d '{"user":"group:engineering#member","relation":"viewer"}'
#
# 5) Revoca tutti i permessi diretti di alice su doc1
# curl -X DELETE "http://127.0.0.1:8000/documents/doc1/revoke-all" \
#   -H "content-type: application/json" \
#   -d '{"user":"user:alice","relations":["viewer","editor","owner"]}'
#
# 6) Check: bob può vedere doc1?
# curl "http://127.0.0.1:8000/documents/doc1/check?user_id=bob&relation=can_view"
#
# 7) Lista documenti che bob può vedere
# curl "http://127.0.0.1:8000/users/bob/documents?relation=can_view"
#
# 8) Debug: leggi tuple dirette su doc1
# curl "http://127.0.0.1:8000/tuples?object=document:doc1"
