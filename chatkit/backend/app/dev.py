"""Start the local API from the backend directory on any platform."""

import os
import re
from pathlib import Path

import uvicorn


def main() -> None:
    # Vite reads the port from the shell before either server loads .env.local.
    port = os.getenv("CHATKIT_PORT") or "8000"
    if not re.fullmatch(r"[0-9]{1,5}", port) or not 1 <= int(port) <= 65535:
        raise SystemExit("Set CHATKIT_PORT to a port number between 1 and 65535.")

    env_file = Path("../.env.local")
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=int(port),
        reload=True,
        reload_dirs=["app"],
        env_file=env_file if env_file.is_file() else None,
    )


if __name__ == "__main__":
    main()
