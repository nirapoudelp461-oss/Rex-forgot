"""Central Firebase Realtime Database adapter for REXXGLORY.

Server-side only. A Firebase service account must be supplied by Railway as
FIREBASE_SERVICE_ACCOUNT_JSON or GOOGLE_APPLICATION_CREDENTIALS. The public
Firebase web config below is informational and is not an authorization token.
"""
from __future__ import annotations
import json
import builtins
import os
import threading
from typing import Any, Callable

FIREBASE_CONFIG = {
    "apiKey": "AIzaSyARlTeIEmbs_s0kd6ptHQIFM6PJNrroKfA",
    "authDomain": "tempmail-57378.firebaseapp.com",
    "databaseURL": "https://tempmail-57378-default-rtdb.firebaseio.com",
    "projectId": "tempmail-57378",
    "storageBucket": "tempmail-57378.firebasestorage.app",
    "messagingSenderId": "1088233077799",
    "appId": "1:1088233077799:web:3bc0be02fd495567c96202",
}

_lock = threading.RLock()
_app = None
_db = None


def _initialize():
    global _app, _db
    with _lock:
        if _db is not None:
            return _db
        try:
            import firebase_admin
            from firebase_admin import credentials, db
        except ImportError as exc:
            raise RuntimeError("Firebase SDK is missing. Install firebase-admin from requirements.txt.") from exc
        raw = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
        cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if raw:
            try:
                cred_obj = credentials.Certificate(json.loads(raw))
            except Exception as exc:
                raise RuntimeError("FIREBASE_SERVICE_ACCOUNT_JSON is not valid service-account JSON.") from exc
        elif cred_path:
            if not os.path.isfile(cred_path):
                raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS points to a missing file.")
            cred_obj = credentials.Certificate(cred_path)
        else:
            raise RuntimeError("Firebase server credentials are required. Set FIREBASE_SERVICE_ACCOUNT_JSON or GOOGLE_APPLICATION_CREDENTIALS on Railway.")
        try:
            _app = firebase_admin.get_app()
        except ValueError:
            _app = firebase_admin.initialize_app(cred_obj, {"databaseURL": FIREBASE_CONFIG["databaseURL"]})
        _db = db
        return _db


def _ref(path: str):
    normalized = "/" + path.strip("/") if path.strip("/") else "/"
    return _initialize().reference(normalized)


def get(path: str, default: Any = None) -> Any:
    value = _ref(path).get()
    return default if value is None else value


def set(path: str, value: Any) -> None:
    _ref(path).set(_json_safe(value))


def update(path: str, values: dict) -> None:
    _ref(path).update(_json_safe(values))


def delete(path: str) -> None:
    _ref(path).delete()


def transaction(path: str, updater: Callable[[Any], Any]) -> Any:
    return _ref(path).transaction(lambda current: _json_safe(updater(current)))


def push(path: str, value: Any) -> str:
    ref = _ref(path).push(_json_safe(value))
    return str(ref.key)


def _json_safe(value: Any) -> Any:
    if isinstance(value, (bytes, bytearray)):
        return {"__bytes_hex__": bytes(value).hex()}
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, builtins.set)):
        return [_json_safe(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"Unsupported Firebase value: {type(value).__name__}")


def decode(value: Any) -> Any:
    if isinstance(value, dict):
        if builtins.set(value) == {"__bytes_hex__"}:
            try:
                return bytes.fromhex(value["__bytes_hex__"])
            except Exception:
                return b""
        return {k: decode(v) for k, v in value.items()}
    if isinstance(value, list):
        return [decode(v) for v in value]
    return value
