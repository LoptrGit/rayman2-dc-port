# Rayman 2: The Great Escape (Dreamcast) — PC 原生移植（静态重编译）

把 Dreamcast 美版《Rayman 2: The Great Escape》（`17707N V1.003`，2000-02-22）的
SH-4 机器码在**构建时**翻译成 C++，再和一套模拟的 Dreamcast 硬件（PowerVR2 / Vulkan、
AICA 音频、GD-ROM、Maple 手柄与 VMU）一起链接成 Windows 原生程序。

不是模拟器：游戏代码以本机代码运行；只有硬件行为是模拟的。

> **本仓库不含任何游戏数据。** 你需要自己拥有正版游戏并由自己的光盘镜像构建。
> 构建产物（exe）嵌入了翻译后的游戏代码，请勿分发。

<a href="https://recomplauncher.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>

## 关于这个项目

- **上传者不懂 IT。** 这个项目——包括移植代码、文档，以及**这个仓库本身**（README、提交记录、
  Release 发布和上传）——完全由 **DeepSeek V4.1 Flash** 在 DeepSeek Harness 里制作完成。
  上传者只负责提需求，以及在真机上试玩。
- **试玩进度**：教学关和教学后的第一关已经完整通关，游戏运行流畅；试玩中遇到的地面变蓝紫、
  纹理错乱等明显显示错误已经修复。
- **存档通用**：游戏写出的是标准 128 KB VMU 整卡镜像，和 Dreamcast 实机记忆卡通用 ——
  实机上的存档可以拿到 PC 版接着玩，PC 版存的也能写回 VMU。

## 法律声明

- 本仓库不包含：光盘镜像、`1ST_READ.BIN`、从光盘提取的任何资源、翻译生成的 `gen/` 代码、
  存档卡、截图/抓帧、编译好的 exe/dll（Release 附件里的便携包含 exe，但同样不含任何游戏数据）。
- 《Rayman 2》版权归 Ubisoft Entertainment 所有；本项目与 Ubisoft、Sega 无关，
  未获其授权或认可。
- 你必须拥有该游戏的合法副本；请仅将其用于个人用途，并支持正版。
- 本项目沿用上游的 **GPL-2.0**（见 `LICENSE`）。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `port/` | 移植工程：游戏配置 `game/rayman2.toml`、钩子 `src/rayman2.cpp`、CMake、移植文档 |
| `engine-patches/` | 对 dreamcomp 引擎的改动补丁（多卡 VMU、离线安装、bump 修复等）与说明 |
| `docs/` | 项目计划、可行性评估、VMU 存档兼容设计、验收清单、M0 验证记录 |
| `tools/` | VMU 卡检查/修复、录音分析等辅助脚本 |

