import shutil
import subprocess

from devops_assistant.models import CommandResult, ConnectionSettings


class SSHConnector:
    """SSH connector built on top of the system ssh/sshpass binaries."""

    def __init__(self, settings: ConnectionSettings, dry_run: bool = False):
        self.settings = settings
        self.dry_run = dry_run

    def __enter__(self) -> "SSHConnector":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def close(self) -> None:
        return None

    def run(self, command: str) -> CommandResult:
        if self.dry_run:
            return CommandResult(command=command, stdout="", stderr="", exit_status=0)

        ssh_base_cmd = ["ssh", "-p", str(self.settings.port), "-o", "StrictHostKeyChecking=no"]
        if self.settings.key_path:
            ssh_base_cmd.extend(["-i", self.settings.key_path])

        target = f"{self.settings.username}@{self.settings.host}"

        prefix: list[str] = []
        if self.settings.password:
            if shutil.which("sshpass"):
                prefix = ["sshpass", "-p", self.settings.password]
            else:
                return CommandResult(
                    command=command,
                    stdout="",
                    stderr="Для паролей требуется утилита sshpass, но она не найдена.",
                    exit_status=1,
                )

        full_cmd = prefix + ssh_base_cmd + [target, command]
        result = subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
            timeout=self.settings.timeout,
        )
        return CommandResult(
            command=command,
            stdout=result.stdout,
            stderr=result.stderr,
            exit_status=result.returncode,
        )
