"""Windows autostart via Task Scheduler.

A Scheduled Task (not a registry Run key) is used because it supports an
explicit enabled/disabled state and can be registered to run with elevated
("highest available") privileges. The task is created - disabled - the first
time the app is installed, while the installer still holds admin rights, so
toggling it on/off later never needs its own UAC prompt. The task's action
invokes EasyUniVPNLauncher.exe with --autostart-only, which silently exits if
no profile has been set up yet, so an enabled-but-unconfigured install does
not pop up a setup console at every logon.

Task creation goes through Register-ScheduledTask (PowerShell) rather than
the flat schtasks.exe command line. schtasks.exe cannot express two settings
that turned out to matter a lot for a logon-triggered task:
  - A start delay. With none, the trigger fires the instant the logon
    session starts, before the interactive/elevated token and the user
    profile are reliably ready - a well-known source of a logon task
    silently no-op'ing on some boots but not others.
  - Clearing "Start the task only if the computer is on AC power". schtasks
    always creates tasks AC-only; on a laptop that logged in on battery, the
    task is skipped entirely with no error, which alone reproduces
    "sometimes it starts, sometimes it doesn't" for anyone not always
    plugged in at logon.
"""

from __future__ import annotations

import subprocess

from common.constants import APP_NAME
from common.launch import launcher_invocation_args
from common.logger import get_logger

logger = get_logger("startup")

_TASK_NAME = APP_NAME

# Give the logon session (token, profile, explorer) time to settle before the
# task fires - see the module docstring.
_LOGON_DELAY = "PT20S"


def _launch_command() -> tuple[str, str]:
    """(executable, arguments) for the task action - Register-ScheduledTask
    wants them split, unlike schtasks.exe's single command-line string."""
    args = launcher_invocation_args("--autostart-only")
    return args[0], subprocess.list2cmdline(args[1:])


def _run_schtasks(args: list[str]) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(
            ["schtasks.exe", *args],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.error("Could not run schtasks.exe: %s", exc)
        return None


def _run_powershell(script: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.error("Could not run powershell.exe: %s", exc)
        return None


def _task_exists() -> bool:
    result = _run_schtasks(["/Query", "/TN", _TASK_NAME])
    return result is not None and result.returncode == 0


def _create_task(enabled: bool) -> bool:
    exe, arguments = _launch_command()
    # Single-quoted PowerShell strings, with embedded single quotes doubled -
    # exe/arguments are our own install-path-derived strings, never user input.
    def q(s: str) -> str:
        return "'" + s.replace("'", "''") + "'"

    script = f"""
$ErrorActionPreference = 'Stop'
$action  = New-ScheduledTaskAction -Execute {q(exe)} -Argument {q(arguments)}
$trigger = New-ScheduledTaskTrigger -AtLogOn
$trigger.Delay = '{_LOGON_DELAY}'
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\\$env:USERNAME" `
    -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName {q(_TASK_NAME)} -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings -Force | Out-Null
"""
    result = _run_powershell(script)
    if result is None or result.returncode != 0:
        logger.error("Failed to create autostart task: %s", (result.stderr.strip() if result else "no response"))
        return False
    if not enabled:
        _run_schtasks(["/Change", "/TN", _TASK_NAME, "/DISABLE"])
    return True


def _task_needs_repair() -> bool:
    """True when an existing task predates the delay/battery-setting fix.

    Re-registering (Register-ScheduledTask -Force) preserves the task's
    current enabled/disabled state, so this is safe to run unconditionally.
    """
    result = _run_schtasks(["/Query", "/TN", _TASK_NAME, "/XML"])
    if result is None or result.returncode != 0:
        return False
    xml = result.stdout
    return "<Delay>" not in xml or "<DisallowStartIfOnBatteries>true<" in xml


def ensure_task_registered() -> None:
    """Create the autostart task, disabled, if it doesn't exist yet, or repair
    it in place if it predates the delay/battery-setting fix (see module
    docstring). Run at every bootstrap (install and repair), not just once,
    so upgrading an existing install fixes an already-registered task too.
    """
    if not _task_exists():
        if _create_task(enabled=False):
            logger.verbose("Autostart task registered (disabled) as %r", _TASK_NAME)
        return
    if _task_needs_repair():
        was_enabled = is_startup_enabled()
        if _create_task(enabled=was_enabled):
            logger.verbose("Autostart task re-registered with reliability fixes (enabled=%s)", was_enabled)


def enable_startup() -> bool:
    if not _task_exists() and not _create_task(enabled=True):
        return False
    result = _run_schtasks(["/Change", "/TN", _TASK_NAME, "/ENABLE"])
    if result is None or result.returncode != 0:
        logger.error("Failed to enable autostart: %s", (result.stderr.strip() if result else "no response"))
        return False
    logger.verbose("Autostart task enabled (%s)", _TASK_NAME)
    return True


def disable_startup() -> bool:
    if not _task_exists():
        return True
    result = _run_schtasks(["/Change", "/TN", _TASK_NAME, "/DISABLE"])
    if result is None or result.returncode != 0:
        logger.error("Failed to disable autostart: %s", (result.stderr.strip() if result else "no response"))
        return False
    logger.verbose("Autostart task disabled (%s)", _TASK_NAME)
    return True


def remove_startup_task() -> None:
    """Fully delete the autostart task - used by reset/uninstall so no trace is left behind."""
    if _task_exists():
        _run_schtasks(["/Delete", "/TN", _TASK_NAME, "/F"])
        logger.verbose("Autostart task removed (%s)", _TASK_NAME)


def is_startup_enabled() -> bool:
    result = _run_schtasks(["/Query", "/TN", _TASK_NAME, "/FO", "LIST", "/V"])
    if result is None or result.returncode != 0:
        return False
    for line in result.stdout.splitlines():
        if line.strip().lower().startswith("scheduled task state:"):
            return "enabled" in line.lower()
    return False
