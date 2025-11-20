from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Protocol, Tuple

from devops_assistant.models import CommandResult


class CommandRunner(Protocol):
    def run(self, command: str) -> CommandResult:
        ...


@dataclass
class AssistantReport:
    steps: List[CommandResult]

    def summary(self) -> str:
        if not self.steps:
            return "No actions were executed."
        failed = [step for step in self.steps if not step.succeeded]
        if not failed:
            return "Все шаги успешно выполнены, окружение настроено."
        failed_list = "\n".join(
            f"- {step.command}: {step.stderr or 'Неизвестная ошибка'}" for step in failed
        )
        return "Обнаружены проблемы при выполнении:\n" + failed_list


class ServerAssistant:
    def __init__(self, runner: CommandRunner, dry_run: bool = False):
        self.runner = runner
        self.dry_run = dry_run

    def run_health_check(self) -> AssistantReport:
        commands = [
            "uptime",
            "df -h",
            "free -m",
            "systemctl --failed",
        ]
        results = [self.runner.run(cmd) for cmd in commands]
        return AssistantReport(steps=results)

    def detect_package_manager(self) -> Tuple[str | None, List[CommandResult]]:
        candidates = ("apt-get", "yum", "dnf", "pacman")
        executed: List[CommandResult] = []
        for candidate in candidates:
            result = self.runner.run(f"command -v {candidate}")
            executed.append(result)
            if result.succeeded:
                return candidate, executed
        return None, executed

    def install_packages(self, packages: Iterable[str]) -> AssistantReport:
        package_list = list(packages)
        if not package_list:
            return AssistantReport(steps=[])

        manager, detection_steps = self.detect_package_manager()
        if manager is None:
            return AssistantReport(steps=detection_steps)

        commands = self._build_install_commands(manager, package_list)
        results = detection_steps + [self.runner.run(cmd) for cmd in commands]
        return AssistantReport(results)

    def _build_install_commands(self, manager: str, packages: List[str]) -> List[str]:
        joined_packages = " ".join(packages)
        if manager == "apt-get":
            return [
                "sudo apt-get update -y",
                f"sudo apt-get install -y {joined_packages}",
            ]
        if manager in {"yum", "dnf"}:
            return [
                f"sudo {manager} makecache --timer",
                f"sudo {manager} install -y {joined_packages}",
            ]
        if manager == "pacman":
            return [
                "sudo pacman -Sy --noconfirm",
                f"sudo pacman -S --noconfirm {joined_packages}",
            ]
        return [f"echo 'Unsupported package manager: {manager}'"]


def format_report(report: AssistantReport) -> str:
    lines = []
    for step in report.steps:
        status = "✅" if step.succeeded else "❌"
        lines.append(f"{status} {step.command}")
        if step.stderr and not step.succeeded:
            lines.append(f"   stderr: {step.stderr.strip()}")
    lines.append(report.summary())
    return "\n".join(lines)
