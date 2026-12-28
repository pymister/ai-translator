# ai-translator

> [English version / 英文版](README_EN.md)
>
> Ubuntu 桌面翻译助手：选中文字，按自己设置的快捷键，所选服务商翻译后自动放回剪贴板，并以不打断使用的提示显示结果。
>
> Ubuntu desktop translator: select text, press a hotkey you set yourself, and the selected provider translates it into the clipboard with a non-blocking toast.

| 项目 | 内容 |
| --- | --- |
| 版本 | **1.2.0** |
| 平台 | Ubuntu 24.04（amd64），X11 会话（主推）；Windows 10/11、macOS 13+（见下文“Windows 与 macOS”） |
| 语言 / 界面 | Python 3.12，CustomTkinter 6.0.0（现代界面，浅色 / 深色） |
| 翻译服务 | 多服务商（OpenAI 兼容接口），默认 DeepSeek，模型 `deepseek-chat`（`https://api.deepseek.com/v1`） |
| 目标语言 | 可选，默认英语；支持日语、韩语、法语、德语、西班牙语、俄语、葡萄牙语、意大利语、阿拉伯语、简体中文等 |
| 界面语言 | 中文 / English，默认跟随系统 |
| 安装包 | `ai-translator_1.2.0_amd64.deb`（约 477 KB，含程序源码与 CustomTkinter；运行环境由 apt 安装） |
| 仓库 | <https://github.com/pymister/ai-translator> |

## 功能

- **现代界面**：CustomTkinter 界面，圆角按钮、现代配色、卡片式布局：顶部是翻译结果卡片，中间是翻译记录列表，底部是状态栏。外观模式跟随系统（浅色 / 深色自动切换），也可在设置 → 外观里固定浅色或深色。设置是分栏对话框：服务商 / 快捷键 / 语言 / 外观。提示与报错也是与主题一致的圆角卡片。
- **一步翻译**：选中一段文字后按快捷键，软件先自动复制选中的文字（模拟复制键，Linux / Windows 上是 Ctrl+C，macOS 上是 Cmd+C），再翻译，译文自动放回剪贴板。不用再先按复制键、再按快捷键，分两步走。如果没有选中文字，会改用剪贴板里已有的内容；两者都没有才会提示。
- **不打断的提示**：翻译完成后只显示一个小提示（toast），不抢焦点、不置顶、不用手动关闭，约 3.5 秒后自动消失。提示出现的同时就可以直接粘贴，继续打字不受影响。上次翻译的原文与译文会保留在主窗口的结果卡片里，随时可以再看、再复制。
- **无默认快捷键，只有一个快捷键**：软件没有预设快捷键，只用一个快捷键。首次运行会提示你设置快捷键，设置里随时可以改。设置方法：在快捷键框里直接输入组合键，或点“录制…”后按下想要的组合键。保存后立即生效，无需重启。快捷键格式为一个修饰键（`ctrl` / `shift` / `alt` / `super`）加一个主键（字母、数字、空格、`F1`–`F12` 等），用 `+` 连接。输入无效的组合键时，设置对话框会报错且不保存，原来的快捷键保持不变。如果某个组合键按了没反应，很可能是被输入法或其他软件占用了，换一个组合键即可。
- **单实例**：软件同时只能运行一个。重复启动时，新启动的实例只会显示一条“已在运行”的短提示然后退出，不会再打开一个主窗口、也不会再注册一遍快捷键。崩溃后残留的记录不会阻止下次启动。
- **翻译记录**：最近 50 条翻译保存在本机（`history.json`，与配置文件同目录，仅自己可读），最新在最前面，从不发送到任何地方。主窗口中部列出记录，点一条可把它的译文重新复制到剪贴板；“清空记录”按钮可一键清空。
- **开机自启**：设置里勾选“开机自启”，登录系统时自动启动本软件，默认关闭。Linux 上是在 `~/.config/autostart/` 写一个 `ai-translator.desktop`；Windows 上是注册表 Run 键；macOS 上是 `~/Library/LaunchAgents/` 下的 plist 文件。
- **自动识别源语言**：翻译提示词不再假设原文是中文，模型会先自动识别原文语言，再翻译成目标语言。如果原文已经是目标语言，会原样返回。
- **翻译风格**：设置里选择翻译风格：简洁（默认）、正式、口语。风格会写进翻译提示词；简洁适合日常聊天，正式适合商务、公文，口语适合日常对话。
- **托盘图标**：Linux 上是顶部栏的托盘图标（Ayatana AppIndicator，.deb 安装时自动装好）；Windows / macOS 上是 pystray 托盘图标（由 Windows / macOS 打包脚本一并安装）。托盘菜单有：显示主窗口、设置、退出。有关闭主窗口时，有托盘图标会最小化到托盘（点托盘图标恢复），没有托盘图标时关闭即退出。
- **服务商选择**：设置里用下拉框选择服务商，接口地址和默认模型会自动填好；也可以选“自定义”，自行填写接口地址和模型。支持 DeepSeek、OpenAI、通义千问 Qwen、Moonshot Kimi、智谱 GLM、Google Gemini。
- **目标语言**：设置里用下拉框选择目标语言，默认英语，支持日语、韩语、法语、德语、西班牙语、俄语、葡萄牙语、意大利语、阿拉伯语、简体中文等。翻译提示词会按所选语言生成。
- **界面语言**：设置里选择界面语言，默认“跟随系统”（中文系统用中文，其他用英文），也可明确选中文或 English；保存后主窗口立即按新语言显示，无需重启。
- **主窗口操作**：主窗口提供“立即翻译”“设置…”“退出”按钮、结果卡片和翻译记录，不依赖托盘图标。
- **命令行模式**：`ai-translator --translate-once` 翻译一次剪贴板后退出，不依赖任何图形界面，可绑定到 GNOME 自定义快捷键作为备用方案。注意：命令行模式只翻译剪贴板里已有的内容，不会自动复制选区。
- **轻量安装**：Ubuntu 安装包仅含程序源码与 CustomTkinter（约 477 KB），不带 Python、不带 Qt、不带虚拟环境；运行环境（系统 Python 3、Tkinter、`pynput`、`pyperclip`、剪贴板工具、托盘库）由安装时 apt 自动装好。

