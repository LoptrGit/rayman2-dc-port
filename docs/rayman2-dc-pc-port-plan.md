# 雷曼 2（Dreamcast）→ PC 原生移植计划

版本：v2.0（路线修正）　编制日期：2026-12-05　适用对象：单人 / 小团队（有 C++ 基础，愿意读汇编）

> **进展（2026-12-06）**：M0 已完成——ROM 验证通过（SHA-1 匹配）、便携工具链构建成功、22778 帧 0 未翻译 / 0 未映射、**SDL3 音频已接通**、**渲染器已跑通**、**原平台存档读档成功**（LOAD 菜单显示 MAR 99.9%，载入后进入 Hall of Doors）。详见 [M0-VERIFY](docs/M0-VERIFY.md)。

> v1 的错误：把 `phobos665/Raymanian-2-recomp` 当作「活跃的两阶段项目」接手。
> 实际它只活跃了 2026-09-21 一天，是配置+笔记快照；其价值（boot stack 诊断）已并入上游引擎。
> v2 改以 `DreaXer/TheGreatRecomp` + `dreamcomp` 为基础。

---

## 0. 项目定义

### 0.1 目标

把 Dreamcast 版《Rayman 2: The Great Escape》（USA `17707N`，V1.003，2000-02-22）以**静态重编译**方式移植为 Windows 原生程序，保留 DC 版相对 PC 版的全部差异（改过的场景与最终战、额外迷你游戏、四人秘籍），并支持现代 PC 的宽屏、手柄和 VMU 存档。

### 0.2 完成定义（Definition of Done）

1. Release 构建（无解释器）全程无 fault、无未翻译调用目标。
2. 从新游戏到通关，全部关卡、Boss、最终战可完成。
3. 画面与 DC 实机/Flycast 逐场景比对，差异已逐条登记并分类。
4. 音乐、音效、语音正确且音画同步。
5. VMU 存档可创建、读取、跨会话保持，与实机格式兼容。
6. 手柄（含模拟摇杆、扳机）与键盘可用，按键可重绑定。
7. 连续 2 小时游玩无崩溃、无泄漏、无进度丢失。
8. **存档与 Dreamcast 原平台（及 Flycast）双向通用**；VMU 镜像中不含任何移植版自定义字段。详见 [SAVE-COMPAT](docs/SAVE-COMPAT.md)。

### 0.3 明确不做

- 不做 DC 版独占内容以外的新增内容。
- 不做在线联机。
- 不内置任何游戏数据、BIOS、SDK 文件；发布物只含源码与配置。

---

## 1. 技术路线决策（v2）

### 1.1 仓库关系

`dreamcomp` 把 `dream-recomp` 作为 **git subtree** 内置（`engine/`），固定 commit，并把每次引擎改动记入 `docs/engine-changes.md` 以便回馈上游。因此「选 dreamcomp」不等于「放弃 dream-recomp」，而是「引擎 + 移植层」。

| 组件 | 作用 | 选择 |
|---|---|---|
| `danielgomesvieira2000/dreamcomp` | 移植框架：hooks、设置、launcher、`dc.py`、审计、playbook | ✅ 底座 |
| `DreaXer/TheGreatRecomp` | 雷曼 2 的 port 仓库（配置 + 游戏内部知识 + 已有增强） | ✅ 起点 |
| `phobos665/dream-recomp` | 重编译器与运行时（含差分 oracle、7 阶段方法论） | ✅ 引擎来源，方法论来源 |
| `phobos665/Raymanian-2-recomp` | 雷曼 2 配置快照 + boot stack 诊断 | ⚠️ 仅作交叉参考 |
| `sp00nznet/dcrecomp` | 另一条 SH-4 重编译实现 | ⛔ 不作主力 |
| `rayman2-pc-sdl` | PC 版源码移植（含 `R2_DREAMCAST_LEVELS`） | ⚠️ 关卡数据参考 |

### 1.2 为什么 TheGreatRecomp 是最佳起点

