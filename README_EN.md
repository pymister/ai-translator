# ai-translator

> [中文版 / Chinese version](README.md)
>
> Ubuntu desktop translator: select text, press a hotkey you set yourself, and the selected provider translates it into the clipboard with a non-blocking toast.
>
> Ubuntu 桌面翻译助手：选中文字，按自己设置的快捷键，所选服务商翻译后自动放回剪贴板，并以不打断使用的提示显示结果。

| Item | Details |
| --- | --- |
| Version | **1.2.0** |
| Platform | Ubuntu 24.04 (amd64), X11 session (primary); Windows 10/11, macOS 13+ (see "Windows and macOS" below) |
| Language / UI | Python 3.12, CustomTkinter 6.0.0 (modern UI, light / dark) |
| Translation service | Multiple providers (OpenAI-compatible API), DeepSeek by default, model `deepseek-chat` (`https://api.deepseek.com/v1`) |
| Target language | Selectable, English by default; Japanese, Korean, French, German, Spanish, Russian, Portuguese, Italian, Arabic, Chinese Simplified, and more |
| UI language | Chinese / English, follows the system by default |
| Package | `ai-translator_1.2.0_amd64.deb` (about 477 KB, app source + CustomTkinter; the runtime is installed by apt) |
| Repository | <https://github.com/pymister/ai-translator> |

## Features

- **Modern UI**: a CustomTkinter interface with rounded buttons, a modern colour scheme and a card-style layout: the translation result card on top, the history list in the middle, and a status bar at the bottom. The appearance follows the system (light / dark switch automatically), or can be pinned to Light or Dark in Settings → Appearance. Settings is a tabbed dialog: Provider / Hotkey / Language / Appearance. Toasts and errors are rounded cards matching the theme.
- **One-step translation**: select some text and press a hotkey. The app first copies the selection automatically (simulated Copy — Ctrl+C on Linux/Windows, Cmd+C on macOS), then translates it, and the translation goes back to the clipboard. There is no more two-step "copy, then hotkey" flow. If nothing is selected, it falls back to the text already in the clipboard; only when both are empty does it show an error.
- **Non-blocking toast**: after a translation, only a small toast appears. It does not steal focus, is not always-on-top, and does not need to be dismissed — it closes by itself after about 3.5 seconds. You can paste immediately while the toast is visible, and keep typing. The last translation (original + translation) is also kept in the main window's result card, so it can be re-read and copied there.
- **No default hotkey, one hotkey only**: the app has no preset hotkey and uses a single hotkey. On first run it prompts you to set a hotkey, and you can change it in Settings at any time. Set it by typing a combination in the Hotkey tab, or clicking "Record…" and pressing the keys you want. Saving takes effect immediately, no restart needed. A hotkey is one modifier (`ctrl` / `shift` / `alt` / `super`) plus one main key (letter, digit, space, `F1`–`F12`, etc.), joined with `+`. If you enter an invalid combination, the Settings dialog reports an error and does not save; the previous hotkey stays in place. If a combination does nothing when pressed, it is probably taken by an input method or another app — pick a different combination.
- **Single instance**: only one instance can run at a time. A second launch only shows a short "already running" message and exits — it does not open a second main window or register the hotkey again. A crash leaves no stale lock behind.
- **Translation history**: the last 50 translations are kept locally (`history.json`, next to the config file, owner-only), newest first, and are never sent anywhere. The main window lists them in the middle; clicking an entry copies its translation back to the clipboard, and "Clear history" empties the list.
- **Start on login**: a "Start on login" checkbox in Settings, off by default. On Linux it writes `~/.config/autostart/ai-translator.desktop`; on Windows it writes a registry Run key; on macOS it writes a plist under `~/Library/LaunchAgents/`.
- **Source language auto-detection**: the translation prompt no longer assumes the source text is Chinese — the model detects the source language automatically. If the text is already in the target language, it is returned as-is.
- **Translation style**: choose a style in Settings — Concise (default), Formal, Casual — and it is included in the translation prompt. Concise suits everyday chat, Formal suits business and official text, Casual suits everyday conversation.
- **Tray icon**: on Linux a top-bar tray icon (Ayatana AppIndicator, installed automatically by the .deb); on Windows/macOS a pystray tray icon (installed by the Windows/macOS build scripts). The tray menu has Show main window, Settings, and Quit. Closing the main window minimises to the tray when a tray icon is active, and quits when there is none.
- **Provider selection**: choose a provider from a dropdown in Settings and the API base URL and default model are filled in automatically; choose "Custom" to enter your own base URL and model. Supported: DeepSeek, OpenAI, Qwen, Moonshot Kimi, Zhipu GLM, Google Gemini.
- **Target language**: choose the target language from a dropdown in Settings, English by default; Japanese, Korean, French, German, Spanish, Russian, Portuguese, Italian, Arabic, Chinese Simplified, and more are supported. The translation prompt is generated for the selected language.
- **UI language**: choose the UI language in Settings. The default is "Auto (follow system)" (Chinese on Chinese systems, English otherwise); you can also pick Chinese or English explicitly, and the main window re-renders immediately on save, no restart needed.
- **Main window**: the main window has "Translate now", "Settings…" and "Quit" buttons, the result card and the history list. No tray icon is required to use it.
- **CLI mode**: `ai-translator --translate-once` translates the clipboard once and exits, without any GUI, and can be bound to a GNOME custom shortcut as a fallback. Note: CLI mode only translates what is already in the clipboard; it does not auto-copy a selection.
- **Lightweight install**: the Ubuntu package contains only the app's source code plus CustomTkinter (about 477 KB) — no Python, no Qt, no virtual environment. The runtime (system Python 3, Tkinter, `pynput`, `pyperclip`, clipboard tools, tray library) is installed automatically by apt at install time.