## 快速开始

### 用 .deb 安装（推荐，Ubuntu 24.04）

```bash
sudo apt install ./ai-translator_1.2.0_amd64.deb
# 也可以：
sudo dpkg -i ai-translator_1.2.0_amd64.deb && sudo apt -f install
```

安装时 apt 会联网把运行环境一并装好（首次安装需要联网）。安装本身不启动软件、不写入任何 API Key。

安装后，在应用菜单中找到“ai-translator 翻译助手”，或在终端运行：

```bash
ai-translator
```

### 首次运行：完成设置

首次运行会打开设置，请完成以下三项，缺一不可：

1. **选择服务商**：默认 DeepSeek；换一个服务商后，接口地址和默认模型会自动填好。
2. **填写 API Key**：在所选服务商的官网申请 Key（例如 DeepSeek 在 <https://platform.deepseek.com> 的 API Keys 中创建，按需充值少量金额备用）。
3. **设置快捷键**：在设置 → 快捷键里输入组合键，或点“录制…”后按下想要的组合键。软件没有预设快捷键，必须自己设定一个。

Key 的保存位置与优先级：

| 方式 | 说明 |
| --- | --- |
| 环境变量 `DEEPSEEK_API_KEY` | 仅对 DeepSeek 生效，优先级最高，不会写入磁盘 |
| 配置文件 | 在设置中填写后保存，仅自己可读（权限 `600`）；Linux 为 `~/.config/ai-translator/config.json`，Windows 为 `%APPDATA%\ai-translator\config.json`，macOS 为 `~/Library/Application Support/ai-translator/config.json` |

Key 不会写进代码，也不会随程序发布。换用其他服务商时，请在设置里填写该服务商自己的 Key（`DEEPSEEK_API_KEY` 环境变量不会用于其他服务商）。

## 使用

