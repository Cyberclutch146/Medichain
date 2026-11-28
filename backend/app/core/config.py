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
    firebase_project_id: str | None = None
    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    twilio_api_key_sid: str | None = None
    twilio_api_key_secret: str | None = None
    twilio_from_number: str | None = None
    twilio_verify_service_sid: str | None = None
    phone_otp_secret: str | None = None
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
    auto_verify_doctors: bool = False  # local SQLite demo only (app/dev.py): every doctor application is approved

    # Model gateway (C1, AI rule R4): real patient data (PHI) goes only to a provider named here,
    # e.g. ["document_ai"]. Each call names its real destination ("openrouter", "gemini_api", or
    # AI_GATEWAY_PROVIDER for AI_ENDPOINT_URL); a config label can't vouch for another provider.
    phi_approved_providers: list[str] = []
    ai_gateway_provider: str = "local"  # the provider behind AI_ENDPOINT_URL (OCR)
    ai_model_id: str = "medichain-deterministic-v1"
    ai_endpoint_url: str | None = None
    ai_api_key: str | None = None

    # Upload document classifier gate: accepts lab reports, medical prescriptions, or medicine receipts.
    document_classifier_enabled: bool = False
    gemini_api_key: str | None = None
    gemini_classifier_model: str = "gemini-3-flash-preview"

    # OpenRouter LLM integration for "Ask your record" assistant:
    openrouter_api_key: str | None = None
    openrouter_model: str = "nvidia/nemotron-3.5-lightning:free"
    openrouter_vision_model: str = "nvidia/nemotron-3.5-super-vl:free"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
