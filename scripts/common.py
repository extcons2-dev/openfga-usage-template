from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv


def _truthy(val: str | None, default: bool = True) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "y", "on"}


def load_env() -> None:
    # Loads .env if present
    load_dotenv(override=False)


def get_env(name: str, fallback: str | None = None) -> str | None:
    return os.getenv(name) or (os.getenv(fallback) if fallback else None)


@dataclass
class OpenFGAConfig:
    api_url: str
    store_id: Optional[str] = None
    model_id: Optional[str] = None
    token: Optional[str] = None
    timeout_seconds: int = 10
    verify_tls: bool = True
    ca_bundle: Optional[str] = None
    debug_http: bool = False

    @staticmethod
    def from_env() -> "OpenFGAConfig":
        load_env()
        api_url = get_env("OPENFGA_API_URL", "FGA_API_URL")
        if not api_url:
            raise RuntimeError("Missing OPENFGA_API_URL (or FGA_API_URL) in environment/.env")

        store_id = get_env("OPENFGA_STORE_ID", "FGA_STORE_ID")
        model_id = get_env("OPENFGA_MODEL_ID", "FGA_MODEL_ID")
        token = get_env("OPENFGA_API_TOKEN", "FGA_API_TOKEN")

        timeout_str = get_env("OPENFGA_TIMEOUT_SECONDS", None) or "10"
        verify_tls = _truthy(get_env("OPENFGA_VERIFY_TLS", None), default=True)
        ca_bundle = get_env("OPENFGA_CA_BUNDLE", None)
        debug_http = _truthy(get_env("OPENFGA_DEBUG_HTTP", None), default=False)

        return OpenFGAConfig(
            api_url=api_url.rstrip("/"),
            store_id=store_id,
            model_id=model_id,
            token=token,
            timeout_seconds=int(timeout_str),
            verify_tls=verify_tls,
            ca_bundle=ca_bundle,
            debug_http=debug_http,
        )


class OpenFGAHTTPClient:
    """
    Minimal HTTP client for OpenFGA endpoints used in this repo.

    It follows the OpenFGA docs:
    - Check: POST /stores/{store_id}/check with {authorization_model_id, tuple_key}
    - Write tuples: POST /stores/{store_id}/write with {authorization_model_id, writes:{tuple_keys:[...]}, deletes:{...}}
    - Read: POST /stores/{store_id}/read with {tuple_key:{...}}
    - ListObjects: POST /stores/{store_id}/list-objects with {authorization_model_id, type, relation, user}
    - WriteAuthorizationModel: POST /stores/{store_id}/authorization-models with {schema_version, type_definitions}
    - CreateStore: POST /stores with {name}
    """

    def __init__(self, cfg: OpenFGAConfig):
        self.cfg = cfg
        self.session = requests.Session()

    def _headers(self) -> Dict[str, str]:
        headers = {"content-type": "application/json"}
        if self.cfg.token:
            headers["Authorization"] = f"Bearer {self.cfg.token}"
        return headers

    def _verify(self) -> bool | str:
        # requests supports verify=True/False or a path to CA bundle
        if self.cfg.ca_bundle:
            return self.cfg.ca_bundle
        return self.cfg.verify_tls

    def _request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.cfg.api_url}{path}"
        data = json.dumps(body) if body is not None else None

        if self.cfg.debug_http:
            print(f"\n>>> {method} {url}")
            if body is not None:
                print(json.dumps(body, indent=2))

        resp = self.session.request(
            method=method,
            url=url,
            headers=self._headers(),
            data=data,
            timeout=self.cfg.timeout_seconds,
            verify=self._verify(),
        )

        if self.cfg.debug_http:
            print(f"<<< HTTP {resp.status_code}")
            print(resp.text)

        try:
            payload = resp.json() if resp.text else {}
        except Exception:
            payload = {"_raw": resp.text}

        if resp.status_code >= 400:
            raise RuntimeError(f"OpenFGA API error {resp.status_code} on {method} {path}: {payload}")

        return payload

    # ---------- Store ----------
    def create_store(self, name: str) -> Dict[str, Any]:
        return self._request("POST", "/stores", {"name": name})

    def list_stores(self) -> Dict[str, Any]:
        return self._request("GET", "/stores")

    # ---------- Models ----------
    def write_authorization_model(self, store_id: str, schema_version: str, type_definitions: list[dict]) -> str:
        body = {"schema_version": schema_version, "type_definitions": type_definitions}
        res = self._request("POST", f"/stores/{store_id}/authorization-models", body)
        # docs: {"authorization_model_id": "..."}
        model_id = res.get("authorization_model_id") or res.get("id")
        if not model_id:
            raise RuntimeError(f"Unexpected response for write_authorization_model: {res}")
        return model_id

    def read_authorization_models(self, store_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/stores/{store_id}/authorization-models")

    # ---------- Tuples ----------
    def write_tuples(self, store_id: str, model_id: str | None, writes: list[dict] | None = None, deletes: list[dict] | None = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if writes:
            body["writes"] = {"tuple_keys": writes}
        if deletes:
            body["deletes"] = {"tuple_keys": deletes}
        if model_id:
            body["authorization_model_id"] = model_id
        return self._request("POST", f"/stores/{store_id}/write", body)

    def read_tuples(self, store_id: str, tuple_key: Dict[str, Any] | None = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if tuple_key:
            body["tuple_key"] = tuple_key
        return self._request("POST", f"/stores/{store_id}/read", body)

    # ---------- Queries ----------
    def check(self, store_id: str, model_id: str | None, user: str, relation: str, obj: str, contextual_tuples: Optional[list[dict]] = None) -> bool:
        body: Dict[str, Any] = {
            "tuple_key": {"user": user, "relation": relation, "object": obj}
        }
        if model_id:
            body["authorization_model_id"] = model_id
        if contextual_tuples:
            body["contextual_tuples"] = {"tuple_keys": contextual_tuples}

        res = self._request("POST", f"/stores/{store_id}/check", body)
        allowed = res.get("allowed")
        if allowed is None:
            raise RuntimeError(f"Unexpected response for check: {res}")
        return bool(allowed)

    def list_objects(self, store_id: str, model_id: str | None, user: str, relation: str, type_name: str, contextual_tuples: Optional[list[dict]] = None) -> list[str]:
        body: Dict[str, Any] = {"user": user, "relation": relation, "type": type_name}
        if model_id:
            body["authorization_model_id"] = model_id
        if contextual_tuples:
            body["contextual_tuples"] = {"tuple_keys": contextual_tuples}

        res = self._request("POST", f"/stores/{store_id}/list-objects", body)
        objects = res.get("objects") or []
        return list(objects)