## Quick start

### Install from the .deb (recommended, Ubuntu 24.04)

```bash
sudo apt install ./ai-translator_1.2.0_amd64.deb
# Or:
sudo dpkg -i ai-translator_1.2.0_amd64.deb && sudo apt -f install
```

apt downloads the runtime dependencies during installation (network access is needed the first time). Installing does not start the app and does not write any API key.

After installing, find "ai-translator" in the application menu, or run in a terminal:

```bash
ai-translator
```

### First run: finish setup

On first run, Settings opens. All three items are required:

1. **Choose a provider**: DeepSeek by default; switching providers auto-fills the API base URL and default model.
2. **Enter your API key**: get a key from the provider's website (for DeepSeek, create one under **API Keys** at <https://platform.deepseek.com>, and top up a small amount if needed).
3. **Set a hotkey**: in Settings → Hotkey, type a combination or click "Record…" and press the keys you want. The app has no preset hotkey — you must set one yourself.

Where the key is stored, and in what order it is used:

| Method | Notes |
| --- | --- |
| Environment variable `DEEPSEEK_API_KEY` | Only applies to DeepSeek; highest priority; never written to disk |
| Config file | Saved from Settings; owner-only (mode `600`); Linux: `~/.config/ai-translator/config.json`; Windows: `%APPDATA%\ai-translator\config.json`; macOS: `~/Library/Application Support/ai-translator/config.json` |

The key is never written into the code and never shipped with the app. When you switch to another provider, enter that provider's own key in Settings (`DEEPSEEK_API_KEY` is not used for other providers).

## Usage

1. Keep the app running (the main window can be minimised to the tray; do not close it).
2. Select some text, e.g. "你好，明天几点开会？" — **do not press the copy key first**.
3. Press the hotkey you set.
4. A small toast appears at the bottom-right with the translation; the translation is already in the clipboard, and the main window's result card also shows the original and the translation.
5. Press paste in your chat window. You do not need to dismiss the toast first.

The "Translate now" button in the main window works the same way as a hotkey (it also auto-copies the selection first). Translations appear in the history list in the middle of the main window; clicking one copies its translation to the clipboard again.

## Hotkeys

| Hotkey | Default | Notes |
| --- | --- | --- |
| Hotkey | (none — you must set it) | Required; pressing it translates the selection |

To change it: main window → "Settings…" → Hotkey → edit the field directly, or click "Record…" and press the combination you want → Save. The change takes effect immediately, no restart needed.

Notes:

- A hotkey is a modifier (`ctrl` / `shift` / `alt` / `super`) plus one main key (letter, digit, space, `F1`–`F12`, etc.), joined with `+`.
- If you enter an invalid combination, the Settings dialog reports an error and does not save; the previous hotkey stays in place.
- If a combination does nothing when pressed, it is probably taken by an input method or another app — pick a different combination.

## Providers

