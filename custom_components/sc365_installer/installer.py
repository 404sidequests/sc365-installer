"""Installazione dell'archivio di una release in <config>/custom_components/sc365.

Sincrono: va eseguito nell'executor. L'installazione è atomica per quanto
possibile: la versione precedente viene spostata in un backup e ripristinata se
qualcosa va storto.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import zipfile

from .const import MARKER, TARGET_DOMAIN


class InstallError(Exception):
    """Archivio non valido o scrittura non riuscita."""


def target_dir(config_dir: str) -> str:
    return os.path.join(config_dir, "custom_components", TARGET_DOMAIN)


def installed_release(config_dir: str) -> str | None:
    """Release installata dall'installer, oppure versione del manifest (installazione manuale)."""
    tdir = target_dir(config_dir)
    try:
        with open(os.path.join(tdir, MARKER), encoding="utf-8") as f:
            tag = f.read().strip()
            if tag:
                return tag
    except OSError:
        pass
    try:
        with open(os.path.join(tdir, "manifest.json"), encoding="utf-8") as f:
            return "manuale " + str(json.load(f).get("version") or "?")
    except (OSError, ValueError):
        return None


def install_zip(config_dir: str, data: bytes, tag: str) -> None:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as err:
        raise InstallError("archivio non valido") from err
    names = zf.namelist()
    # cartella dell'integrazione nell'archivio: quella che contiene manifest.json
    prefix = None
    for n in names:
        norm = n.replace("\\", "/")
        if norm.endswith(f"{TARGET_DOMAIN}/manifest.json") or norm == "manifest.json":
            prefix = norm[: -len("manifest.json")]
            break
    if prefix is None:
        raise InstallError("manifest.json non trovato nell'archivio")
    try:
        manifest = json.loads(zf.read(prefix + "manifest.json"))
    except (KeyError, ValueError) as err:
        raise InstallError("manifest.json illeggibile") from err
    if manifest.get("domain") != TARGET_DOMAIN:
        raise InstallError("l'archivio non contiene l'integrazione sc365")

    # temporanei e backup FUORI da custom_components (HA vi cercherebbe integrazioni)
    work = os.path.join(config_dir, ".sc365_installer")
    tdir = target_dir(config_dir)
    tmp = os.path.join(work, "new")
    bak = os.path.join(work, "backup")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    os.makedirs(os.path.dirname(tdir), exist_ok=True)
    root = os.path.realpath(tmp)
    try:
        for info in zf.infolist():
            norm = info.filename.replace("\\", "/")
            if not norm.startswith(prefix) or norm.endswith("/"):
                continue
            rel = norm[len(prefix):]
            dest = os.path.realpath(os.path.join(tmp, rel))
            if not dest.startswith(root + os.sep):  # niente percorsi fuori dalla cartella
                raise InstallError(f"percorso non ammesso nell'archivio: {norm}")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with zf.open(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
        with open(os.path.join(tmp, MARKER), "w", encoding="utf-8") as f:
            f.write(tag)
        shutil.rmtree(bak, ignore_errors=True)
        if os.path.isdir(tdir):
            os.replace(tdir, bak)
        try:
            os.replace(tmp, tdir)
        except OSError:
            if os.path.isdir(bak) and not os.path.isdir(tdir):
                os.replace(bak, tdir)  # ripristina la versione precedente
            raise
    except OSError as err:
        raise InstallError(f"scrittura non riuscita: {err}") from err
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
