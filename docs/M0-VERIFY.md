# M0 验证记录

日期：2026-12-06　状态：**ROM 验证通过，移植版已在本机构建并运行**

---

## 1. 光盘验证

| 项 | 实测值 | 期望值 | 结果 |
|---|---|---|---|
| 文件 | Redump cue + 3 轨（Track1 MODE1/2352，Track2 AUDIO，Track3 MODE1/2352） | 同 | ✓ |
| 硬件 ID | `SEGA SEGAKATANA` | 同 | ✓ |
| 设备 | `D97E GD-ROM1/1` | GD-ROM | ✓ |
| 区域 | ` U `（USA） | USA | ✓ |
| 产品码 | `17707N` | `17707N` | ✓ |
| 版本 | `V1.003` | `V1.003` | ✓ |
| 日期 | `20000222` | 2000-02-22 | ✓ |
| 启动文件 | `1ST_READ.BIN` | 同 | ✓ |
| 启动文件大小 | 935,648 字节 | 935,648 | ✓ |
| 启动文件 SHA-1 | `0bee95a8c55d3b22f363c6ac35205540b2710c7d` | 同 | **✓ 完全匹配** |

文件系统：`RAYMAN_2_THE_GREAT_ESCAPE`，根目录绝对 LBA 45020，共 932 个条目，数据布局为 `DCDATA/<关卡>/{DAT,TEX,TMP,INFO.LOG}`（例如 `ASTRO_00`、`BAST_09`、`BATAM_10`）。

**结论：这是两个上游项目测量时使用的那张盘，可以放心在其上继续。**

---

## 2. 构建

本机没有 MSVC / Windows SDK / Vulkan SDK，使用工作区内的便携工具链：

| 组件 | 版本 | 位置 |
|---|---|---|
| GCC（MinGW-w64 UCRT） | 16.2.0 | `work/toolchain/mingw/mingw64` |
| CMake | 4.5.1 | `work/toolchain/py/cmake/data/bin` |
| Ninja | 1.13.2 | `work/toolchain/py/ninja-1.13.2.data/scripts` |

配置：headless（`DREAM_RENDERER=OFF`、`DREAMCOMP_FRONTEND=OFF`、`DREAM_BUILD_TESTS=OFF`），`DREAM_DEV_INTERPRETER=ON`。

### 为 GCC 做的 4 处本地修改（未提交）

| 文件 | 问题 | 修改 |
|---|---|---|
| `engine/runtime/boot/boot_main.cpp` | `<thread>` 只在渲染器开关内包含，GCC 不隐式引入 | 顶层无条件 `#include <thread>` |
| 同上 | `g_game_thread_cycles` 定义在 `#ifdef DREAM_WITH_RENDERER` 内，但被无条件使用 | 关闭渲染器时补一个 0 初值定义 |
| 同上 | `dream::render::vk::default_bindings_path()` 在崩溃处理器中无条件调用 | 用 `#ifdef DREAM_WITH_RENDERER` 保护 |
| `cmake/DreamcompPort.cmake` | 无 DLL 时 `cmake -E copy_if_different` 参数为空，构建后步骤失败 | 仅在有渲染器 target 时执行 |

### 翻译统计

```
coverage: 636324 of 754028 bytes decoded (84.4%)
rayman2: 5034 functions, 344140 instructions, 27 not lowered,
         40955 FP runtime branches, 30 switch tables
4 条 relocation 全部 100% 解码
5 个 hook 绑定成功：project_camera / unproject / set_resolution / boot_reset / read_option_field
```

产物：`work/build/game/rayman2-recomp.exe`（22.9 MB）。

---

## 3. 运行结果

命令：

```powershell
work\build\game\rayman2-recomp.exe --config rayman2.toml --disc "<cue>" `
  --no-audio --rtc-seed 1 --max-seconds 380 `
  --press "start@600,a@1500,...,a@21500"
```

| 指标 | 结果 |
|---|---|
| guest 时间 / 帧数 | 380 s / **22,778 帧** |
| **未翻译调用目标** | **0** |
| **未映射内存访问** | **0** |
| 运行速度 | 8.0x 实时（headless） |
| GD-ROM | 正常读盘（20 s 内 4,996 扇区） |
| PVR | 706,097 TA 块、754 次 list init、375 次渲染 |
| Maple | 手柄轮询、记忆卡读写正常 |
| AICA | ARM7 运行、混合器输出正常（headless 无声音播放） |

与上游 TheGreatRecomp 记录的 22000 帧检查点一致。

---

## 4. 存档（VMU）验证

