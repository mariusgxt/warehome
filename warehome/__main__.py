import argparse
import socket

import uvicorn

from warehome.app import create_app
from warehome.config import AppSettings


def _lan_address() -> str | None:
    # Connecting a UDP socket sends nothing; it only asks the OS which interface would be used.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe_socket:
            probe_socket.connect(("192.0.2.1", 80))
            return probe_socket.getsockname()[0]
    except OSError:
        return None


def main() -> None:
    env_settings = AppSettings.from_env()
    arg_parser = argparse.ArgumentParser(prog="warehome", description="Self-hosted parts and tools inventory")
    arg_parser.add_argument("--host", default=env_settings.settings_host)
    arg_parser.add_argument("--port", type=int, default=env_settings.settings_port)
    cli_args = arg_parser.parse_args()

    app_settings = AppSettings(
        settings_data_dir=env_settings.settings_data_dir,
        settings_host=cli_args.host,
        settings_port=cli_args.port,
        settings_extra_synonyms=env_settings.settings_extra_synonyms,
    )
    print(f"Warehome data: {app_settings.settings_data_dir}")
    print(f"Open on this PC:  http://localhost:{app_settings.settings_port}")
    if app_settings.settings_host == "0.0.0.0" and (lan_ip := _lan_address()):
        print(f"Open on your phone: http://{lan_ip}:{app_settings.settings_port}")
    uvicorn.run(create_app(app_settings), host=app_settings.settings_host, port=app_settings.settings_port)


if __name__ == "__main__":
    main()
