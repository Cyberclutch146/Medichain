from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-based configuration. Secrets come from the environment or `.env`, never from code."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./medichain-dev.db"
    # Supabase Auth: legacy projects sign access tokens with a shared HS256 secret; newer
    # projects use asymmetric keys published as JWKS at {supabase_url}/auth/v1/.well-known/jwks.json.
    supabase_url: str | None = None
    supabase_jwt_secret: str | None = None
    jwt_audience: str = "authenticated"
    cors_origins: list[str] = ["http://localhost:3000"]

    # Envelope encryption: a 32-byte key-encryption key, base64. Production moves it to a KMS.
    master_kek: str | None = None
    # File storage: Supabase Storage when a service key is set, else a local folder (dev, tests).
    supabase_service_key: str | None = None
    storage_bucket: str = "documents"
    storage_dir: str = "storage"
    max_upload_bytes: int = 15 * 1024 * 1024

    # Chain registration (Polygon Amoy, chain 80002). All three must be set, else documents stay
    # "registration_pending". The relayer key is a hot wallet: fund it with testnet MATIC only.
    chain_rpc_url: str | None = None
    relayer_private_key: str | None = None
    registry_address: str | None = None
    chain_network: str = "polygon-amoy"  # the label stored with registrations; chain 31337 is always "hardhat-local"

    # The RPC budget (plan 06 §4). The chain id is checked against the RPC before anything is sent.
    chain_id: int = 80002
    chain_block_time_s: float = Field(2.0, gt=0)  # receipt polling interval
    rpc_max_per_minute: int = Field(60, gt=0)
    anchor_gas_limit: int = Field(63_000, gt=21_000)  # the gas report for anchorRoot × 1.3
    max_fee_gwei: float = Field(200, gt=0)  # [ASSUMPTION] a ceiling, not the price paid
    chain_confirmations: int = Field(0, ge=0)  # for the anchoring worker (phase 5); Amoy value [VERIFY]

    # Local demo only (app/dev.py): POST /dev/token signs in the demo patient or doctor without
    # Supabase. Refused at startup unless the database is SQLite. CHAIN_RPC_URL=memory runs the
    # registry on an in-process EVM instead of a testnet; CHAIN_ID=31337 means a local Hardhat node.
    # Both are refused unless the database is SQLite.
    dev_login: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
