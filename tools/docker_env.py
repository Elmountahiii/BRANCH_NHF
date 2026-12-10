"""Create .env.docker with random secrets for docker compose (never overwrites an existing file)."""
import secrets
from pathlib import Path

path = Path(__file__).resolve().parent.parent / ".env.docker"
if not path.exists():
    path.write_text(f"POSTGRES_PASSWORD={secrets.token_hex(24)}\nSESSION_SECRET={secrets.token_hex(32)}\n",
                    encoding="utf-8")
    print(f"created {path.name}")
