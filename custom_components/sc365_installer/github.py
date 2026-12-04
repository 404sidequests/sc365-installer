"""Accesso alle release del repository privato (API GitHub, token in sola lettura)."""
from __future__ import annotations

import aiohttp

from .const import API, REPO


class AccessDenied(Exception):
    """Codice d'accesso non valido, scaduto o revocato."""


class ReleaseError(Exception):
    """Errore di rete o release non trovata."""


class NotModified(Exception):
    """La release più recente non è cambiata dall'ultimo controllo (HTTP 304)."""


def _headers(token: str, accept: str = "application/vnd.github+json") -> dict:
    return {
        "Authorization": f"Bearer {token.strip()}",
        "Accept": accept,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "sc365-installer",
    }


async def latest_release(session: aiohttp.ClientSession, token: str, etag: str | None = None) -> dict:
    """Ultima release pubblicata: tag, nome, note, URL dell'archivio .zip ed ETag.

    Con `etag` la richiesta è condizionale: se nulla è cambiato solleva NotModified."""
    url = f"{API}/repos/{REPO}/releases/latest"
    headers = _headers(token)
    if etag:
        headers["If-None-Match"] = etag
    try:
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            if resp.status == 304:
                raise NotModified()
            if resp.status in (401, 403, 404):
                # 404: con un token senza accesso il repository privato "non esiste"
                raise AccessDenied(f"HTTP {resp.status}")
            if resp.status != 200:
                raise ReleaseError(f"HTTP {resp.status}")
            data = await resp.json()
            new_etag = resp.headers.get("ETag")
    except aiohttp.ClientError as err:
        raise ReleaseError(str(err)) from err
    asset = next((a for a in data.get("assets") or [] if str(a.get("name", "")).endswith(".zip")), None)
    if not asset:
        raise ReleaseError("la release non contiene un archivio .zip")
    return {
        "tag": data.get("tag_name"),
        "name": data.get("name") or data.get("tag_name"),
        "notes": data.get("body") or "",
        "published": data.get("published_at"),
        "asset_url": asset.get("url"),
        "size": asset.get("size"),
        "etag": new_etag,
    }


async def download_asset(session: aiohttp.ClientSession, token: str, asset_url: str) -> bytes:
    """Scarica l'archivio della release (max 20 MB)."""
    try:
        async with session.get(asset_url, headers=_headers(token, "application/octet-stream"),
                               timeout=aiohttp.ClientTimeout(total=120)) as resp:
            if resp.status in (401, 403, 404):
                raise AccessDenied(f"HTTP {resp.status}")
            if resp.status != 200:
                raise ReleaseError(f"HTTP {resp.status}")
            limit = 20 * 1024 * 1024
            buf = bytearray()
            async for chunk in resp.content.iter_chunked(65536):
                buf += chunk
                if len(buf) > limit:
                    raise ReleaseError("archivio troppo grande")
    except aiohttp.ClientError as err:
        raise ReleaseError(str(err)) from err
    return bytes(buf)