| Provider | Base URL | Default model | Get a key |
| --- | --- | --- | --- |
| DeepSeek (default) | `https://api.deepseek.com/v1` | `deepseek-chat` | <https://platform.deepseek.com> |
| OpenAI | `https://api.openai.com` | `gpt-4o-mini` | <https://platform.openai.com/api-keys> |
| Qwen | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-turbo` | Alibaba Cloud Model Studio console |
| Moonshot Kimi | `https://api.moonshot.cn/v1` | `kimi-k3` | <https://platform.moonshot.cn/> |
| Zhipu GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` | <https://open.bigmodel.cn/> |
| Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-2.0-flash` | <https://aistudio.google.com/apikey> |
| Custom | Enter your own | Enter your own | — |

Notes:

- All providers use the OpenAI-compatible chat-completions API; choosing a provider only changes the base URL, the default model, and which key is used — the translation flow stays the same.
- Moonshot's default model is `kimi-k3`: the `moonshot-v1-*` models were retired on 2026-08-31, so `moonshot-v1-8k` no longer works; the model field can still be edited.
- The model field is always editable, e.g. to use another model from the same provider.

## Target language, translation style, and UI language

| Setting | Where | Default | Notes |
| --- | --- | --- | --- |
| Target language | Settings → Language → Target language | English | The language to translate into; English, Japanese, Korean, French, German, Spanish, Russian, Portuguese, Italian, Arabic, Chinese Simplified |
| Translation style | Settings → Provider → Translation style | Concise | Concise (default), Formal, Casual; included in the translation prompt |
| UI language | Settings → Language → UI language | Auto (follow system) | "Auto" picks the language from the system locale on every launch (Chinese on Chinese systems, English otherwise); you can also pick Chinese or English explicitly, and it applies immediately on save, no restart needed |
| Appearance | Settings → Appearance | Follow system | Follows the system's light/dark setting; you can also pin Light or Dark, applied immediately on save |

The source language needs no setting: the model detects it automatically. If the text is already in the target language, it is returned as-is.

## History and start on login

| Feature | Notes |
| --- | --- |
| Translation history | Last 50 entries, newest first, stored locally in `history.json` (next to the config file, mode `600`), never sent anywhere; click an entry to copy its translation, "Clear history" empties the list |
| Start on login | Settings → Appearance → Start on login, off by default; Linux: `~/.config/autostart/ai-translator.desktop`; Windows: registry `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`; macOS: `~/Library/LaunchAgents/com.ai-translator.plist` |

## Configuration

Config file (mode `600`, owner-only): Linux `~/.config/ai-translator/config.json`, Windows `%APPDATA%\ai-translator\config.json`, macOS `~/Library/Application Support/ai-translator/config.json`.

| Key | Default | Notes |
| --- | --- | --- |
| `provider` | `deepseek` | Provider ID (`deepseek` / `openai` / `qwen` / `moonshot` / `zhipu` / `gemini` / `custom`) |
| `api_key` | (empty) | API key for the selected provider; the `DEEPSEEK_API_KEY` environment variable only takes precedence for DeepSeek |
| `model` | `deepseek-chat` | Translation model (auto-filled when a provider is chosen; editable) |
| `base_url` | `https://api.deepseek.com/v1` | Provider API base URL (auto-filled when a provider is chosen; enter your own for Custom) |
| `target_language` | `English` | Target language |
| `translation_style` | `concise` | Translation style (`concise` / `formal` / `casual`) |
| `ui_language` | `auto` | UI language (`auto` / `zh` / `en`) |
| `appearance_mode` | `system` | Appearance (`system` / `light` / `dark`) |
| `autostart` | `false` | Start on login |
| `hotkey` | (empty) | Hotkey; no default — empty means "not set" |

## Screenshots

No screenshots yet. This section will be filled with real screenshots later; no placeholder images are used.

## Windows and macOS

Linux (Ubuntu 24.04 .deb) is the primary install path; Windows and macOS are supported alongside it in the same version and are built automatically by GitHub Actions: repo -> Actions -> "Build Windows and macOS" -> Run workflow (or automatically when a `v*` tag is pushed). After a run, download `ai-translator-windows` (the exe) and `ai-translator-macos` (a zip of the .app) from that run's Artifacts. You can also build them locally on the target OS (see below).

### Windows 10/11

