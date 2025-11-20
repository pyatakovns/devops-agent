import unittest
from typing import Dict

from devops_assistant.assistant import AssistantReport, CommandRunner, ServerAssistant, format_report
from devops_assistant.models import CommandResult


class FakeRunner(CommandRunner):
    def __init__(self, responses: Dict[str, CommandResult]):
        self.responses = responses
        self.commands = []

    def run(self, command: str) -> CommandResult:
        self.commands.append(command)
        return self.responses.get(
            command,
            CommandResult(command=command, stdout="", stderr="", exit_status=0),
        )


class AssistantTests(unittest.TestCase):
    def test_detects_package_manager(self) -> None:
        responses = {
            "command -v apt-get": CommandResult("command -v apt-get", "", "", 0),
        }
        assistant = ServerAssistant(FakeRunner(responses))

        manager, steps = assistant.detect_package_manager()

        self.assertEqual(manager, "apt-get")
        self.assertEqual(len(steps), 1)

    def test_install_packages_builds_commands(self) -> None:
        responses = {
            "command -v apt-get": CommandResult("command -v apt-get", "", "", 0),
        }
        runner = FakeRunner(responses)
        assistant = ServerAssistant(runner)

        report = assistant.install_packages(["nginx", "htop"])

        self.assertEqual(
            runner.commands,
            [
                "command -v apt-get",
                "sudo apt-get update -y",
                "sudo apt-get install -y nginx htop",
            ],
        )
        self.assertEqual(len(report.steps), 3)

    def test_health_check_runs_all_commands(self) -> None:
        runner = FakeRunner({})
        assistant = ServerAssistant(runner)

        report = assistant.run_health_check()

        self.assertEqual(
            runner.commands,
            [
                "uptime",
                "df -h",
                "free -m",
                "systemctl --failed",
            ],
        )
        self.assertEqual(len(report.steps), 4)

    def test_report_highlights_failures(self) -> None:
        report = AssistantReport(
            steps=[
                CommandResult("uptime", "ok", "", 0),
                CommandResult("df -h", "", "disk full", 1),
            ]
        )

        formatted = format_report(report)

        self.assertIn("❌ df -h", formatted)
        self.assertIn("disk full", formatted)
        self.assertIn("Обнаружены проблемы", formatted)


if __name__ == "__main__":
    unittest.main()