引擎本体不在本仓库：它是 [dreamcomp](https://github.com/DreaXer/dreamcomp)（GPL-2.0），
按下面的步骤克隆并应用补丁。

## 构建（Windows）

前置：Visual Studio（clang-cl 或 MSVC）、CMake ≥ 3.24、Ninja、Python ≥ 3.10、Vulkan SDK。

```bat
:: 1. 取得引擎（rayoman2 分支，检出补丁基线）并应用本仓库的补丁
git clone -b rayman2 https://github.com/DreaXer/dreamcomp.git port/dreamcomp
git -C port/dreamcomp checkout af722fb
git -C port/dreamcomp apply ..\engine-patches\engine-changes.patch

:: 2. 检查工具链、拉取 SDL3 等依赖
python port\dreamcomp\tools\dc.py doctor
python port\dreamcomp\tools\dc.py deps

:: 3. 用你自己的镜像做一次性设置（校验 boot 的 SHA-1，只提取 1ST_READ.BIN）
python port\dreamcomp\tools\dc.py setup port --disc "D:\path\to\Rayman 2 (USA).cue"

:: 4. 构建并运行
python port\dreamcomp\tools\dc.py build port
python port\dreamcomp\tools\dc.py run port --window
```

构建产物是 `port\build\game\rayman2-recomp.exe`。把镜像放进 `port\disc\` 之后，
**直接双击这个 exe 就能玩**：它会自己往上一两层找 `disc\`，并用同目录的 `saves\` 存卡。
`dc.py run` 只是替你拼好参数，效果一样。

需要 Redump 的 cue + 3 轨（或 `.gdi` / `.chd`），版本必须是 USA `17707N V1.003`，
`1ST_READ.BIN` 的 SHA-1 为 `0bee95a8c55d3b22f363c6ac35205540b2710c7d`。

## 使用方式

### 运行要求

- Windows 10 / 11 x64
- 支持 Vulkan 1.1+ 的显卡（NVIDIA / AMD / Intel 核显都可以）
- 自备 Dreamcast 美版镜像：Redump 的 cue + 3 轨，或 `.gdi` / `.chd`

### 拿着便携包的人

便携包里是 `rayman2-recomp.exe`、运行库和两个脚本（中文名和英文名等价，任选其一）：

1. 把镜像放进 `disc\` 目录（`.cue` 要连同 `.bin` 轨道一起放）。
2. 双击 `安装数据.cmd`（或 `install-data.cmd`），等解包完成（约 950 MB，几分钟）。
3. 装完可以把 `disc\` 里的镜像删掉。
4. 以后**直接双击 `rayman2-recomp.exe`** 就能玩 —— 它会自己找旁边的 `data\`、`disc\`、`saves\`。

`启动游戏.cmd`（`play.cmd`）还是留着，作用一样，只是多了个中文入口。

只想先试试，放好镜像后直接双击 `rayman2-recomp.exe`，它会用 `disc\` 里的镜像运行。

> 本仓库的代码只有源码。编译好的便携包放在
> [Releases](https://github.com/LoptrGit/rayman2-dc-port/releases/latest) 的 `v0.1` 附件里
> （`Rayman2-DC-Port-v0.1.zip`，含 exe，**不含任何游戏数据**）；
> 不想用打好的包，就按上面「构建（Windows）」自己编。

### 从源码跑

按上面「构建（Windows）」走到最后一行 `dc.py run port --window` 即可。
`--window` 是窗口模式，去掉就是全屏。

### 用 RecompLauncher 安装

[RecompLauncher](https://recomplauncher.com) 是开源的重新编译游戏启动器：一键安装、自动更新，
设置也显示在启动器里。Release 里带了 `recomplauncher.json`，在启动器的游戏页选上你自己的镜像即可，
它会自动解包到自己的数据目录，存档放在 `{data}/saves`。

### 操作

| 按键 | Dreamcast 手柄 |
|---|---|
| 方向键 | 十字键 / 移动 |
| Z / X / A / S | A / B / X / Y |
| Enter | Start |
| Q / W | 左 / 右扳机 |
| Esc | 退出 / 返回 |
| F10 | 帧率显示 |
| F11 | 抓帧（调试用） |
| F12 | 截图 |
| Alt + Enter | 全屏 |

Xbox 布局的手柄即插即用，可以和键盘同时生效。

### 存档

- 首次启动会在 `saves\` 里自动建一张空白卡 `rayman_a1.bin`（标准 128 KB VMU 镜像）。
- 想用自己的卡：把 `.bin` 放进 `saves\`，只有一张时挂在 A1。
- 放多张：按文件名排序挂到 A1、B1、C1、D1（最多 4 张），游戏里会出现 VMU 选择界面。
- Flycast 的 `.vmu`、redream 的 `vmu0.bin` 是同一格式，可以直接拿来用；
  PC 版存的档也能拷回实机 VMU。

## 引擎补丁说明

`engine-patches/engine-changes.patch` 基于 `DreaXer/dreamcomp` 的 `rayman2` 分支
（`af722fb`），主要改动：

- **多张 VMU 卡**：`--vmu` 可重复，新增 `--vmu-dir DIR`（目录内 `.bin` 按名排序挂到 A1–D1）
- **离线安装**：`--install DIR` 把光盘解包为本地数据（清单 + 元数据扇区 + 文件 + 音轨），
  `--data DIR` 之后完全不需要镜像，游戏仍按 FAD 读取
- **bump 通道**：TCW 像素格式 4 正确解码为 4444；光照实现仍是近似，默认跳过该 pass
  （`DREAM_BUMP=1` 启用实验版本）
- **纹理失败重试**、**MinGW 可移植性修复**、**DLL 拷贝守卫**

细节见 `engine-patches/README.md` 与引擎的 `docs/engine-changes.md`。

## 当前状态

- 已能启动、进标题、读档、进入关卡；22,778 帧连续运行 0 未翻译调用 / 0 未映射访问
- 教学关与教学后第一关已通关，其余关卡未做完整验证
- 存档与实机 VMU 卡通用（128 KB 整卡镜像）
- 已知问题：bump 光照为实验实现（默认关闭）；后续关卡可能仍有显示或音频问题

## 致谢

- [dreamcomp](https://github.com/DreaXer/dreamcomp) / dream-recomp：SH-4 → C++ 翻译器与硬件模拟
- [TheGreatRecomp](https://github.com/DreaXer/TheGreatRecomp)：本移植的工程骨架
- [Flycast](https://github.com/flyinghead/flycast)：PVR/VMU 行为参考