- Build (on a Windows machine): `build-windows.ps1` (or double-click `build-windows.bat`); needs Python 3.12. Output: `dist\ai-translator.exe` (one file, run it directly, no installer).
- Run: double-click `ai-translator.exe`. On first run Settings opens, as on Linux: choose a provider, enter your API key, and set one hotkey.
- Auto-copy uses Ctrl+C; the hotkey, provider, target language and style are set the same way as on Linux.
- Start on login: Settings → Appearance → Start on login, written to the registry Run key.
- Tray icon: pystray tray icon (installed by the build script), with Show main window, Settings, and Quit; closing the main window minimises to the tray.
- Note: an unsigned exe may trigger a Windows SmartScreen warning on first run; confirm to run it.

### macOS 13+

- Build (on a Mac): `./build-macos.sh`; needs Python 3.12. Output: `dist/ai-translator.app`; drag it to `/Applications` to install. Build on the same chip type (Apple Silicon / Intel) as the target machine.
- Run: open `ai-translator.app`. On first run Settings opens, as on Linux: choose a provider, enter your API key, and set one hotkey.
- Auto-copy uses Cmd+C; the hotkey, provider, target language and style are set the same way as on Linux.
- Start on login: Settings → Appearance → Start on login, written to `~/Library/LaunchAgents/com.ai-translator.plist`.
- Tray icon: pystray tray icon (installed by the build script), with Show main window, Settings, and Quit; closing the main window minimises to the tray.
- Note: an unsigned .app is blocked by Gatekeeper on first launch on another Mac ("cannot be opened because the developer cannot be verified") — right-click the app and choose Open, or sign and notarise it with an Apple Developer ID before distributing. Also grant the app Accessibility permission (System Settings → Privacy & Security → Accessibility), or the global hotkey and simulated Cmd+C will not work; grant Input Monitoring too if macOS asks.

### Per-OS differences

| Item | Ubuntu 24.04 | Windows 10/11 | macOS 13+ |
| --- | --- | --- | --- |
| Install | `.deb` (`sudo apt install ./ai-translator_1.2.0_amd64.deb`) | One-file exe (`build-windows.ps1`) | `.app` (`build-macos.sh`, drag to `/Applications`) |
| Auto-copy | Ctrl+C | Ctrl+C | Cmd+C |
| Start-on-login location | `~/.config/autostart/ai-translator.desktop` | Registry Run key | `~/Library/LaunchAgents/com.ai-translator.plist` |
| Tray | Ayatana AppIndicator (top bar) | pystray | pystray |
| Config file location | `~/.config/ai-translator/config.json` | `%APPDATA%\ai-translator\config.json` | `~/Library/Application Support/ai-translator/config.json` |
| Tested here | Yes — headless tests in the Linux VM (see "Development") | Built by GitHub Actions + unit tests + `--translate-once` check; real hotkey, tray, etc. still need verification on a real Windows machine | Built by GitHub Actions + unit tests + `--translate-once` check; real hotkey, tray, Gatekeeper, etc. still need verification on a real Mac |

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| No text selected to translate | Select some text first, then press a hotkey. If you did select text and still get this, the current app may not support simulated Copy — press the copy key yourself first, then press the hotkey (the clipboard content is used as a fallback) |
| No API key set | Choose a provider in Settings and enter its key; the `DEEPSEEK_API_KEY` environment variable only applies to DeepSeek |
| No hotkey set | Set a hotkey in Settings |
| API error 401 | Wrong key, no balance, or a key that belongs to a different provider (keys are not interchangeable between providers); check the provider's console |
| API error 429 | Rate limited; wait a moment and press the hotkey again |
| Hotkey does nothing | Make sure the app is running; make sure you are in an X11 session (choose "Ubuntu on Xorg" at the login screen for the most reliable result); the combination may be taken by an input method or another app — change it in Settings; on macOS, make sure Accessibility permission is granted |
| Hotkeys restricted on Wayland | Wayland restricts global hotkeys; use GNOME Settings → Keyboard → Custom Shortcuts and bind `ai-translator --translate-once` instead (note: that mode only translates the clipboard content, it does not auto-copy a selection and shows no toast) |
| Second launch only says "already running" | Only one instance can run at a time; this is the single-instance protection, not a fault — the running instance is still working; use the tray icon or the application menu to show its main window |
| `No module named 'tkinter'` on startup | Install `sudo apt install -y python3-tk` (installed automatically by the .deb) |
| `No module named 'pynput'` on startup | Install `sudo apt install -y python3-pynput` (installed automatically by the .deb) |
| No tray icon visible | Linux: make sure the top bar supports AppIndicator (Ubuntu ships it by default); when the tray library is missing the app still works normally, except closing the main window quits the app |
| Wrong UI language | Settings → Language → UI language: "Auto" follows the system locale; pick Chinese or English explicitly to pin one language |

