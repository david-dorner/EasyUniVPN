# Changelog

All notable changes to EasyUniVPN are documented here. The version number of
the latest entry must match the `VERSION` file - the release workflow reads
both to build and publish a GitHub release automatically.

## 1.1.2 - 2026-12-02

Support for both kinds of TU Graz one-time code tokens.

- TU Graz now issues SHA-1 tokens with a 30-second period; older tokens use
  SHA-256 with a 60-second period. Both work: pasting the full otpauth://
  link picks up the right settings automatically
- A bare TU Graz secret is now treated as a current (SHA-1, 30-second) token
  instead of the old SHA-256/60-second format, which produced wrong codes
  for newly enrolled tokens
- Entering a new secret no longer inherits the previous token's settings
  from the saved configuration; setup also suggests pasting the full link
  for TU Graz, since a bare secret cannot reveal an older token's settings
- Existing setups keep their saved settings and are unaffected

## 1.1.1 - 2026-07-30

Reliability fix for "Start EasyUniVPN with Windows".

- The autostart task now starts reliably at every logon. Two settings in how
  the task was registered made it silently skip some logons: no start delay
  (the trigger fired before the login session was always fully ready) and an
  AC-power-only restriction schtasks.exe cannot turn off (skipped entirely
  when logging in on battery power on a laptop)
- Existing installs are repaired automatically the next time the installer
  runs (a plain repair install is enough - no need to redo setup); the fix
  preserves whether autostart was on or off

## 1.1.0 - 2026-07-18

TU Graz one-time codes, configurable quick-paste shortcuts, VPN conflict
detection, and sharp tray icons on every display scale.

- TU Graz support: setup can now configure TU Graz one-time codes alongside
  or instead of the University of Graz (TU services need no VPN, so it is
  codes-only)
- University of Graz can also be set up in a codes-only mode without the
  VPN; codes-only setups run without administrator rights and show no UAC
  prompt
- New "Copy OTP" tray menu that copies the current University of Graz (KFU)
  or TU Graz code to the clipboard
- The quick-paste shortcut is now chosen during setup, per university:
  Ctrl+Alt+V, Ctrl+Shift+V, a custom combination, or none - and the two
  universities can never end up sharing a shortcut
- Setup accepts a full otpauth:// link as the TOTP secret and reads the code
  parameters from it (TU Graz codes use SHA-256 and rotate every 60 seconds)
- Another active VPN (NordVPN, Cloudflare WARP, Tailscale, and similar) is
  now detected before connecting or validating credentials, with clear
  instructions instead of a silent hang
- Quick paste no longer loses the previous clipboard contents: the original
  clipboard is copied format by format and restored after the paste
- Setup changes now apply to the running app immediately - new shortcuts,
  an added or removed university, and even a reset take effect without
  restarting (enabling the VPN on a codes-only install restarts the tray
  automatically, with the usual administrator prompt)
- Setup prompts accept plain Enter for the most likely answer (full VPN
  setup, the recommended shortcut)
- Setup no longer offers to start EasyUniVPN when it is already running
- The tray menu now always opens away from the screen edge instead of
  occasionally extending underneath the taskbar
- New tray icons: Lucide shield glyphs (shield-check connected, shield-off
  disconnected) rendered from vector data at the exact size the current
  display scale needs - no more pixelated icon on high-resolution or scaled
  screens
- The tray icon tone now follows the taskbar theme (not the app theme) and
  re-renders immediately when the Windows theme or display scaling changes
- The shortcut chooser offers "Keep the current shortcut" when one is
  already set, so re-running it changes nothing by accident

## 1.0.4 - 2026-07-03

- The installer download is now named EasyUniVPNSetup-\<version\>.exe, so a
  downloaded file identifies its version at a glance
- The installer exe's file properties (FileVersion/ProductVersion) now carry
  the version as well

## 1.0.3 - 2026-07-03

Smarter installer when EasyUniVPN is already installed.

- The installer now detects an existing installation and offers a clear
  choice: continue (update, repair, or downgrade depending on the versions)
  or uninstall EasyUniVPN instead
- Updates keep saved credentials, the VPN profile, and settings; this was
  already the case but is now stated explicitly at every step
- Downgrading warns when the saved settings were written in a newer format
  than the older version understands (tracked via the config_version field)

## 1.0.2 - 2026-07-03

Reliability: one-time codes no longer depend on the system clock being right.

- TOTP codes for VPN sign-in are now generated from the university server's
  own clock (measured from the HTTP Date header during the login flow), so a
  wrong Windows clock can no longer cause "invalid code" failures
- The Ctrl+Alt+V one-time-code paste applies the same correction: the tray
  measures the login server's clock offset in the background and warns in the
  log when the local clock is noticeably off
- With a correctly set clock nothing changes; with no network the paste
  falls back to the local clock as before

## 1.0.1 - 2026-07-03

Bug fixes.

- Fixed the uninstaller hanging forever: its credential-cleanup step ran on a
  hidden console and waited on an invisible "Set up EasyUniVPN now?" prompt
- Quit and Disconnect now also stop VPN sessions the tray did not start
  itself (for example after the tray was restarted while connected)
- Installer and uninstaller process cleanup now kills child processes too, so
  a leftover python.exe can no longer keep runtime files locked
- VPN state monitoring switched from a permanently blocked wait thread to OS
  callback notifications (NotifyUnicastIpAddressChange), with proper
  deregistration when the tray quits

## 1.0.0 - 2026-07-03

First stable release.

- One-click system tray VPN client for the University of Graz (`univpn.uni-graz.at`)
- Fully automatic SAML/uniLOGIN sign-in - no browser window, credentials and
  TOTP are submitted headlessly
- Guided console setup wizard with live credential validation and
  field-specific retry on failure
- Global **Ctrl+Alt+V** hotkey that types the current one-time password into
  any focused input field
- Optional start-with-Windows autostart (elevated Scheduled Task, no extra
  UAC prompt after install)
- Tray notifications on connect/disconnect, dark/light theme aware icons
- Installer with live bootstrap progress, cancel support, clean rollback,
  and a full uninstaller that removes credentials, profile, and autostart task
- TOTP anti-replay handling: connecting immediately after setup transparently
  waits out the used code window instead of failing