1. 保持软件运行（主窗口可以最小化到托盘，无需关闭）。
2. 选中一段文字，例如“你好，明天几点开会？”——**不用先按复制键**。
3. 按你设置的快捷键。
4. 右下角出现小提示，显示译文；译文已自动放回剪贴板，主窗口的结果卡片里也能看到原文与译文。
5. 到聊天框粘贴，不用先关掉提示。

主窗口上的“立即翻译”按钮与快捷键效果相同（同样会先自动复制选区）。翻译记录会出现在主窗口中部的列表里，点一条可把译文重新复制到剪贴板。

## 快捷键

| 快捷键 | 默认值 | 说明 |
| --- | --- | --- |
| 快捷键 | （无，需自行设置） | 必填，按下即翻译选区 |

修改方法：主窗口 → “设置…” → 快捷键 → 在输入框中直接修改，或点“录制…”后按下想要的组合键 → 保存，立即生效，无需重启软件。

说明：

- 快捷键格式为一个修饰键（`ctrl` / `shift` / `alt` / `super`）加一个主键（字母、数字、空格、`F1`–`F12` 等），用 `+` 连接。
- 输入无效的组合键时，设置对话框会报错且不保存，原来的快捷键保持不变。
- 如果某个组合键按了没反应，很可能是被输入法或其他软件占用了，在设置中换一个组合键再试。

## 服务商

| 服务商 | 接口地址 | 默认模型 | 申请 Key |
| --- | --- | --- | --- |
| DeepSeek（默认） | `https://api.deepseek.com/v1` | `deepseek-chat` | <https://platform.deepseek.com> |
| OpenAI | `https://api.openai.com` | `gpt-4o-mini` | <https://platform.openai.com/api-keys> |
| 通义千问 Qwen | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-turbo` | 阿里云百炼控制台 |
| Moonshot Kimi | `https://api.moonshot.cn/v1` | `kimi-k3` | <https://platform.moonshot.cn/> |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` | <https://open.bigmodel.cn/> |
| Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-2.0-flash` | <https://aistudio.google.com/apikey> |
| 自定义 Custom | 自行填写 | 自行填写 | — |

说明：

- 所有服务商都使用 OpenAI 兼容的 chat-completions 接口；选服务商只改接口地址、默认模型和 Key 的归属，不改翻译流程。
- Moonshot 的默认模型是 `kimi-k3`：`moonshot-v1-*` 系列已于 2026-08-31 退役，`moonshot-v1-8k` 已不可用；模型框仍可自行修改。
- 模型框始终可以自行修改，例如换成同一服务商的其他模型。

## 目标语言、翻译风格与界面语言

| 设置 | 位置 | 默认值 | 说明 |
| --- | --- | --- | --- |
| 目标语言 | 设置 → 语言 → 目标语言 | 英语 English | 翻译成的语言；支持英语、日语、韩语、法语、德语、西班牙语、俄语、葡萄牙语、意大利语、阿拉伯语、简体中文 |
| 翻译风格 | 设置 → 服务商 → 翻译风格 | 简洁 Concise | 简洁（默认）、正式、口语；写进翻译提示词 |
| 界面语言 | 设置 → 语言 → 界面语言 | 跟随系统 Auto | “跟随系统”在每次启动时按系统语言自动选择（中文系统用中文，其他用英文）；也可明确选中文或 English，保存后立即生效，无需重启 |
| 外观模式 | 设置 → 外观 | 跟随系统 | 跟随系统浅色 / 深色自动切换；也可固定浅色或深色，保存后立即生效 |

源语言不需要设置：模型会自动识别原文语言。如果原文已经是目标语言，会原样返回。

## 翻译记录与开机自启

| 功能 | 说明 |
| --- | --- |
| 翻译记录 | 最近 50 条，最新在最前面，保存在本机 `history.json`（与配置文件同目录，权限 `600`），从不发送到任何地方；点一条复制译文，“清空记录”一键清空 |
| 开机自启 | 设置 → 外观 → 开机自启，默认关闭；Linux：`~/.config/autostart/ai-translator.desktop`；Windows：注册表 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`；macOS：`~/Library/LaunchAgents/com.ai-translator.plist` |

## 配置