## Development

### Run from source

```bash
sudo apt install -y python3 python3-tk python3-pynput python3-pyperclip python3-gi gir1.2-ayatanaappindicator3-0.1 xclip xsel wl-clipboard
python3 main.py
```

For a virtual environment, `requirements.txt` lists the pip dependencies (`pynput`, `pyperclip`, `customtkinter`, and more); Tkinter is part of the Python standard library and is installed via apt as `python3-tk`. CustomTkinter needs no separate install: the repo already vendors it in `vendor/` (see "Third-party components").

### Tests

```bash
python3 -m py_compile main.py src/ai_translator/*.py tests/*.py
python3 -m unittest discover -s tests -v
```

Tests use mocked provider calls and need no real key. CustomTkinter UI tests need a display; they are skipped automatically without one, and run in full with:

```bash
xvfb-run python3 -m unittest discover -s tests -v
```

Smoke test (needs no real key or network):

```bash
xvfb-run python3 main.py --smoke-test
```

### Build the .deb

```bash
./build-deb.sh
```

The script runs a syntax check and the unit tests first, then builds `ai-translator_1.2.0_amd64.deb` (about 477 KB, about 2.5 MB installed).

### Build for Windows / macOS

Windows (on a Windows machine): `build-windows.ps1` or `build-windows.bat`, output `dist\ai-translator.exe`. macOS (on a Mac): `./build-macos.sh`, output `dist/ai-translator.app` (zip it with `ditto` for distribution). Or skip local builds: the GitHub Actions workflow (`.github/workflows/build.yml`) runs both scripts on windows-latest / macos-latest, runs the unit tests and a `--translate-once` check, then uploads the artifacts.

## Third-party components

The UI uses CustomTkinter, which is not in the Ubuntu 24.04 apt archive, so it is bundled with the package (`vendor/`, installed under `/usr/share/ai-translator/vendor/`, licences under `/usr/share/doc/ai-translator/licenses/`):

| Component | Version | Licence |
| --- | --- | --- |
| customtkinter | 6.0.0 | MIT (Copyright (c) 2023 Tom Schimansky) |
| darkdetect (CustomTkinter dependency, detects the system light/dark setting) | 0.8.0 | BSD-3-Clause |
| packaging (CustomTkinter dependency) | 26.4 | Apache-2.0 or BSD-2-Clause |

## Project structure

```text
main.py                     # Entry point: GUI / --translate-once / --smoke-test
build-deb.sh                # Builds ai-translator_1.2.0_amd64.deb
build-windows.ps1 / .bat    # Build ai-translator.exe on Windows (PyInstaller)
build-macos.sh              # Build ai-translator.app on a Mac (PyInstaller)
.github/workflows/build.yml # GitHub Actions: build on windows-latest / macos-latest and upload artifacts
README.md                   # Chinese documentation
README_EN.md                # English documentation (same content as README.md)
requirements.txt            # pip dependencies for developers (pynput, pyperclip, customtkinter, and more)
vendor/                     # Bundled CustomTkinter 6.0.0 + darkdetect + packaging (with licences)
packaging/
  control                   # .deb metadata and Depends (Ubuntu 24.04 package names)
  postinst / prerm          # Fix permissions and refresh menu caches on install / uninstall
  ai-translator.desktop     # Application menu entry
  ai-translator.svg         # Icon
  ai-translator.sh          # /usr/bin/ai-translator launcher
src/ai_translator/
  app.py                    # CustomTkinter main window, hotkey listener, translation thread, toast, history, tray
  popup.py                  # Non-blocking toast, tabbed Settings dialog, first-run key dialog
  translator.py             # OpenAI-compatible API calls (auto-detects source language; prompt for target language and style)
  providers.py              # Provider list (base URLs, default models) and target language list
  i18n.py                   # UI language (Chinese / English / follow system)
  config.py                 # Config: provider, target language, style, appearance, hotkey, key (600)
  clipboard.py              # Auto-copy of the selection, Tk clipboard first, pyperclip / xclip / wl-clipboard / pbcopy fallback
  hotkey.py                 # Single hotkey (no default), changeable in Settings (pynput)
  history.py                # Translation history (local history.json, max 50 entries)
  autostart.py              # Start on login (Linux .desktop / Windows registry / macOS plist)
  single_instance.py        # Single instance (localhost socket lock, no stale lock after a crash)
  tray.py                   # Tray icon (Linux Ayatana AppIndicator / Windows and macOS pystray)
  cli.py                    # --translate-once, no GUI (reads the clipboard only)
tests/
  test_translator.py        # Translation, providers, target language, style, clipboard, auto-copy, hotkeys, config, UI language, history, autostart, single instance, tray, CustomTkinter toast
```

