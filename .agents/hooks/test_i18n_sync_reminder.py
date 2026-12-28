"""Contract checks for both clients; no repository content is edited."""
import json
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / ".agents/hooks/i18n-sync-reminder.sh"


class ReminderTests(unittest.TestCase):
    def run_hook(self, payload, command=None, cwd=ROOT):
        result = subprocess.run(
            command or ["bash", str(HOOK)],
            input=payload if isinstance(payload, str) else json.dumps(payload),
            text=True, capture_output=True, cwd=cwd, check=True,
        )
        return json.loads(result.stdout) if result.stdout.strip() else None

    def context(self, payload, **kwargs):
        output = self.run_hook(payload, **kwargs)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PostToolUse")
        return output["additionalContext"]

    def test_claude_paths(self):
        for path in ["content/ko/about.md", str(ROOT / "content/ko/about.md")]:
            with self.subTest(path=path):
                context = self.context({"tool_input": {"file_path": path}})
                self.assertIn("content/en/about.md", context)
                self.assertIn("content/ja/about.md", context)
                self.assertIn("사용자 확인 후", context)

    def test_patch_multiple_files_and_move(self):
        context = self.context({"tool_name": "apply_patch", "tool_input": {
            "command": "\n".join([
                "*** Begin Patch", "*** Add File: content/ko/posts/새 글.md",
                "+new", "*** Update File: content/ko/about.md",
                "*** Move to: content/ko/about-new.md", "@@", "-old", "+new",
                "*** Delete File: content/ko/old.md", "*** End Patch",
            ])}})
        for name in ["posts/새 글.md", "about.md", "about-new.md", "old.md"]:
            self.assertIn("content/en/" + name, context)
            self.assertIn("content/ja/" + name, context)

    def test_patch_absolute_and_dot_paths(self):
        for path in ["./content/ko/about.md", str(ROOT / "content/ko/about.md")]:
            with self.subTest(path=path):
                self.assertIn("content/en/about.md", self.context({
                    "tool_name": "apply_patch", "tool_input": {
                        "command": "*** Update File: " + path}}))

    def test_ignores_other_files_and_patch_body(self):
        for path in ["content/en/about.md", "content/ja/about.md", "assets/a.css"]:
            with self.subTest(path=path):
                self.assertIsNone(self.run_hook({"tool_input": {"file_path": path}}))
        self.assertIsNone(self.run_hook({"tool_name": "apply_patch", "tool_input": {
            "command": "*** Update File: README.md\n+*** Add File: content/ko/fake.md"}}))

    def test_ignores_shell_commands(self):
        self.assertIsNone(self.run_hook({"tool_name": "Bash", "tool_input": {
            "command": "*** Add File: content/ko/fake.md"}}))

    def test_empty_or_invalid_input(self):
        for payload in ["", "invalid", {}, {"tool_input": None}]:
            with self.subTest(payload=payload):
                self.assertIsNone(self.run_hook(payload))

    def test_codex_registered_command_from_subdirectory(self):
        config = json.loads((ROOT / ".codex/hooks.json").read_text())
        group = config["hooks"]["PostToolUse"][0]
        self.assertEqual(group["matcher"], "^apply_patch$")
        context = self.context({"tool_name": "apply_patch", "tool_input": {
            "command": "*** Update File: content/ko/about.md"}},
            command=["bash", "-c", group["hooks"][0]["command"]],
            cwd=ROOT / ".agents")
        self.assertIn("content/en/about.md", context)

    def test_shared_links_and_claude_registration(self):
        for skill in (ROOT / ".agents/skills").iterdir():
            self.assertEqual((ROOT / ".claude/skills" / skill.name).resolve(), skill)
        self.assertEqual((ROOT / ".claude/hooks/i18n-sync-reminder.sh").resolve(), HOOK)
        config = json.loads((ROOT / ".claude/settings.json").read_text())
        command = config["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
        self.assertIn("/.agents/hooks/i18n-sync-reminder.sh", command)


if __name__ == "__main__":
    unittest.main()