配置文件（权限 `600`，仅自己可读）：Linux 为 `~/.config/ai-translator/config.json`，Windows 为 `%APPDATA%\ai-translator\config.json`，macOS 为 `~/Library/Application Support/ai-translator/config.json`。

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `provider` | `deepseek` | 服务商 ID（`deepseek` / `openai` / `qwen` / `moonshot` / `zhipu` / `gemini` / `custom`） |
| `api_key` | （空） | 所选服务商的 API Key；`DEEPSEEK_API_KEY` 环境变量仅对 DeepSeek 优先 |
| `model` | `deepseek-chat` | 翻译模型（选服务商时自动填写，可自行修改） |
| `base_url` | `https://api.deepseek.com/v1` | 服务商接口地址（选服务商时自动填写，自定义时自行填写） |
| `target_language` | `English` | 目标语言 |
| `translation_style` | `concise` | 翻译风格（`concise` / `formal` / `casual`） |
| `ui_language` | `auto` | 界面语言（`auto` / `zh` / `en`） |
| `appearance_mode` | `system` | 外观模式（`system` / `light` / `dark`） |
| `autostart` | `false` | 开机自启 |
| `hotkey` | （空） | 快捷键，无默认值；空表示未设置 |

## 截图

暂无截图。本节留待后续补充真实界面截图；不使用占位图片或示意图。

## Windows 与 macOS

Linux（Ubuntu 24.04 .deb）是主推的安装方式；Windows 与 macOS 是同版本附带的支持，由 GitHub Actions 自动打包：仓库 → Actions → “Build Windows and macOS” → Run workflow（或推送 `v*` 标签时自动运行），跑完后在该次运行的 Artifacts 里下载 `ai-translator-windows`（exe）与 `ai-translator-macos`（.app 的 zip）。也可以在对应系统上本地打包（见下文）。

### Windows 10/11

- 打包（在 Windows 机器上运行）：`build-windows.ps1`（或双击 `build-windows.bat`），需要 Python 3.12，输出 `dist\ai-translator.exe`（单文件，直接运行，无需安装）。
- 运行：双击 `ai-translator.exe`。首次运行同样会打开设置，需要选择服务商、填写 API Key、设置一个快捷键。
- 自动复制用 Ctrl+C；快捷键、服务商、目标语言、翻译风格的设置方法与 Linux 相同。
- 开机自启：设置 → 外观 → 开机自启，写入注册表 Run 键。
- 托盘图标：pystray 托盘图标（打包时一并安装），菜单有显示主窗口、设置、退出；有关闭主窗口时会最小化到托盘。
- 注意：未签名的 exe 首次运行可能被 Windows SmartScreen 提示，请确认后选择运行。

### macOS 13+

- 打包（在 Mac 上运行）：`./build-macos.sh`，需要 Python 3.12，输出 `dist/ai-translator.app`，拖到 `/Applications` 安装。请在与目标机器相同的芯片类型（Apple Silicon / Intel）上打包。
- 运行：打开 `ai-translator.app`。首次运行同样会打开设置，需要选择服务商、填写 API Key、设置一个快捷键。
- 自动复制用 Cmd+C；快捷键、服务商、目标语言、翻译风格的设置方法与 Linux 相同。
- 开机自启：设置 → 外观 → 开机自启，写入 `~/Library/LaunchAgents/com.ai-translator.plist`。
- 托盘图标：pystray 托盘图标（打包时一并安装），菜单有显示主窗口、设置、退出；有关闭主窗口时会最小化到托盘。
- 注意：未签名的 .app 首次打开会被 Gatekeeper 拦截（“无法验证开发者”），请右键点击应用选择“打开”，或用 Apple Developer ID 签名并公证后再分发。另外请在“系统设置 → 隐私与安全 → 辅助功能”里允许本应用，否则全局快捷键和模拟 Cmd+C 无法工作；如系统要求，也请允许“输入监控”。

### 各系统差异一览