1. **进度最靠前**：Phase 01 已到「gameplay reached」，22000 帧、0 未翻译/0 未映射；标题画面、VMU 菜单、新游戏、开场过场、牢房内可控。
2. **前端整合已完成**：走游戏自带 RESOLUTION 选项实现 16:9，21:9/32:9 超宽，过场黑边开关，五语言选择，分辨率写入 VMU 并在启动时恢复。
3. **拿到了最贵的逆向知识**：`docs/GAME-INTERNALS.md` 记录相机投影 `fn_0c037134`、屏幕到相机 `fn_0c036f00`、选项字段读取器等真实地址。
4. **底座有成品**：dreamcomp 上的 Soulcalibur 已完整可玩（4x 实时、2x 内部分辨率、32:9、4 人、震动、存档、贴图包），证明框架能走到可发布，而非只到能启动。
5. **工程卫生**：GPL-2.0、pre-commit 审计（禁止游戏数据入库）、`docs/engine-changes.md` 变更账本、`audit.py` 文档 lint。

### 1.3 接手前必须认清的三个缺口

| 缺口 | 现状 | 影响 |
|---|---|---|
| **无行为门禁** | 只有「0 未翻译/0 未映射」和脚本帧数；无 write-hash 闸门、无 Flycast 差分 oracle | 「没崩」≠「算对了」。任何增强都可能悄悄改变逻辑 |
| **音频空白** | Phase 02 未开始 | 雷曼 2 音频驱动未知，AICA 是引擎最弱环节 |
| **未手玩验证** | checkpoint 表自述「Not played by hand yet」 | 脚本帧数覆盖不到手感、判定、音画同步 |

### 1.4 已知硬骨头（继承）

- **Modifier volume 未实现**（渲染器能解码不绘制）。雷曼 2 若用它做阴影，画面会缺块。
- **半透明按 strip 排序**（硬件是 per-pixel），交叉半透明会错。
- **GD-ROM 流式读取 / CD 音轨** 不完整。
- **AICA 内部 DMA / MIDI** 未完成。

---

## 2. 阶段计划

> 工期按**单人、每周 10–15 小时**估算；全职除以 3。所有验收必须可被别人复现。

### 里程碑总览

| 里程碑 | 对应 dreamcomp 阶段 | 工期 | 交付物 |
|---|---|---|---|
| M0 复现 | Phase 00–01 | 1 周 | 本机跑出 22000 帧 + 手动玩到牢房 |
| **M1 建门禁** | Phase 01 收尾 | 1–2 周 | write-hash 闸门 + 25 个判定点 + Flycast 对比 |
| M2 音频 | Phase 02 | 3–6 周 | 音乐/音效/语音正确 |
| M3 全流程 | Phase 03 | 6–12 周 | 通关 + 存档跨平台互通 |
| M4 增强与对等 | Phase 04 | 4–8 周 | 逐项开关 + 与实机对等 |
| M5 发布 | — | 2–4 周 | 发布包 + 文档 + 法务声明 |
| **合计** | | **18–34 周** | |

---

### M0 复现（1 周）

**任务**

1. 环境：Windows 11 + VS2022 Build Tools + LLVM（clang-cl）+ CMake + Ninja + Python 3.10+ + Vulkan SDK。
2. 取仓库：
   ```powershell
   git clone https://github.com/danielgomesvieira2000/dreamcomp
   cd dreamcomp
   python tools/dc.py doctor
   python tools/dc.py deps
   git clone https://github.com/DreaXer/TheGreatRecomp ports/rayman2
   ```
3. 自备 dump（USA `17707N`，`.cue`/`.gdi`/`.chd`），`setup` 会校验 boot 的 SHA-1：
   ```powershell
   python tools/dc.py setup ports/rayman2 --disc "D:\discs\Rayman 2 (USA).cue"
   python tools/dc.py build ports/rayman2
   python tools/dc.py run   ports/rayman2 --window
   ```
4. 复现脚本化检查点：`dc.py shots`，帧号脚本参考 checkpoint 表（`start@600,a@1500,...,a@9000` 后每 1000 帧一次 `a`），跑到 22000 帧，确认 0 未翻译 / 0 未映射。
5. **手动玩**一遍：标题 → 新游戏 → 牢房，记录手感、判定、相机、音画是否正常。这一条是 M0 的核心，脚本替代不了。
6. 交叉参考 `Raymanian-2-recomp` 的 `rayman2.toml` 与 boot stack 笔记，核对地址与重定位是否一致。

**验收**：本机 22000 帧脚本结果与 TheGreatRecomp 的 checkpoint 一致；手动玩到牢房无异常；记录 `docs/PROGRESS.md` 第一版。

---

### M1 建门禁（1–2 周，最高优先级）