## Changelog

### v1.2.0

Built on v1.1.0 with the following changes:

- **No default hotkey, one hotkey only**: the two hotkey slots are gone, leaving a single hotkey with no default; first run requires you to set one yourself. An old config file's second-hotkey entry is ignored on load and dropped on save.
- **Single instance**: only one instance can run at a time; a second launch only shows a short "already running" message and exits, without opening a second main window; a crash leaves no stale lock.
- **CustomTkinter modern UI**: rounded buttons, a modern colour scheme, and a card-style layout (result card on top, history list in the middle, status bar at the bottom); the appearance follows the system's light/dark setting and can be pinned to Light or Dark in Settings → Appearance; Settings is now a tabbed dialog (Provider / Hotkey / Language / Appearance); toasts and errors are rounded cards matching the theme. CustomTkinter 6.0.0 (MIT) is bundled with the package — see "Third-party components".
- **Translation history**: the last 50 translations are kept locally and never sent anywhere; the main window lists them in the middle, clicking one copies its translation, and "Clear history" empties the list.
- **Start on login**: Settings → Appearance → Start on login, off by default; each OS uses its own autostart mechanism.
- **Source language auto-detection**: the prompt no longer assumes Chinese source text; text already in the target language is returned as-is.
- **Translation style**: Concise (default), Formal, Casual, included in the translation prompt.
- **Tray icon**: Ayatana AppIndicator on Linux, pystray on Windows/macOS; the menu has Show main window, Settings, and Quit; closing the main window minimises to the tray when a tray icon is active, and quits when there is none.
- **Windows and macOS support**: the code is organised per OS (auto-copy key, clipboard, single-instance lock, autostart, tray), with new Windows/macOS build scripts; both packages are built by the GitHub Actions workflow (`.github/workflows/build.yml`) on windows-latest / macos-latest, which runs the unit tests and a `--translate-once` check before uploading the artifacts (see "Windows and macOS").

### v1.1.0

Built on v1.0 with only the following five changes:

- **No default hotkeys**: the defaults are gone. First run requires a hotkey; an empty value means "not set" and no longer silently falls back to a default. A valid hotkey already stored in an old config file is kept.
- **One-step translation**: pressing a hotkey (or "Translate now") first auto-copies the current selection (simulated Copy key, read back after about 200 ms), so the two-step flow is gone; when nothing is selected, the clipboard content is used instead.
- **Non-blocking toast**: the modal always-on-top popup that had to be dismissed is replaced by a small toast at the bottom-right: it does not steal focus, is not always-on-top, and closes by itself after about 3.5 seconds, so you can paste immediately; the last translation is also kept in the main window.
- **Provider selection**: a dropdown in Settings (DeepSeek by default; also OpenAI, Qwen, Moonshot Kimi, Zhipu GLM, Google Gemini, Custom) auto-fills the base URL and default model, and the model field stays editable; the `DEEPSEEK_API_KEY` environment variable only applies to DeepSeek.
- **Target language and UI language**: a target-language dropdown (English by default; Japanese, Korean, French, German, Spanish, Russian, Portuguese, Italian, Arabic, Chinese Simplified, and more); a UI language setting with Chinese / English / Auto (follow system), Auto being the default that follows the system locale on every launch.

### v1.0.0 — first stable release

- Tkinter UI; the runtime is installed by apt on Ubuntu 24.04 and the package is only about 18 KB.
- Hotkeys changeable or recordable in Settings, applied immediately on save.
- A popup showed the original and the translation after each translation, noting it was copied to the clipboard, and closed automatically after 8 seconds; failures were also shown in a popup.
- Included the 0.3.2 fix: in 0.3.1 the translation thread crashed because `app.py` used `translate` and `TranslatorError` without importing them (`NameError`); 0.3.2 added the missing import and regression tests.

## Licence

Licence not yet decided (License: to be added).
