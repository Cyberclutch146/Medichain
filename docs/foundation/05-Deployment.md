# Staging & Production Deployment Runbook (C5)

This guide covers deploying MediChain to hosted infrastructure: **Supabase** (Postgres, Auth, Storage), **Polygon Amoy** (`DocumentRegistry.sol`), and managed compute (`render.yaml` / Docker + Vercel or Render for `frontend`).

## 1. Hosted Database, Auth & Storage (Supabase)

1. Create a Supabase project in `ap-south-1` (Mumbai) for DPDP-aligned residency.
2. Under **Authentication → Providers**:
   - Enable **Phone** OTP as the primary patient & doctor login method.
   - Enable **Email** (OTP / Magic Link) as the fallback login method.
3. Under **Storage**:
   - Create a **private** bucket named `documents` (ciphertext only; wrapped keys stay in Postgres `documents` + `user_keys`).
4. Collect:
   - `DATABASE_URL` (`postgresql+asyncpg://postgres:<password>@<host>:5432/postgres`)
   - `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (backend)
   - `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` (frontend)

## 2. Smart Contract Deployment (Polygon Amoy)

Fund a **testnet-only** relayer address with Amoy POL/MATIC, then compile (if needed) and deploy:

```bash
cd backend
CHAIN_RPC_URL=https://rpc-amoy.polygon.technology \
RELAYER_PRIVATE_KEY=0x<testnet_key> \
uv run python scripts/deploy_contract.py
```

Copy the printed `REGISTRY_ADDRESS` into the backend environment. Keep `contracts/DocumentRegistry.json` synced via `scripts/compile_contract.py`.

## 3. Migrations & Pre-Flight Verification

Generate a fresh 32-byte base64 master KEK:

```bash
python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"
```

Run database migrations and the staging config check:

```bash
cd backend
uv run alembic upgrade head
uv run python scripts/verify_staging.py
```

## 4. Service Deployment

- **Option A (`render.yaml`):** Connect the repository to Render Blueprints to provision `medichain-api` (`backend/Dockerfile`, `/health` check) and `medichain-web` (`frontend`).
- **Option B (Vercel + Docker):** Deploy `backend/Dockerfile` to Cloud Run / Fly.io and `frontend/` to Vercel with `NEXT_PUBLIC_API_URL=https://<api-host>/api/v1` and `NEXT_PUBLIC_DEV_LOGIN=false`.

> [!IMPORTANT]
> Never enable `DEV_LOGIN=true` or `NEXT_PUBLIC_DEV_LOGIN=true` on a shared staging or production deployment, and never add a provider to `PHI_APPROVED_PROVIDERS` unless it has a signed agreement covering health data (free `:free` models are refused regardless).