**任务**

1. 接通 write-hash：dream-recomp 的 `--write-hash` / `tools/regress/gate.py` 在 dreamcomp 的 vendored 引擎里是否可用需先确认；不可用则在 `dc.py` 里封装等价功能（同样 `--rtc-seed` 固定时钟、逐帧哈希）。
2. 建 **25 个判定点**（标题、每关入口/出口、各 Boss、最终战、每个迷你游戏），每个判定点录 Flycast 参考帧。
3. 建立「改动 → 10 分钟内判定行为是否变化」的流程；两个场景：启动路径 + 驱动到 gameplay 的路径。
4. 加一个渲染回归：`--screenshot-presented` 在关键帧的截图对比，以及 `textures N decoded / N failed` 计数。

**验收**：任意一次改动后能给出「哈希一致/不一致」的结论；25 个判定点全部可自动跑；文档化到别人能照做。

**纪律（来自 dream-recomp 的教训）**：先建门禁，再加 seed。一个让游戏跑更远但悄悄改变计算结果的 seed，比它替代的 fault 更糟。

---

### M2 音频（Phase 02，3–6 周）

**任务**

1. 先侦察：确认雷曼 2 的音乐是 ADX 流式、音序器还是 CD 音轨；查 dreamcomp 的 `engine-changes.md` 是否已有 AICA 相关改动。
2. 用 Soulcalibur 作为已知可用的音频参照，对比雷曼 2 的驱动调用差异。
3. 补 AICA 内部 DMA / MIDI（若需要）；补 GD-ROM streaming / CD audio（若需要）。
4. 音画同步：以 vblank 为基准测延迟。

**验收**：音乐、音效、语音与 Flycast 听感一致；无爆音、无节奏漂移；`--wav` 录制的波形与参考可对齐。

---

### M3 全流程（Phase 03，6–12 周）

**任务**

1. 关卡矩阵（进入 / 通关 / 画面 / 音频 / 存档），逐格推进。
2. 专项：DC 版改过的**最终战**、**迷你游戏**、四人秘籍、流式加载过场。
3. 每关用判定点回归，防止修一处坏一处。
4. 遇到 fault 按 dream-recomp 的方法论：`DREAM_STOP_ON_UNMAPPED` 找第一个错点 → `--interpret` 判断翻译错还是缺失 → `DREAM_INTERP_FUNCS` 二分 → seed / quarantine / 报上游。
5. 所有 quarantine 写注释、附证据、报上游；quarantine 不是修复。
6. **存档工作包 SAV-1 ～ SAV-6**（见 [SAVE-COMPAT](docs/SAVE-COMPAT.md)）：镜像 diff 工具 → 擦除/校验/RTC/落盘审计 → 导入导出 → 设置与存档分离 → 执行 S1–S10。**S2/S3 双向互通必须在进入最终战之前完成**，否则后续所有存档测试都不可信。

**验收**：关卡矩阵全绿；最终战与全部迷你游戏可完成；两小时连续游玩无崩溃。

---

### M4 增强与对等（Phase 04，4–8 周）

**任务**

1. 与实机/Flycast 的逐场景对等：手感、加速度、相机、判定、音画同步、过场触发、存档兼容。
2. 增强项逐项开关化（现有：宽屏、超宽、过场黑边、语言；待做：内部分辨率、帧率、纹理过滤），每项都要证明不改变逻辑。
3. 每项增强必须有对应的哈希证据。

**验收**：DoD 第 3、6 条勾选；增强项关闭时与基线逐帧哈希一致。

---

### M5 发布（2–4 周）

**任务**

1. Release 构建、性能（`--scale` 2/4）、内存与启动时间。
2. 打包与首次运行向导（选择自己的 dump 路径）。
3. 文档：构建指南、已知差异、贡献指南、法务声明。
4. 只发源码 + 配置；不发布游戏数据或预编译游戏 exe。

**验收**：第三方按文档从零复现构建；DoD 7 条全部勾选。

---

## 3. 验证体系（贯穿全程）

| 问题 | 工具 |
|---|---|
| 行为是否变了 | write-hash 闸门（逐帧、固定 `--rtc-seed`） |
| 是不是翻译器的问题 | `--interpret` |
| 是哪个函数 | `DREAM_INTERP_FUNCS=lo:hi` |
| 哪个场景坏了 | 25 个判定点 |
| 是否到达屏幕 | `--screenshot-presented` / `dc.py shots` |
| 纹理是否解码正常 | `textures N decoded, N failed` |
| 现在处于哪个阶段 | `docs/PROGRESS.md` + dreamcomp 的 phase 表 |

