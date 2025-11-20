import argparse
from typing import Iterable

from devops_assistant.assistant import ServerAssistant, format_report
from devops_assistant.models import ConnectionSettings
from devops_assistant.ssh_connector import SSHConnector


def parse_packages(package_args: Iterable[str]) -> list[str]:
    packages: list[str] = []
    for value in package_args:
        packages.extend(value.split(","))
    return [pkg.strip() for pkg in packages if pkg.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="DevOps helper for SSH automation")
    parser.add_argument("host", help="Server hostname or IP")
    parser.add_argument("username", help="SSH username")
    parser.add_argument(
        "--password", help="SSH password (mutually exclusive with --key)", default=None
    )
    parser.add_argument("--key", help="Path to SSH private key", default=None)
    parser.add_argument("--port", type=int, default=22, help="SSH port")
    parser.add_argument("--timeout", type=int, default=15, help="Connection timeout in seconds")
    parser.add_argument("--dry-run", action="store_true", help="Generate commands without executing")

    subparsers = parser.add_subparsers(dest="command", required=True)

    diagnose_parser = subparsers.add_parser("diagnose", help="Run health checks on the server")
    diagnose_parser.set_defaults(command="diagnose")

    install_parser = subparsers.add_parser("install", help="Install packages on the server")
    install_parser.add_argument(
        "packages",
        nargs="+",
        help="Packages to install (comma-separated values are supported)",
    )
    install_parser.set_defaults(command="install")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    settings = ConnectionSettings(
        host=args.host,
        username=args.username,
        password=args.password,
        key_path=args.key,
        port=args.port,
        timeout=args.timeout,
    )

    if args.password and args.key:
        parser.error("Use either --password or --key, not both.")

    with SSHConnector(settings, dry_run=args.dry_run) as connector:
        assistant = ServerAssistant(connector, dry_run=args.dry_run)

        if args.command == "diagnose":
            report = assistant.run_health_check()
        elif args.command == "install":
            packages = parse_packages(args.packages)
            report = assistant.install_packages(packages)
        else:
            parser.error("Unsupported command")
            return

    print(format_report(report))


if __name__ == "__main__":
    main()