### 4.1 卡的真相

`vmu_save_A1.bin` **是合法卡**，但根块在**第 255 块**（不是第 0 块）。首版分析曾误判为"未格式化"，已纠正。

| 结构 | 位置 |
|---|---|
| 根/系统块 | 块 255（`0xFF`），开头 16 字节 `0x55` |
| FAT | 块 254 |
| 目录 | 块 253 → 241（32 字节/项，从块 253 向下增长） |
| 用户数据 | 块 0–199 |

原卡问题：目录项存在，但 FAT 未标记该存档占用的块（`FAT[198/199] = 0xFFFC`），链断了。已用 `work/vmu_tool.py` 修复为 `199→198→END`。

### 4.2 槽位名

存档文件名格式为 **`RAYMAN_2.XXX`**，其中 `XXX` 是**玩家自己输入的 3 个字符**（游戏内命名）。因此：

- 默认名 `RAYMAN_2.AAA` 不是固定标识；
- 用户提供的 `RAYMAN_2.MAR` 是合法槽位名（"MAR"）；
- 游戏通过枚举目录项识别所有 `RAYMAN_2.*` 存档。

### 4.3 实测行为

| 场景 | 结果 |
|---|---|
| 卡被识别 | 报告 `memory card ...: formatted` |
| 游戏读卡 | 24–26 次块读、1 次 media-info |
| 游戏写卡 | 新建存档 `RAYMAN_2.AAA`（块 197/196），FAT/根块同步更新 |
| 原存档 | `RAYMAN_2.MAR` 保持不变 |
| 时间戳 | 由模拟 RTC 写入 BCD；`--rtc-seed 1` 会得到 1970 年，去掉该参数即用宿主时间 |

**尚未验证**：游戏是否成功加载了 `MAR` 槽位的内容。脚本输入走的是"新游戏"，因此两次运行都新建了 `AAA`。需要菜单导航到读档界面或带渲染截图才能确认。这是下一步。

---

## 5. 复现步骤

```powershell
# 1) 构建
$env:PATH = "<workspace>\work\toolchain\mingw\mingw64\bin;$env:PATH"
$env:TMP = "<workspace>\work\tmp"; $env:TEMP = $env:TMP
<workspace>\work\toolchain\py\cmake\data\bin\cmake.exe --build work\build --target rayman2_boot -j 8

# 2) 运行（headless）
cd work\repos\rayman2-port\game
..\..\..\build\game\rayman2-recomp.exe --config rayman2.toml --disc "<cue>" --no-audio --max-seconds 20
```

---

## 6. 音频（SDL3，2026-12-06）

接入 SDL3 3.4.18（MinGW 开发包），配置输出 `dream::audio: SDL3 playback enabled`。

60 秒录制（`--wav`）：

| 指标 | 结果 |
|---|---|
| 格式 | 44.1 kHz 立体声，2,646,088 帧 = 60.0 s |
| 首次出声 | 第 7 秒（启动画面之后） |
| RMS | −16.5 dBFS（另一段 −17.4） |
| 峰值 | 0 dBFS，仅 40/5,290,000 样本满刻度（可忽略） |
| 静音比例 | 16–21% |
| 立体声相关 | 0.63（带输入）/ 0.77（无输入） |
| 主频点 | 221 / 331 / 442 Hz（A3–E4–A4 和声） |

AICA 报告：ARM7 运行、117k–127k 次通道写、273 次 key-on、8 通道激活、79–84% 样本非静音。

**结论：音乐与音效通道已工作，且是有调性的音乐内容，不是噪声。** 尚未与实机/Flycast 做听感对比。

部署注意：`SDL3.dll` 与 MinGW 运行库（`libstdc++-6.dll`、`libgcc_s_seh-1.dll`、`libwinpthread-1.dll`）需与 exe 同目录，或静态链接。

---

## 7. 读档验证（视觉确认，2026-12-06）

为了拿到画面，另建了带渲染器的构建（`work/build-render`）。本机没有 Vulkan SDK，用自建工具链补齐：

- Vulkan 头文件：`KhronosGroup/Vulkan-Headers`
- 链接：直接对 `C:\Windows\System32\vulkan-1.dll`（本机 RTX 4060，Vulkan 1.4.303）
- `glslc`：源码构建 `glslang`，再用 `work/toolchain/glslc` 的兼容壳把 SPIR-V 转成 `-mfmt=c` 格式

操作路径（`--press`）：标题 → `start@600` → VMU 选择 A1 → `a@1300` → "MAKE JUMP PACK OPERATIONAL?" 选 NO → `b@1700` → 主菜单选 LOAD → `down@2400` → `a@2600` → 选中存档 → `a@2900`。

