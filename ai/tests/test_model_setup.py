import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "image/model-setup.sh"


@unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "requires bash and jq")
class ModelSetupTests(unittest.TestCase):
    def run_setup(self, *, pull_event, model_visible=True, inference_works=True):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            commands = root / "bin"
            commands.mkdir()
            state = root / "state"
            state.mkdir()
            script = root / "model-setup.sh"
            script.write_text(
                SCRIPT.read_text().replace("/var/lib/aifeow", str(state)).replace("/boot/firmware", str(root))
            )
            mocks = {
                "modprobe": "exit 0\n",
                "systemctl": "exit 0\n",
                "hailortcli": "echo HAILO10H\n",
                "curl": r'''
case "${!#}" in
  */api/tags)
    if [[ -e "$MOCK_PULLED" && "$MOCK_VISIBLE" == yes ]]; then
      printf '%s\n' '{"models":[{"name":"qwen2:1.5b"}]}'
    else
      printf '%s\n' '{"models":[]}'
    fi
    ;;
  */api/pull)
    touch "$MOCK_PULLED"
    printf '%s\n' '{"status":"pulling"}' "$MOCK_EVENT"
    exit 18
    ;;
  */api/chat)
    [[ "$MOCK_INFERENCE" == yes ]] || exit 22
    printf '%s\n' '{"message":{"content":"Ready"}}'
    ;;
esac
''',
            }
            for name, body in mocks.items():
                mock = commands / name
                mock.write_text("#!/usr/bin/env bash\n" + body)
                mock.chmod(0o755)
            environment = os.environ | {
                "PATH": f"{commands}{os.pathsep}{os.environ['PATH']}",
                "AIFEOW_MODEL": "qwen2:1.5b",
                "MOCK_PULLED": str(root / "pulled"),
                "MOCK_EVENT": pull_event,
                "MOCK_VISIBLE": "yes" if model_visible else "no",
                "MOCK_INFERENCE": "yes" if inference_works else "no",
            }
            result = subprocess.run(["bash", str(script)], env=environment, capture_output=True, timeout=10)
            return result.returncode, (state / "model-verified").exists()

    def test_successful_pull_with_short_http_transfer_can_complete(self):
        self.assertEqual(self.run_setup(pull_event='{"status":"success"}'), (0, True))

    def test_incomplete_pull_still_fails(self):
        self.assertEqual(self.run_setup(pull_event='{"status":"verifying sha256 digest"}'), (1, False))

    def test_successful_pull_must_be_listed(self):
        self.assertEqual(self.run_setup(pull_event='{"status":"success"}', model_visible=False), (1, False))

    def test_successful_pull_still_requires_inference(self):
        status, verified = self.run_setup(pull_event='{"status":"success"}', inference_works=False)
        self.assertNotEqual(status, 0)
        self.assertFalse(verified)
