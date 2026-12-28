"""Missing packages: detection, distribution names and the root command."""
import subprocess
import types
import unittest
from unittest.mock import patch

from orbits import dependencies as deps
from orbits.system import Check


def result(code=0, out="", err=""):
    return types.SimpleNamespace(returncode=code, stdout=out, stderr=err)


class DependencyTests(unittest.TestCase):
    def test_only_failed_checks_with_available_packages_are_offered(self):
        checks = [Check("a", "Plymouth", False, package="plymouth"), Check("a", "ClamAV", True, package="clamav"),
                  Check("a", "HEIC", False, level="info", package="heif"), Check("a", "Other", False)]
        with patch.object(deps, "manager", return_value="pacman"), \
                patch.object(deps.subprocess, "run", return_value=result(1, "Repository : extra\nName            : plymouth\n")):
            self.assertEqual(deps.missing(checks), ["plymouth"])
        with patch.object(deps, "manager", return_value=None):
            self.assertEqual(deps.missing(checks), [])

    def test_install_runs_the_package_manager_through_polkit(self):
        with patch.object(deps, "manager", return_value="pacman"), patch.object(deps, "which", side_effect=lambda n: "/usr/bin/" + n), \
                patch.object(deps.subprocess, "run", return_value=result()) as run:
            deps.install(["plymouth"])
        self.assertEqual(run.call_args.args[0], ["/usr/bin/pkexec", "/usr/bin/pacman", "-S", "--needed", "--noconfirm", "--", "plymouth"])
        self.assertIs(run.call_args.kwargs["stdin"], subprocess.DEVNULL)

    def test_unknown_names_and_failures_are_reported(self):
        with patch.object(deps, "manager", return_value="apt"), patch.object(deps.subprocess, "run") as run:
            for names in ([], ["--purge"], ["plymouth", "other"]):
                with self.assertRaises(ValueError):
                    deps.install(names)
            run.assert_not_called()
            run.return_value = result(126)
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                deps.install(["plymouth"])
            run.return_value = result(1, err="working\nerror: not found\n")
            with self.assertRaisesRegex(RuntimeError, "not found"):
                deps.install(["plymouth"])

    def test_administrator_folders_are_searched(self):
        with patch.dict(deps.os.environ, PATH="/nowhere"), patch.object(deps.shutil, "which", return_value=None) as which:
            deps.which("plymouth-set-default-theme")
        self.assertIn("/usr/sbin", which.call_args.kwargs["path"].split(":"))

    def test_every_check_names_a_known_package(self):
        from orbits.system import run_checks
        for check in run_checks():
            if check.package:
                self.assertEqual(set(deps.PACKAGES[check.package]), {"pacman", "apt", "dnf"})


if __name__ == "__main__":
    unittest.main()
