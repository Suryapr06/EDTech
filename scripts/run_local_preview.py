"""Local launcher for testing the Unified OCI + APEX Microservice offline on 127.0.0.1:8080."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OCI_SERVICE_DIR = ROOT / "oci_service"
if str(OCI_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(OCI_SERVICE_DIR))

from app_server import create_oci_server  # noqa: E402


def main() -> None:
    host = "127.0.0.1"
    port = 8080
    server = create_oci_server(host, port)
    print(f"EdTech OCI + APEX Unified Microservice running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.server_close()


if __name__ == "__main__":
    main()
