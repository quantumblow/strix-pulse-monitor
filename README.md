# Strix Pulse Monitor

> 轻量、常驻桌面的系统监控小组件：CPU / GPU / 内存 / 磁盘 / 网络实时读数，
> 无边框玻璃卡片，默认置顶，离线运行、无遥测。

[![License: MIT](https://img.shields.io/badge/License-MIT-informational.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-blue.svg)](#安装)
[![Security](https://img.shields.io/badge/security-hardened-success.svg)](SECURITY.md)

**简体中文** | [English](README.en.md)

![Strix Pulse Monitor 新 UI（含 GPU 显存读数）](docs/screenshot.png)

## 致谢：原仓库与作者

本项目最初来自 **[strix-tool/strix-pulse-monitor](https://github.com/strix-tool/strix-pulse-monitor)**。
感谢原仓库的作者、维护者和所有贡献者，他们打下的基础让这个项目得以存在。

本仓库 **[quantumblow/strix-pulse-monitor](https://github.com/quantumblow/strix-pulse-monitor)**
是在原仓库基础上的个人维护分支，不是 strix-tool 官方仓库。相比原仓库，本分支主要做了这些增强：

| 方面 | 本仓库的改进 |
|---|---|
| **macOS 支持** | Apple Silicon 原生运行；菜单栏图标、LaunchAgent 登录自启、`ioreg` GPU 读数、统一内存显示；`.app` / DMG 构建与 Big Sur 风格图标 |
| **窗口缩放** | 0.5×–4× 等比缩放，Ctrl+滚轮 10% 步进、平滑缓动；四角拖拽缩放，文字在 2× 封顶 |
| **GPU 显存** | NVIDIA / AMD 显示 VRAM 已用/总量；Apple Silicon 显示统一内存中的 GPU 分配 |
| **置顶方式** | 可在“始终置顶”和桌面层之间切换；首次启动默认置顶 |
| **关于对话框** | 显示当前版本和可点击的 GitHub 图标 |
| **Linux 自启** | 修复 XDG autostart，使用当前解释器并自动修复旧条目 |
| **UI 细节** | 更长的仪表条、共享数值列、缩放时更稳定的几何更新 |
| **测试与构建** | 跨平台 pytest、GitHub Actions（含 macOS 测试与 DMG 构建）、更完整的发布说明 |

## 功能

- **CPU / GPU / RAM / 磁盘 / 网络**实时读数，每秒刷新一次。
- **无边框玻璃卡片**：拖动移动、Pin 锁定、隐藏到托盘/菜单栏。
- **默认置顶**：首次启动浮在普通窗口上方；可从菜单切到桌面层。
- **自由缩放**：0.5×–4×，Ctrl+滚轮或四角拖拽；文字最大 2×，放大后依然清晰。
- **状态持久化**：位置、缩放、Pin、置顶状态和语言自动保存；单实例保护。
- **GPU 支持**：NVIDIA / AMD / Windows 性能计数器 / macOS `ioreg`；不可用时优雅显示 N/A。
- **读数口径一致**：条形图、数值与提示同源；macOS 内存取 `vm_stat` 活跃+固定+压缩（含压缩内存），磁盘对齐“磁盘工具”（APFS 容器统计）；Windows/Linux 沿用 psutil。
- **离线与安全**：不联网、不收集遥测、不需要管理员权限；详见 [SECURITY.md](SECURITY.md)。

## 安装

> 从 [Releases](https://github.com/quantumblow/strix-pulse-monitor/releases) 下载最新构建。
> macOS 构建从 **v1.1.0** 开始提供；1.0.x 版本没有 macOS 支持。

### macOS（Apple Silicon）

需要 macOS 13+：

1. 下载 `.dmg`，把 **Strix Pulse Monitor** 拖到 Applications。
2. 首次启动若被 Gatekeeper 拦截：右键应用 → **打开**，或到
   **系统设置 → 隐私与安全性 → 仍要打开**。
3. 应用以菜单栏代理运行，不占 Dock；点击菜单栏的脉冲图标打开菜单。

从源码运行：

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python pulse_monitor.py
```

构建 `.app` / DMG：

```bash
./macos/build.sh
open "macos/dist/Strix Pulse Monitor.app"
```

详见 [docs/install-macos.md](docs/install-macos.md) 和 [macos/README.md](macos/README.md)。

### Windows

从 [Releases](https://github.com/quantumblow/strix-pulse-monitor/releases) 下载
**`Strix Pulse Monitor Setup.exe`** 并运行安装向导；或从源码运行：

```bat
pip install -r requirements.txt
python pulse_monitor.py
```

> 构建未使用付费证书签名，首次运行 SmartScreen 可能提示“未知发布者”：
> 选择 **更多信息 → 仍要运行**。详见 [docs/install-windows.md](docs/install-windows.md)。

### Linux（Ubuntu / Debian）

```bash
sudo apt install ./strix-pulse-monitor_<version>_all.deb   # 从 Releases 下载
# 或从源码安装：
sudo ./linux/install.sh            # 加 --user 可仅当前用户
./linux/install.sh --user --autostart   # 随桌面会话启动
```

需要 `python3-psutil` 和 **PySide6**（`python3-pyside6.*` 或 `pip install PySide6`）。
详见 [docs/install-linux.md](docs/install-linux.md)。

## 使用

| 操作 | 方法 |
|---|---|
| 移动 | 左键按住卡片任意位置拖动 |
| 缩放 | 拖拽任意一个角（等比，对角固定） |
| 微调缩放 | Ctrl + 鼠标滚轮，10% 一档，0.5×–4× |
| Pin / 锁定 | 点击图钉按钮（锁定移动，角仍可缩放） |
| 置顶 / 桌面层 | 右键卡片或托盘/菜单栏图标 → **Always on top**（勾选 = 置顶，取消 = 桌面层） |
| 隐藏 | 点击 ✕ |
| 显示 / 隐藏 | 点击托盘图标（macOS 使用菜单里的 **Show / Hide**） |
| 关于 / GitHub | 右键卡片或托盘图标 → **About** |
| 退出 | 右键托盘/菜单栏图标 → **Exit** |

首次启动默认置顶；之前保存过“桌面层”设置的用户会保留原选择。macOS 没有
`WindowStaysOnBottomHint`：关闭置顶后卡片是普通层级窗口，仍然可见，但会被
普通窗口覆盖。

## 开机自启

- **macOS**：托盘菜单勾选 **Start on login**，会写入
  `~/Library/LaunchAgents/com.strix.pulsemonitor.plist`，下次登录生效。
- **Windows**：托盘菜单勾选 **Start on login**，会写入
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`，下次登录生效。
  不要再把快捷方式放进 `shell:startup`：两条登记会让 Windows 启动两份，
  第二份会提示“已在运行”。
- **Linux**：`./linux/install.sh --user --autostart`，或在托盘菜单勾选。

## 系统要求

| 组件 | Windows | Linux | macOS |
|---|---|---|---|
| Python 3.10+ | 从源码运行时需要 | `python3` | `python3`（python.org / Homebrew） |
| PySide6 | `pip` | `python3-pyside6.*` / `pip` | `pip`（macOS 13+） |
| psutil | `pip` | `python3-psutil` | `pip` |

## GPU 读数说明

- **NVIDIA**：通过 `nvidia-smi` 读取利用率和 VRAM 已用/总量。
- **AMD**：Linux 通过 sysfs 的 `gpu_busy_percent` 和 `mem_info_vram_*`，无需 root。
- **Windows**：Intel/AMD 通过 GPU 性能计数器读取利用率（不显示 VRAM）。
- **macOS Apple Silicon**：通过 `ioreg` 读取 `IOAccelerator` 利用率；如果
  `In use system memory` 可用，会显示统一内存中的 GPU 分配（used/total 系统内存），
  这不是独立显存。
- 任何后端不可用时显示 **N/A**，不会请求提权。

## 更新日志

完整记录见 [CHANGELOG.md](CHANGELOG.md)。近期重点：

- **v1.1.2**：RAM/磁盘读数口径修复——条形图与数值同源；macOS 内存取 `vm_stat` 活跃+固定+压缩，磁盘对齐磁盘工具（APFS 容器）。
- **v1.1.0**：macOS（Apple Silicon）支持、默认置顶、统一内存 GPU 读数、App 图标。
- **v1.0.4**：About 对话框、更长的仪表条。
- **v1.0.3**：0.5×–4× 窗口缩放、四角拖拽、字体 2× 封顶。
- **v1.0.2**：置顶 / 桌面层切换。
- **v1.0.1**：GPU VRAM 读数、Linux 自启修复。

## 安全与隐私

- 不建立网络连接；仅通过 `psutil`、`vm_stat` 等本地接口读取计数器。
- 不需要管理员权限；macOS 不需要屏幕录制、辅助功能或输入监控权限。
- 设置文件经过校验并原子写入；GPU 读取运行在带超时的守护线程上。
- 详见 [SECURITY.md](SECURITY.md)。

## 参与贡献

欢迎 issue、文档、翻译和代码贡献，见 [CONTRIBUTING.md](CONTRIBUTING.md)。
平台相关逻辑集中在 `pulse_platform.py`；新增平台分支时请同时补充测试。

## 许可证

[MIT](LICENSE)。原项目版权归原作者所有；本 fork 的修改同样以 MIT 发布。
