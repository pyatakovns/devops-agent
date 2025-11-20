from dataclasses import dataclass
from typing import Optional


@dataclass
class ConnectionSettings:
    host: str
    username: str
    port: int = 22
    password: Optional[str] = None
    key_path: Optional[str] = None
    timeout: int = 15


@dataclass
class CommandResult:
    command: str
    stdout: str
    stderr: str
    exit_status: int

    @property
    def succeeded(self) -> bool:
        return self.exit_status == 0