**两条纪律**

1. **先建门禁，再加种子。**
2. **能测量就别推理。**

---

## 4. 风险登记表

| # | 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|---|
| R1 | dreamcomp 无行为门禁，增强悄悄改逻辑 | 高 | 高 | M1 优先补；所有增强带哈希证据 |
| R2 | 单人维护（8 stars、20 open issues），引擎 commit 可能落后上游 | 高 | 中 | 读 `engine-changes.md` 评估偏差；必要时把 `engine/` 对齐上游 dream-recomp 并回馈 |
| R3 | 音频驱动未知，AICA 不完整 | 中 | 高 | M2 先侦察再动手；用 Soulcalibur 做参照 |
| R4 | Modifier volume 未实现（阴影） | 中 | 中 | M0 用抓帧统计确认是否使用；用则实现 stencil pass 或报上游 |
| R5 | 半透明交叉排序错误 | 中 | 低 | 先接受近似；关键场景再启用 per-pixel |
| R6 | 脚本 22000 帧 ≠ 正确 | 高 | 高 | M0 必须手动玩；M3 用判定点覆盖 |
| R7 | 与 Raymanian 项目结论冲突（同一 disc，地址应一致） | 低 | 低 | 交叉核对 `rayman2.toml`；不一致时以实测为准 |
| R8 | 法律（Ubisoft 仍在售 PC 版） | 低 | 高 | 只发源码与配置；BYO dump；商标声明 |
| R9 | 单人动力衰减 | 高 | 高 | 里程碑 ≤ 6 周；账本公开 |
| R10 | 存档不兼容（擦除语义/校验/游戏码/时间戳） | 中 | 高 | 以 Flycast 为 oracle 逐字节 diff 镜像；S2/S3 前置于 M3；实机验证标注为"尽力" |

---

## 5. 资源与投入

- **人力**：1 人（C++ / 逆向基础）。
- **时间**：17–32 周（10–15 h/周），约 200–400 小时。
- **硬件**：Windows PC，Vulkan 1.1+（核显可跑 `--scale 1`）；16 GB RAM；约 5 GB 磁盘。
- **软件**：全部开源，无授权费用。

---

## 6. 前 72 小时

```powershell
git clone https://github.com/danielgomesvieira2000/dreamcomp
cd dreamcomp
python tools/dc.py doctor
python tools/dc.py deps
git clone https://github.com/DreaXer/TheGreatRecomp ports/rayman2
python tools/dc.py setup ports/rayman2 --disc "D:\discs\Rayman 2 (USA).cue"
python tools/dc.py build ports/rayman2
python tools/dc.py run   ports/rayman2 --window
```

**第 72 小时应交付**：本机跑出 22000 帧的 report；手动玩到牢房的截图；`docs/PROGRESS.md`；对「write-hash 在 dreamcomp 里是否可用」的结论（决定 M1 的写法）。

---

## 7. 参考

- 底座：[dreamcomp](https://github.com/danielgomesvieira2000/dreamcomp)
- 起点：[TheGreatRecomp](https://github.com/DreaXer/TheGreatRecomp)
- 引擎与方法论：[dream-recomp](https://github.com/phobos665/dream-recomp)｜[bring-up 指南](https://github.com/phobos665/dream-recomp/blob/HEAD/docs/per-game-bring-up.md)｜[渲染器](https://github.com/phobos665/dream-recomp/blob/HEAD/docs/runtime-render.md)
- 交叉参考：[Raymanian-2-recomp](https://github.com/phobos665/Raymanian-2-recomp)｜[rayman2-pc-sdl](https://github.com/Torisutan/rayman2-pc-sdl)｜[Flycast](https://github.com/flyinghead/flycast)
- 配套文档：[SAVE-COMPAT](docs/SAVE-COMPAT.md)｜[ACCEPTANCE](docs/ACCEPTANCE.md)｜[M0-TASKS](docs/M0-TASKS.md)｜[知识手册](rayman2-port-primer.md)
- 榜单：[recomp.board](https://recomp.fyi/game/rayman-2-the-great-escape-dreamcast)
