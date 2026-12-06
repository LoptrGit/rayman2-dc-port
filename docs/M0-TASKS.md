# M0 执行清单（复现现状）

目标：在自己的机器上复现 TheGreatRecomp 的 Phase 01，并建立第一份证据。
预计：一台 Windows 机器 + 3 天。

前置：**合法持有的 USA `17707N` 光盘 dump**（`.cue`+3 轨、`.gdi` 或 `.chd`）。
没有 dump 无法开始——这是本项目唯一的硬性人工输入。

---

## T0 环境（半天）

| 组件 | 要求 | 检查 |
|---|---|---|
| Visual Studio 2022 Build Tools | 含 C++ 桌面开发 | `cl` 可执行 |
| LLVM / clang-cl | 较新版本 | `clang-cl --version` |
| CMake | ≥ 3.24 | `cmake --version` |
| Ninja | 任意 | `ninja --version` |
| Python | ≥ 3.10 | `python --version` |
| Vulkan SDK | LunarG，含 `glslc` | `glslc --version` |
| SDL3 | 由 `dc.py deps` 拉取 | — |
| 显卡驱动 | 支持 Vulkan 1.1+ | `vulkaninfo` 可跑 |

```powershell
git clone https://github.com/danielgomesvieira2000/dreamcomp
cd dreamcomp
python tools/dc.py doctor
python tools/dc.py deps
```

**通过标准**：`doctor` 报告无缺失；`deps` 成功拉取 SDL3。

---

## T1 取 port 仓库（10 分钟）

```powershell
git clone https://github.com/DreaXer/TheGreatRecomp ports/rayman2
cd ports/rayman2
git log --oneline -5          # 记录 HEAD
cd ../..
```

**通过标准**：`ports/rayman2` 存在；记录 commit SHA 到 `evidence/M0/commit.txt`。

---

## T2 接入自己的 dump（30 分钟）

```powershell
python tools/dc.py setup ports/rayman2 --disc "D:\path\to\Rayman 2 (USA).cue"
```

- 会校验 boot 文件的 SHA-1，只提取 `1ST_READ.BIN`。
- 若报 SHA-1 不匹配：版本/区域不对，或 dump 不完整（缺轨）。
- **不要把 dump 或提取物提交进 git**；`audit.py` 会拦，但自己也要看一眼 `git status`。

**通过标准**：配置生成、`1ST_READ.BIN` 已提取、无数据进入 git。

---

## T3 构建（1–2 小时，含首次编译）

```powershell
python tools/dc.py build ports/rayman2
```

**通过标准**：生成可执行文件，无错误。

常见失败：

| 报错 | 原因 | 处理 |
|---|---|---|
| 找不到 `glslc` | Vulkan SDK 未装或不在 PATH | 装 SDK，重开终端 |
| 找不到 `clang-cl` | LLVM 未装 | VS Installer 勾选 "C++ Clang tools" |
| `RC1107`（法语 VS） | `rc.exe` 解析 FreeType 资源失败 | 加 `-DCMAKE_RC_COMPILER=llvm-rc` |
| Vulkan 相关链接错误 | SDK 环境变量未设 | 重开终端或重装 SDK |
| Python 语法错误 | 版本 < 3.10 | 升级 Python |

---

## T4 复现 22000 帧（1 小时）

```powershell
python tools/dc.py run ports/rayman2 --window
```

再按 checkpoint 的帧脚本跑截图（脚本形态参考 TheGreatRecomp 的 `docs/PLAN.md`：`start@600,a@1500,a@2000,a@2600,...`，之后每 1000 帧一次 `a`）：

```powershell
python tools/dc.py shots --help      # 先看实际参数名
python tools/dc.py shots ports/rayman2 --script "<按 checkpoint 表>"
```

**通过标准**：报告显示 22000 帧、0 未翻译调用目标、0 未映射访问；截图包含标题画面、VMU 菜单、新游戏、开场过场、牢房。

---

## T5 手动玩（30 分钟）

标题 → 新游戏 → 开场 → 牢房内移动、跳跃、直升机。

记录：手感、相机、判定、是否有明显渲染错误（缺阴影、半透明错、贴图错）。

**通过标准**：能操作，无卡死；所有异常截图存 `evidence/M0/manual/`。

---

## T6 存档基线（30 分钟）

1. 用一张空白 128 KB VMU 镜像启动（若 `run` 支持 `--vmu`；否则看 `dc.py run --help`）。
2. 进游戏存档 → 退出 → 重启 → 读档。
3. 记录镜像 SHA-256。

**通过标准**：读档成功；镜像 128 KB；SHA-256 记录在案。这是后续 S1 的起点。

---

## T7 归档（10 分钟）

```
evidence/M0/
  commit.txt        # port 与 dreamcomp 的 SHA
  build.log
  run-report.txt    # 22000 帧报告
  shots/            # 关键帧截图
  manual/           # 手动游玩异常截图
  vmu-baseline.bin  # 存档镜像
  vmu-baseline.sha256
```

**M0 完成标志**：以上七项齐全，且 T4、T5、T6 三项通过。

---

## 回传清单（给项目负责人）

1. `evidence/M0/` 整个目录。
2. `dc.py doctor` 输出。
3. 任何失败步骤的完整报错。
4. 一句话结论：卡在哪、下一步建议查什么。
