#!/usr/bin/env python3
"""Avisa a KORA el resultado del trabajo, firmado con HMAC-SHA256 (KORA_CALLBACK_SECRET).
Variables: KORA_CALLBACK_URL, KORA_JOB_ID, KORA_STATUS, KORA_DOWNLOAD_URL, KORA_RUN_URL, KORA_ERROR"""
import hashlib, hmac, json, os, urllib.request

url = os.environ.get("KORA_CALLBACK_URL", "").strip()
secret = os.environ.get("KORA_CALLBACK_SECRET", "")
if not url:
    print("Sin KORA_CALLBACK_URL: no se avisa (trabajo manual)."); raise SystemExit(0)
body = json.dumps({
    "jobId": os.environ.get("KORA_JOB_ID", ""),
    "status": os.environ.get("KORA_STATUS", "terminado"),
    "downloadUrl": os.environ.get("KORA_DOWNLOAD_URL", ""),
    "runUrl": os.environ.get("KORA_RUN_URL", ""),
    "error": os.environ.get("KORA_ERROR", ""),
}).encode()
headers = {"Content-Type": "application/json", "User-Agent": "kora-compilers"}
if secret:
    headers["X-Kora-Signature"] = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
req = urllib.request.Request(url, data=body, headers=headers, method="POST")
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Callback KORA:", r.status)
except Exception as e:
    print("Callback falló (el artefacto sigue en GitHub):", e)
