"""Distribution packages behind Orbits features, and installing the missing ones through polkit."""
import os
import shutil
import subprocess

# Feature -> package names for each package manager. Only these fixed names ever reach the root command.
PACKAGES = {
    "bubblewrap": {"pacman": ["bubblewrap"], "apt": ["bubblewrap"], "dnf": ["bubblewrap"]},
    "fontconfig": {"pacman": ["fontconfig"], "apt": ["fontconfig"], "dnf": ["fontconfig"]},
    "plymouth": {"pacman": ["plymouth"], "apt": ["plymouth", "plymouth-themes"], "dnf": ["plymouth", "plymouth-scripts"]},
    "glib-tools": {"pacman": ["glib2-devel"], "apt": ["libglib2.0-dev-bin"], "dnf": ["glib2-devel"]},
    "dconf": {"pacman": ["dconf"], "apt": ["dconf-cli"], "dnf": ["dconf"]},
    "xfconf": {"pacman": ["xfconf"], "apt": ["xfconf"], "dnf": ["xfconf"]},
    "clamav": {"pacman": ["clamav"], "apt": ["clamav", "clamav-freshclam"], "dnf": ["clamav", "clamav-freshclam"]},
    "minisign": {"pacman": ["minisign"], "apt": ["minisign"], "dnf": ["minisign"]},
    "heif": {"pacman": ["python-pillow-heif"], "apt": ["python3-pillow-heif"], "dnf": ["python3-pillow-heif"]},
}
COMMANDS = {
    "pacman": ["pacman", "-S", "--needed", "--noconfirm", "--"],
    "apt": ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", "--"],
    "dnf": ["dnf", "install", "-y"],
}


def which(program):
    """Find a program, including administrator tools: Debian keeps /usr/sbin out of a user's PATH."""
    path = os.pathsep.join([os.environ.get("PATH", os.defpath), "/usr/local/sbin", "/usr/sbin", "/sbin", "/usr/bin"])
    return shutil.which(program, path=path)


def manager():
    """The package manager Orbits can use here, or None (immutable or unknown systems, or no polkit)."""
    from orbits.system import usr_read_only
    if usr_read_only() or not which("pkexec"):
        return None
    for name, program in (("pacman", "pacman"), ("apt", "apt-get"), ("dnf", "dnf")):
        if which(program):
            return name
    return None


def available(names, tool):
    """The packages the configured repositories offer; one unknown name would fail the whole installation."""
    command = {"pacman": ["pacman", "-Si", "--"], "apt": ["apt-cache", "show", "--no-all-versions", "--"],
               "dnf": ["dnf", "-q", "repoquery", "--queryformat", "Name: %{name}\\n"]}[tool]
    try:
        output = subprocess.run([which(command[0]) or command[0], *command[1:], *names], capture_output=True, text=True,
                                timeout=60, env={**os.environ, "LC_ALL": "C"}).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    found = {line.partition(":")[2].strip() for line in output.splitlines()
             if line.partition(":")[0].strip() in ("Name", "Package")}
    return [name for name in names if name in found]


def missing(checks):
    """Packages that would satisfy the failed checks on this distribution."""
    tool = manager()
    if not tool:
        return []
    names = [name for check in checks if not check.ok and check.package for name in PACKAGES[check.package][tool]]
    names = list(dict.fromkeys(names))
    return available(names, tool) if names else []


def install(names):
    """Install packages after a polkit password prompt. Blocks; run it in a worker."""
    tool = manager()
    if not tool:
        raise RuntimeError("Orbits cannot install packages on this system")
    allowed = {name for entry in PACKAGES.values() for name in entry[tool]}
    if not names or not set(names) <= allowed:
        raise ValueError("Unknown package")
    command = COMMANDS[tool]
    result = subprocess.run([which("pkexec"), which(command[0]) or command[0], *command[1:], *names],
                            capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if result.returncode in (126, 127):
        raise RuntimeError("Authentication was cancelled")
    if result.returncode:
        lines = [line for line in (result.stderr or result.stdout).splitlines() if line.strip()]
        raise RuntimeError(lines[-1] if lines else f"The package manager failed ({result.returncode})")
