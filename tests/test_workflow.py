import os
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/collect.yml"


def step_script(name):
    text = WORKFLOW.read_text(encoding="utf-8")
    step = text.split(f"      - name: {name}\n", 1)[1]
    script = step.split("        run: |\n", 1)[1].split("\n      - ", 1)[0]
    return textwrap.dedent(script)


class WorkflowTest(unittest.TestCase):
    def test_schedule_and_daylight_saving_guards(self):
        schedules = re.findall(r"cron: '([^']+)'", WORKFLOW.read_text())
        self.assertEqual(schedules, [
            "13 15,21 * * *", "13 16,22 * * *",
            "15 0 * * *", "15 1 * * *",
        ])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            date = path / "date"
            date.write_text('#!/bin/sh\nprintf "%s\\n" "$TEST_OFFSET"\n')
            date.chmod(0o755)
            for offset, accepted in (("-0400", {schedules[0], schedules[2]}),
                                     ("-0500", {schedules[1], schedules[3]})):
                for schedule in schedules:
                    output = path / "output"
                    output.write_text("")
                    env = {**os.environ, "PATH": f"{path}:{os.environ['PATH']}",
                           "TEST_OFFSET": offset, "SCHEDULE": schedule,
                           "EVENT_NAME": "schedule", "GITHUB_OUTPUT": str(output)}
                    subprocess.run(["bash", "-e", "-c", step_script("Check Eastern time")],
                                   env=env, check=True)
                    self.assertEqual(output.read_text() == "run=true\n", schedule in accepted)
            env.update(EVENT_NAME="workflow_dispatch", SCHEDULE="", GITHUB_OUTPUT=str(output))
            output.write_text("")
            subprocess.run(["bash", "-e", "-c", step_script("Check Eastern time")],
                           env=env, check=True)
            self.assertEqual(output.read_text(), "run=true\n")

    def test_dispatch_tokens_and_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            gh = path / "gh"
            gh.write_text('#!/bin/sh\nprintf "%s\\n" "$GH_TOKEN" "$@" > "$CALL_LOG"\nexit "$GH_EXIT"\n')
            gh.chmod(0o755)
            log = path / "call"
            for pat, token, gh_exit, exit_code, warning in (
                ("pat", "workflow", "0", 0, False),
                ("", "workflow", "0", 0, False),
                ("", "workflow", "1", 0, True),
                ("", "", "0", 0, True),
                ("pat", "workflow", "1", 1, False),
            ):
                with self.subTest(pat=pat, token=token, gh_exit=gh_exit):
                    log.unlink(missing_ok=True)
                    env = {**os.environ, "PATH": f"{path}:{os.environ['PATH']}",
                           "CROSS_REPO_PAT": pat, "WORKFLOW_TOKEN": token,
                           "CALL_LOG": str(log), "GH_EXIT": gh_exit}
                    result = subprocess.run(
                        ["bash", "-e", "-c", step_script("Notify cross-sport parlay builder")],
                        env=env, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, exit_code)
                    self.assertEqual("::warning::" in result.stdout, warning)
                    if pat or token:
                        self.assertEqual(log.read_text().splitlines(), [
                            pat or token, "api", "--method", "POST",
                            "repos/eookodik/Cross-Sport-Parlay-Builder/dispatches",
                            "-f", "event_type=model-updated",
                        ])
                    else:
                        self.assertFalse(log.exists())


if __name__ == "__main__":
    unittest.main()