结果：

| 画面 | 证据 | 内容 |
|---|---|---|
| 读档菜单 | `work/evidence/load_menu.png` | **MAR 99.9% 28/12 10:26**（槽位名、完成度、时间戳全部来自原平台存档） |
| 读档成功 | `work/evidence/loaded_ok.png` | **THE GAME HAS BEEN LOADED SUCCESSFULLY** |
| 载入后画面 | `work/evidence/hub_99pct.png` | 门之大厅（Hall of Doors），99.9% 的后期进度 |

运行指标：0 未翻译调用、0 未映射访问；存档卡全程未被写入新存档（`RAYMAN_2.MAR` 原样保留）。

**结论：原平台存档在移植版中被完整识别、显示并载入，读档路径端到端打通。**

---

## 8. 草地变紫蓝色 bug（2026-12-06，已定位并修复）

用户回报：游戏中的草地/地面显示成大片紫蓝色平面。

用 F11 捕获帧（`capture-005.*`）离线分析：

| 观察 | 数据 |
|---|---|
| 地面多边形 | list 0，`tcw=0x880a43b8`，128×128 RGB565 草地纹理，解码平均色 (41,137,86) 绿色——**纹理正确** |
| 同一批三角形 | 又在 **list 2（半透明）** 出现，`tcw=0xa0050000`，**64×64 bump map**，UV=(7.5,4.5) 平铺 |
| 该 pass 的 TSP | `src=ONE, dst=SRC_ALPHA`（加法混合），shading=2，fog=3 |
| 着色器 | 只有 decal/modulate 四种模式，**没有 bump 光照** |

**根因**：Dreamcast 的 bump map 存的是法线/光照数据，不是颜色。游戏把地形画两遍——第一遍草地纹理，第二遍用 bump map 做加法光照。渲染器没有 bump 着色，把法线数据当颜色加上去，整片地面变成蓝紫色。

**修复**：`renderer.cpp` 的 `draw()` 里跳过 TCW 像素格式 = 4（bump）的多边形。

**验证**：用 `dream_render_view` 重放同一捕获帧（修复前 738 个多边形 → 修复后 674 个，跳过 64 个 bump 多边形），地面恢复为绿色草地。截图 `work/evidence/cap005.png`（修复前）与 `work/evidence/view_fixed.png`（修复后）。

**bump 光照（同日实现）**：按 Flycast 的公式补上了光照——纹理按 4444 解出两组 4 位角度（法线），顶点 offset 色作为光向量，算出高光 alpha，再按 shading 2 混入底色。离线重放同一帧：与"跳过 bump"版相比平均差异 1.66/255、最大 37，差异集中在草地和水面，呈现预期的高光波纹（`work/evidence/bump_diff.png`），不再是整片纯色。

---

## 9. 离线安装（装一次，之后不用镜像）

静态重编译只把代码编进 exe，资源（约 1 GB 的关卡/纹理/音频）仍在光盘上。为此新增：

- `--install DIR`：遍历 ISO9660，把每个文件解包到 `DIR/files/`，写 `manifest.txt`（轨道表、文件 LBA/大小）、`meta.bin`（PVD/目录/IP.BIN 等元数据扇区）、`audio.bin`（CD 音轨）
- `--data DIR`：`SparseDisc` 把游戏运行时按 FAD 发出的读请求映射回这些文件；不再打开任何镜像

实测：

| 项 | 结果 |
|---|---|
| 安装量 | 932 个文件 / 966 MB / 元数据 940 KB / 音轨 1.17 MB |
| 无镜像启动 | 把光盘目录改名后运行，8 s / 479 帧，0 未翻译、0 未映射 |
| 60 s 对照 | 与光盘运行同为 3596 帧、0/0，录音 RMS 相同 |
| 包体积 | 8.7 MB（不含 data；data 由玩家自己解包） |

---

## 10. 下一步

1. **验证读档**：用 `--press` 导航到读档界面，确认 `MAR` 槽位被读取；或装上 Vulkan SDK 后用 `--window --screenshot-at` 直接看画面。
2. **补齐 27 条未降低指令**与 84.4% 覆盖率之外的区段（进关卡后可能暴露）。
3. **音频**：headless 已运行 ARM7/混合器，接入 SDL3 后验证音乐/音效。
4. **存档兼容**：把 `vmu_tool.py` 扩展为正式的导入/导出工具（`.VMS` ↔ 卡镜像），并加入 S1–S10 验证。
