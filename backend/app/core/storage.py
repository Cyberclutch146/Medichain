"""Blob storage for ciphertext only. Supabase Storage in production, a local folder otherwise."""

from pathlib import Path

import httpx

from app.core.config import get_settings


async def put(key: str, data: bytes) -> None:
    s = get_settings()
    if s.supabase_service_key:
        async with httpx.AsyncClient() as c:
            r = await c.post(
                f"{s.supabase_url}/storage/v1/object/{s.storage_bucket}/{key}",
                content=data,
                headers={"Authorization": f"Bearer {s.supabase_service_key}", "Content-Type": "application/octet-stream"},
            )
            r.raise_for_status()  # [VERIFY] against a real Supabase project; tests use the local folder
        return
    path = Path(s.storage_dir) / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


async def get(key: str) -> bytes:
    s = get_settings()
    if s.supabase_service_key:
        async with httpx.AsyncClient() as c:
            r = await c.get(
                f"{s.supabase_url}/storage/v1/object/{s.storage_bucket}/{key}",
                headers={"Authorization": f"Bearer {s.supabase_service_key}"},
            )
            r.raise_for_status()
            return r.content
    return (Path(s.storage_dir) / key).read_bytes()


async def delete(key: str) -> None:
    s = get_settings()
    if s.supabase_service_key:
        async with httpx.AsyncClient() as c:
            r = await c.delete(
                f"{s.supabase_url}/storage/v1/object/{s.storage_bucket}/{key}",
                headers={"Authorization": f"Bearer {s.supabase_service_key}"},
            )
            if r.status_code not in (200, 204, 404):
                r.raise_for_status()
        return
    path = Path(s.storage_dir) / key
    if path.exists():
        path.unlink()