| 项目 | Ubuntu 24.04 | Windows 10/11 | macOS 13+ |
| --- | --- | --- | --- |
| 安装方式 | `.deb`（`sudo apt install ./ai-translator_1.2.0_amd64.deb`） | 单文件 exe（`build-windows.ps1` 打包） | `.app`（`build-macos.sh` 打包，拖到 `/Applications`） |
| 自动复制 | Ctrl+C | Ctrl+C | Cmd+C |
| 开机自启位置 | `~/.config/autostart/ai-translator.desktop` | 注册表 Run 键 | `~/Library/LaunchAgents/com.ai-translator.plist` |
| 托盘 | Ayatana AppIndicator（顶部栏） | pystray | pystray |
| 配置文件位置 | `~/.config/ai-translator/config.json` | `%APPDATA%\ai-translator\config.json` | `~/Library/Application Support/ai-translator/config.json` |
| 测试状态 | 已在 Linux 虚拟机里跑通测试（见“开发”） | GitHub Actions 打包 + 单元测试 + `--translate-once` 检查；真实快捷键、托盘等仍需在 Windows 真机上验证 | GitHub Actions 打包 + 单元测试 + `--translate-once` 检查；真实快捷键、托盘、Gatekeeper 等仍需在 Mac 真机上验证 |

## 故障排查

| 现象 | 原因 / 处理 |
| --- | --- |
| 没有选中要翻译的文字 | 先选中一段文字再按快捷键；如果确实选中了仍提示，可能是当前应用不支持模拟复制，改用复制键复制后再按快捷键（会改用剪贴板内容） |
| 提示没有设置 API Key | 在设置里选择服务商并填写对应的 Key；`DEEPSEEK_API_KEY` 环境变量仅对 DeepSeek 生效 |
| 提示没有设置快捷键 | 在设置里设置一个快捷键 |
| API 错误 401 | Key 错误、无余额或 Key 与服务商不匹配（各服务商的 Key 不能混用），到对应服务商的控制台检查 |
| API 错误 429 | 触发限速，稍等片刻再按一次 |
| 快捷键没反应 | 确认软件正在运行；确认当前为 X11 会话（登录界面选择“Ubuntu on Xorg”最稳妥）；该组合键可能被输入法或其他软件占用，在设置中换一个组合键再试；macOS 上请确认已授予辅助功能权限 |
| Wayland 下快捷键受限 | Wayland 限制全局快捷键；改用 GNOME 设置 → 键盘 → 自定义快捷键，绑定命令 `ai-translator --translate-once`（注意该模式只翻译剪贴板内容，不自动复制选区、不显示提示） |
| 重复启动只提示“已在运行” | 软件同时只能运行一个；这是单实例保护，不是故障——已在运行的实例仍在工作，点托盘图标或应用菜单恢复主窗口 |
| 启动时报 `No module named 'tkinter'` | 安装 `sudo apt install -y python3-tk`（.deb 安装时会自动装好） |
| 启动时报 `No module named 'pynput'` | 安装 `sudo apt install -y python3-pynput`（.deb 安装时会自动装好） |
| 托盘图标看不到 | Linux：确认顶部栏有 AppIndicator 支持（Ubuntu 默认自带）；托盘库缺失时软件仍可正常使用，只是关闭主窗口会直接退出 |
| 界面语言不对 | 设置 → 语言 → 界面语言：选“跟随系统”按系统语言自动选择；想固定用中文或英文就明确选一项 |

## 开发

### 从源码运行

```bash
sudo apt install -y python3 python3-tk python3-pynput python3-pyperclip python3-gi gir1.2-ayatanaappindicator3-0.1 xclip xsel wl-clipboard
python3 main.py
```

开发者如需用虚拟环境，`requirements.txt` 中列有 pip 依赖（`pynput`、`pyperclip`、`customtkinter` 等）；Tkinter 为 Python 标准库，通过 apt 安装 `python3-tk`。CustomTkinter 不用另装：仓库里 `vendor/` 已自带（见下文“第三方组件”）。

### 测试

```bash
python3 -m py_compile main.py src/ai_translator/*.py tests/*.py
python3 -m unittest discover -s tests -v
```

测试使用模拟的服务商调用，不需要真实 Key。CustomTkinter 界面测试需要显示器；无显示器时会自动跳过，有显示器的机器上可用以下命令跑全量测试：

```bash
xvfb-run python3 -m unittest discover -s tests -v
```

