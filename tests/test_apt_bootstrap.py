from pathlib import Path
import shutil
import subprocess
import unittest


HELPER = Path(__file__).resolve().parents[1] / "scripts" / "prepper-apt.sh"


@unittest.skipUnless(shutil.which("bash"), "requires Bash")
class AptBootstrapTests(unittest.TestCase):
    def run_install(self, scenario: str):
        return subprocess.run(
            [
                "bash", "-ec", """
                source "$1"
                scenario=$2
                clock=no
                installs=0
                timedatectl() {
                    case $1 in
                        show) printf '%s\n' "$clock" ;;
                        set-ntp)
                            printf 'ntp-enabled\n'
                            [[ $scenario == sync || $scenario == retry_download ]]
                            ;;
                    esac
                }
                sleep() {
                    printf 'waited-%s\n' "$1"
                    if [[ $scenario == sync || $scenario == retry_download ]]; then
                        clock=yes
                    fi
                }
                apt-get() {
                    printf 'apt %s\n' "$*"
                    if [[ $* == *update ]]; then
                        [[ " $* " == *" --error-on=any "* ]] || return 99
                        [[ $scenario != invalid_time ]]
                    elif [[ $scenario == retry_download ]]; then
                        (( installs += 1 ))
                        (( installs > 1 ))
                    fi
                }
                prepper_apt_install nginx
                """,
                "test-apt-bootstrap", str(HELPER), scenario,
            ],
            capture_output=True, text=True,
        )

    def test_waits_for_network_time_before_installing(self):
        result = self.run_install("sync")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(result.stdout.index("waited-5"), result.stdout.index("apt "))
        self.assertIn("Clock synchronized", result.stdout)

    def test_never_installs_from_stale_indexes_when_update_fails(self):
        result = self.run_install("invalid_time")
        self.assertEqual(result.returncode, 100)
        self.assertEqual(result.stdout.count("--error-on=any update"), 2)
        self.assertNotIn("install -y", result.stdout)
        self.assertIn("system clock", result.stderr)

    def test_uses_verified_indexes_when_rtc_is_correct_but_ntp_is_unavailable(self):
        result = self.run_install("valid_rtc")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Network time is unavailable", result.stdout)
        self.assertIn("--error-on=any update", result.stdout)

    def test_a_download_failure_triggers_a_new_package_index_refresh(self):
        result = self.run_install("retry_download")
        self.assertEqual(result.returncode, 0, result.stderr)
        actions = [line.rsplit(" ", 1)[-1] for line in result.stdout.splitlines()
                   if line.startswith("apt ")]
        self.assertEqual(actions, ["update", "nginx", "update", "nginx"])