冒烟测试（不需要真实 Key 与网络）：

```bash
xvfb-run python3 main.py --smoke-test
```

### 打包 .deb

```bash
./build-deb.sh
```

该脚本先做语法检查并运行单元测试，然后打出 `ai-translator_1.2.0_amd64.deb`（约 477 KB，安装后约 2.5 MB）。

### 打包 Windows / macOS

Windows（在 Windows 机器上）：`build-windows.ps1` 或 `build-windows.bat`，输出 `dist\ai-translator.exe`。macOS（在 Mac 上）：`./build-macos.sh`，输出 `dist/ai-translator.app`（再用 `ditto` 打成 zip 分发）。也可以不用本地打包：GitHub Actions 工作流（`.github/workflows/build.yml`）会在 windows-latest / macos-latest 上自动跑这两个脚本，跑完单元测试和 `--translate-once` 检查后上传产物。

## 第三方组件

界面使用 CustomTkinter，它不在 Ubuntu 24.04 的 apt 仓库里，因此随安装包一起提供（`vendor/`，安装后位于 `/usr/share/ai-translator/vendor/`，许可证见 `/usr/share/doc/ai-translator/licenses/`）：

| 组件 | 版本 | 许可证 |
| --- | --- | --- |
| customtkinter | 6.0.0 | MIT（Copyright (c) 2023 Tom Schimansky） |
| darkdetect（CustomTkinter 依赖，用于检测系统浅色 / 深色） | 0.8.0 | BSD-3-Clause |
| packaging（CustomTkinter 依赖） | 26.4 | Apache-2.0 或 BSD-2-Clause |

## 项目结构

```text
main.py                     # 入口：图形界面 / --translate-once / --smoke-test
build-deb.sh                # 打包 ai-translator_1.2.0_amd64.deb
build-windows.ps1 / .bat    # 在 Windows 上打包 ai-translator.exe（PyInstaller）
build-macos.sh              # 在 Mac 上打包 ai-translator.app（PyInstaller）
.github/workflows/build.yml # GitHub Actions：在 windows-latest / macos-latest 上打包并上传产物
README.md                   # 本文档（中文）
README_EN.md                # 英文版文档（与本文档内容相同）
requirements.txt            # 开发者用的 pip 依赖（pynput、pyperclip、customtkinter 等）
vendor/                     # 自带的 CustomTkinter 6.0.0 + darkdetect + packaging（含许可证）
packaging/
  control                   # .deb 元数据与 Depends（Ubuntu 24.04 包名）
  postinst / prerm          # 安装 / 卸载时仅修正权限、刷新菜单缓存
  ai-translator.desktop     # 应用菜单入口
  ai-translator.svg         # 图标
  ai-translator.sh          # /usr/bin/ai-translator 启动器
src/ai_translator/
  app.py                    # CustomTkinter 主窗口、快捷键监听、翻译线程、提示、记录、托盘
  popup.py                  # 非阻塞提示、分栏设置对话框、首次 Key 对话框
  translator.py             # OpenAI 兼容接口调用（自动识别源语言、按目标语言与风格生成提示词）
  providers.py              # 服务商列表（接口地址、默认模型）与目标语言列表
  i18n.py                   # 界面语言（中文 / English / 跟随系统）
  config.py                 # 配置：服务商、目标语言、风格、外观、快捷键、Key（600）
  clipboard.py              # 自动复制选区、Tk 剪贴板优先，pyperclip / xclip / wl-clipboard / pbcopy 兜底
  hotkey.py                 # 单个快捷键（无默认值），可在设置中修改（pynput）
  history.py                # 翻译记录（本机 history.json，最多 50 条）
  autostart.py              # 开机自启（Linux .desktop / Windows 注册表 / macOS plist）
  single_instance.py        # 单实例（本机端口锁，崩溃不留残锁）
  tray.py                   # 托盘图标（Linux Ayatana AppIndicator / Windows·macOS pystray）
  cli.py                    # --translate-once，不依赖任何图形界面（只读剪贴板）
tests/
  test_translator.py        # 翻译、服务商、目标语言、风格、剪贴板、自动复制、快捷键、配置、界面语言、记录、开机自启、单实例、托盘、CustomTkinter 提示
```

## 更新日志

### v1.2.0

在 v1.1.0 的基础上改动：

- **无默认快捷键，只有一个快捷键**：取消旧的两个快捷键位，只留一个快捷键，且没有任何默认值；首次运行必须自己设定一个快捷键。旧配置文件里如有第二个快捷键的记录，读取时会被忽略，保存时会被去掉。
- **单实例**：同时只能运行一个；重复启动只显示一条“已在运行”的短提示然后退出，不再打开第二个主窗口；崩溃不留残锁。
- **CustomTkinter 现代界面**：圆角按钮、现代配色、卡片式布局（结果卡片在上、记录列表在中、状态栏在下）；外观跟随系统浅色 / 深色，也可在设置 → 外观里固定浅色或深色；设置改为分栏对话框（服务商 / 快捷键 / 语言 / 外观）；提示与报错为与主题一致的圆角卡片。CustomTkinter 6.0.0（MIT）随安装包一起提供，见“第三方组件”。
- **翻译记录**：最近 50 条保存在本机，从不发送；主窗口中部列出，点一条复制译文，可一键清空。
- **开机自启**：设置 → 外观 → 开机自启，默认关闭；Linux / Windows / macOS 各用本系统的自启方式。
- **自动识别源语言**：提示词不再假设原文是中文；原文已是目标语言时原样返回。
- **翻译风格**：简洁（默认）、正式、口语，写进翻译提示词。
- **托盘图标**：Linux 用 Ayatana AppIndicator，Windows / macOS 用 pystray；菜单有显示主窗口、设置、退出；有关闭主窗口时最小化到托盘，没有托盘图标时关闭即退出。
- **Windows 与 macOS 支持**：代码已按三系统整理（自动复制、剪贴板、单实例锁、开机自启、托盘均分系统实现），并新增 Windows / macOS 打包脚本；两个包由 GitHub Actions 工作流（`.github/workflows/build.yml`）在 windows-latest / macos-latest 上打包，跑完单元测试和 `--translate-once` 检查后上传产物（见“Windows 与 macOS”）。

### v1.1.0

在 v1.0 的基础上，只加了以下五项改动：

- **无默认快捷键**：取消默认值。首次运行必须设置快捷键，空值表示“未设置”，不再悄悄 fallback 到某个默认值；旧配置文件里已有的有效快捷键会保留。
- **一步翻译**：按快捷键（或点“立即翻译”）时先自动复制当前选区（模拟复制键，约 200 毫秒后读剪贴板），不用再分两步；没选中文字时改用剪贴板已有内容。
- **不打断的提示**：取消原来必须手动关闭的置顶弹窗，改成右下角小提示：不抢焦点、不置顶、约 3.5 秒自动消失，提示期间可直接粘贴；上次翻译同时保留在主窗口里。
- **服务商选择**：设置里用下拉框选服务商（DeepSeek 默认；另有 OpenAI、通义千问、Moonshot Kimi、智谱 GLM、Google Gemini、自定义），选后自动填写接口地址与默认模型，模型框可自行修改；`DEEPSEEK_API_KEY` 环境变量仅对 DeepSeek 生效。
- **目标语言与界面语言**：目标语言下拉框（默认英语，支持日、韩、法、德、西、俄、葡、意、阿、简中等 11 种）；界面语言支持中文 / English / 跟随系统（默认跟随系统，按系统语言自动选择）。

### v1.0.0 — 首个稳定版

- Tkinter 界面，Ubuntu 24.04 下通过 apt 安装运行环境，安装包仅约 18 KB。
- 快捷键可在设置中修改或录制，保存后立即生效。
- 翻译完成后弹窗显示原文与译文，提示已复制到剪贴板，8 秒后自动关闭；失败同样弹窗提示。
- 包含 0.3.2 的修复：0.3.1 中翻译线程因 `app.py` 漏写 `translate` 与 `TranslatorError` 的 import 而崩溃（`NameError`），0.3.2 已补上该 import 并增加了回归测试。

## 许可证

许可证尚未确定（License: to be added）。
