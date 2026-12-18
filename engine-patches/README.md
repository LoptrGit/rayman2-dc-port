# 引擎改动补丁

`engine-changes.patch` 是对 [dreamcomp](https://github.com/DreaXer/dreamcomp) 的改动，
基于 **`rayman2` 分支的 `af722fb`**。

## 应用

```bat
git clone -b rayman2 https://github.com/DreaXer/dreamcomp.git port/dreamcomp
git -C port/dreamcomp checkout af722fb
git -C port/dreamcomp apply ..\engine-patches\engine-changes.patch
git -C port/dreamcomp submodule update --init --recursive
```

补丁**不包含** `engine/third_party/libchdr` 的子模块指针变化；应用后按需
`git submodule update --init --recursive` 即可。

## 改动一览

| 文件 | 作用 |
|---|---|
| `engine/runtime/include/.../gdrom/sparse_disc.h`、`engine/runtime/src/gdrom/sparse_disc.cpp` | 新增：安装数据盘。`--install DIR` 遍历 ISO9660 写出 `manifest.txt` / `meta.bin` / `audio.bin` / `files/`；`--data DIR` 用 `SparseDisc` 把游戏按 FAD 的读取映射回这些文件，不再打开任何镜像 |
| `engine/runtime/boot/boot_main.cpp` | `--install` / `--data` 接入；`--vmu` 可重复 + `--vmu-dir DIR`（多卡 A1–D1，有卡的口补手柄）；MinGW 可移植性修复（`<thread>`、`g_game_thread_cycles` 回退、默认按键文件保护） |
| `engine/runtime/CMakeLists.txt` | 编译 `sparse_disc.cpp` |
| `engine/render/src/vk/renderer.cpp` | bump 通道识别（TCW 像素格式 4）并默认跳过；纹理解码失败 120 帧后重试并记录日志 |
| `engine/render/shaders/geometry.frag` | `DREAM_BUMP=1` 时的实验性 bump 光照（从法线贴图算高光） |
| `engine/render/src/texture.cpp` | bump 贴图按 4444 正确解码（此前是常量色） |
| `engine/render/include/.../texture_cache.h`、`engine/render/src/vk/texture_cache.cpp` | 纹理失败重试所需的缓存接口 |
| `src/core.cpp`（dreamcomp 层） | 无参数双击 exe 时自动补 `--window` 和 `--data` / `--disc` / `--vmu`（用 exe 旁的 `data/`、`disc/`、`saves/`），不再依赖 `.cmd` 包装；窗口模式在给了 `--vmu-dir` 时不再自动补默认卡 |
| `cmake/DreamcompPort.cmake` | 仅在目标存在时拷贝 DLL，避免 MinGW 无渲染器构建失败 |
| `engine/render/src/framebuffer.cpp`、`engine/render/include/dream/render/framebuffer.h`、`engine/render/tests/test_framebuffer.cpp`、`engine/runtime/include/dream/runtime/mem/dc_memory.h`、`engine/runtime/boot/boot_main.cpp` | 帧缓冲按 32 位 VRAM 视图解码/写回；客人写过的显示缓冲保持为呈现源，直到渲染器再次画进同一缓冲。修复开机 Ubisoft logo、标题图、LOADING 条与螺旋过渡全黑 |
| `engine/render/include/.../input_menu.h`、`engine/render/src/input_menu.cpp`、`engine/runtime/include/.../host_ext.h`、`engine/runtime/boot/boot_main.cpp`、`src/core.cpp` | 设置页 + 控制器页：语言/过场黑边/分辨率/画面比例/HUD 布局/全屏/震动/音量/音频限幅/控制器；滚动、固定页脚、按行数/语言自适应字号；`HostControls` 增加读取、写入、应用、保存设置；设置改动即时写入 `settings.ini` |
| `engine/render/include/.../ui_text.h`、`engine/render/src/ui_text.cpp`、`ui_text_strings.inc`、`cjk_font.h/.cpp`、`overlay.cpp`、`overlay.h`、`tools/gen_cjk_font.py`、`third_party/unifont/README.md` | UTF-8 文本 + 16×16 CJK 字库（GNU Unifont 16.0.04，GPLv2+ 字体嵌入例外）；`tr()` 中英表；中文 Windows 默认中文，语言行/`ui_language` 可切换；中英文行高与宽度自适应 |
| `engine/runtime/src/maple/maple.cpp`、`engine/runtime/include/.../maple.h`、`engine/runtime/tests/test_memcard.cpp` | VMU `Get Media Info`：有 `0x55` 格式标记但 `total_size != 0xFF` 的卡按未格式化返回标准几何（与 Flycast 一致），不写卡；修复 VMS/VMI 转换卡“空闲块不足”而无法读档 |
| `engine/runtime/boot/boot_main.cpp` | RTC 默认加本地时区/DST 偏移（Flycast `GetRTC_now` 公式），VMU 时间戳与本地/Flycast 一致；`--rtc-seed` 保持原始值 |
| `engine/runtime/include/.../dc_memory.h`、`engine/runtime/boot/boot_main.cpp` | 客人写显示缓冲按 4KB 视图块记录；present 把客人块合成到最近渲染帧上，TA + CPU 混合帧不再整帧替换/丢层 |

## 验证记录

- 0.23（2026-12-08）：设置菜单中英文截图；`dream_render_tests` 97/97、`dream_runtime_tests` 76/76；原始 MAR 卡（根区几何为 0）在 VMU 选择不再报空闲块不足并成功载入；补丁在 af722fb 工作树 `git apply --check` 通过。
- 启动与过渡（0.22，2026-12-08）：默认窗口运行；第 48–246 帧显示 Ubi Soft logo 与标题图，第 1360 帧螺旋 + LOADING，1420 帧后加载画面。引擎单元测试 dream_render_tests 96/96、dream_runtime_tests 75/75。
- 无盘运行：安装 USA 光盘（932 个文件 / 966 MB / 元数据 940 KB / 音轨 1.17 MB），
  把光盘目录改名后仍能启动并跑 60 秒，与有盘运行同为 3596 帧、0 未翻译 / 0 未映射
- 多卡：两张卡同时挂载，游戏对两张都发起块读取，并在第二张上执行了跳跳包配置
- bump：同一捕获帧对比，跳过 bump 与开启光照有 458,816 个像素差异，跳过版本恢复地形纹理
- 0.25（2026-12-09）：逐像素半透明在 6 张 F11 抓帧上 `DREAM_OIT_REVERSE` 反序插入零字节差异；
  与条带排序差 0.09-0.16 平均差（1-7% 像素，集中在交叠处）；标题页峰值 5.2 M 片元、0 帧超限，
  与条带排序 mean abs 0.067（修复前该画面缺失整层）；4000 帧峰值 8.46 M、0 超限；1720 帧 OIT 与
  `DREAM_NO_OIT=1` 同为 28.41 s；窗口路径回放 capture-000 与 v0.24 发布镜像逐字节一致（MD5
  `2A1D87D44BF126B07C1A42C026256906`）。补丁在 af722fb 工作树 `git apply --check` 通过，48 个文件中
  47 个与 `23937a7` 逐字节一致（不含有意排除的 `libchdr` 子模块指针）。Engine:
  `dream_render_tests` 97/97、`dream_runtime_tests` 76/76；300 帧与 4000 帧运行均 0 未翻译 / 0 未映射
- 0.24（2026-12-09）：`dream_render_tests` 97/97、`dream_runtime_tests` 76/76；300 帧运行 0 未翻译 / 0 未映射；
  同一抓帧 bump 开/关 734 vs 722 个多边形、14.2% 像素有差异（开启后更暗更平）；
  补丁在 af722fb 工作树 `git apply --check` 通过，应用后 39 个文件与 f7a93ae 逐字节一致
  （不含补丁有意排除的 `libchdr` 子模块指针）

- 0.26（2026-12-11）：插帧与逐像素半透明同时开启，4000 帧 @120 从 110.9 s 降到 68.97 s
  （0 dropped / 0 underruns，fps=60 为 68.71 s）；`fps` 60->120->60 往返切换重建交换链并恢复
  插帧；设置卡片 960x540、8 行、27 px 微软雅黑，边框 (255,202,10)->(255,31,195)；双击不再
  创建控制台（PE subsystem 2）。补丁在 af722fb 工作树 `git apply --check` 通过，应用后除
  `engine/third_party/libchdr` 子模块指针外与 `dcb339f` 逐字节一致。Engine：
  `dream_render_tests` 99/99（203,973 断言）、`dream_runtime_tests` 76/76；300 帧 0 未翻译 /
  0 未映射；capture-000 回放 MD5 `2A1D87D44BF126B07C1A42C026256906`。

## 0.24 的追加改动（2026-12-09）

同一次补丁里只多下面这一项，其余与 0.23 相同：

| 文件 | 作用 |
|---|---|
| `engine/render/src/vk/renderer.cpp`、`engine/render/include/.../vk/renderer.h`、`engine/render/shaders/geometry.frag` | 平面着色：PCW bit 1 清空的多边形（地形 bump 通道）取三角形最后一个顶点的颜色与 offset 颜色，用 `TRIANGLE_LIST` 展开；bump 通道默认开启（`DREAM_NO_BUMP=1` 回退），bump 多边形跳过逐顶点雾 |
| `engine/render/src/view_main.cpp` | `dream_render_view` 从抓帧的 `.regs` 补 `shadow_scale` / fog / autosort，并打印要绘制的帧区域 |

`v0.24` 的发布包就是用本补丁 + `port/` 构建的（exe 内嵌版本 0.24.0）。

## 0.25 的追加改动（2026-12-09）

在 0.24 之上：逐像素半透明，以及为它做的深度测试与缓冲自适应；插帧因此默认关闭。

| 文件 | 作用 |
|---|---|
| `engine/render/src/vk/renderer.cpp`、`engine/render/include/.../vk/renderer.h`、`engine/render/shaders/geometry_oit.frag`、`oit_resolve.vert`、`oit_resolve.frag` | 半透明列表进逐像素 A-buffer（16 字节记录，照 Flycast 的 Vulkan 后端），全屏 resolve 按每个片元自己的 TSP 因子由远到近合成；`DREAM_NO_OIT=1` / `DREAM_OIT=0` 回退按条带排序 |
| `engine/render/src/vk/offscreen.cpp`、`engine/render/include/.../vk/offscreen.h` | A-buffer 每帧量测用量（随帧拷回的 4 字节游标）并按需扩容，上限为显存最大堆的 1/8、最多 512 MB；到上限时退回条带排序而不是丢弃溢出的层；`DREAM_OIT_FRAGMENTS` 设起始值、`DREAM_OIT_CEILING` 设上限 |
| `engine/render/src/vk/offscreen.cpp`（resolve 前的深度比较） | 片元写 `gl_FragDepth` 并入库都在深度测试之前，被不透明几何挡住的半透明层会被错误叠加（同帧亮度 +60%）；resolve 自己按不透明 pass 留下的深度剔除，共面地形 bump 仍按 `GREATER_EQUAL` 通过 |
| `engine/render/src/view_main.cpp` | `dream_render_view --offscreen` 回放游戏真实的多 pass 路径（含逐像素排序）；不带 `--offscreen` 时提示该路径为条带排序 |
| `engine/runtime/boot/boot_main.cpp`、`src/core.cpp`（dreamcomp 层） | 插帧默认关（`fps` 默认 `60`），逐像素半透明开启时拒绝插帧并说明恢复方式；启动头与运行摘要打印半透明模式、缓冲容量、峰值与超限帧数 |
| `tools/build-steps.ps1`、`docs/TOOLS.md` | 沙箱内 ninja 建不了子进程管道时，按 `ninja -n -v` 的命令行逐条回放构建 |

`v0.25` 的发布包就是用本补丁 + `port/` 构建的（exe 内嵌版本 0.25.0）。

插帧与逐像素半透明在 0.25 里互斥，原因是合成帧走条带排序、真实帧走逐像素排序，144 Hz 下两者
交替会造成标题界面半透明闪烁。需要插帧时：`DREAM_NO_OIT=1`，并把 `fps` 设为 `120`。
0.26 起不再互斥：插帧时 present 自动改为 `IMMEDIATE`，真实帧与合成帧共用同一套逐像素排序。

## 0.26 的追加改动（2026-12-11）

在 0.25 之上：插帧与逐像素半透明共存、帧率往返切换、设置界面重做、无控制台窗口。

| 文件 | 作用 |
|---|---|
| `engine/render/src/vk/window.cpp`、`engine/render/include/.../vk/window.h`、`engine/runtime/boot/boot_main.cpp` | 插帧期间自动改用 `IMMEDIATE` present（显式 `--present-mode` 仍优先，交换链在模式变化时重建）；`fps` 在 60/120 之间往返切换不再丢失插帧（`Renderer::release_oit_target` 归还 a-buffer 的 resolve 槽位）；插帧 target 不再每帧回读主机；计数器统计上屏的帧 |
| `engine/render/src/input_menu.cpp`、`engine/render/include/.../input_menu.h`、`engine/render/src/system_font.cpp`（新增）、`engine/render/include/.../system_font.h`（新增）、`engine/render/CMakeLists.txt` | 设置卡片重做：画面 3/4 的 16:9、真实圆角、橙->紫满饱和描边、黑色微软雅黑（GDI 从系统已装字体取，不打包字体；非 Windows 或无该字体时回退位图字体）；设置与控制器两个横向页签（Tab 或手柄右肩）；颜色仍从玩家光盘里的雷曼图片取 |
| `engine/render/src/ui_text_strings.inc`、`engine/runtime/boot/boot_main.cpp` | 页签与提示文案；`DREAM_MENU_AT=N` / `DREAM_MENU_PAGE=controller` 无键盘截图钩子 |
| `engine/render/src/gif.cpp`（新增）、`engine/render/include/.../gif.h`（新增）、`engine/render/tests/test_gif.cpp`（新增）、`engine/render/src/input_menu.cpp`、`engine/runtime/boot/boot_main.cpp` | GIF 解码器（首帧、全局/局部调色板、透明、隔行、子块链，截断报错）；菜单从光盘的 `files/PWBROWSER/*.GIF` 读 logo 与配色，仓库不含任何游戏美术 |

`v0.26` 的发布包就是用本补丁 + `port/` 构建的（exe 内嵌版本 0.26.0）。

## 0.27 的追加改动（2026-12-17）

音频爆音修复：sink 自己做 44.1 kHz 到设备原生率的转换，SDL 频率比恒 1；队列按毫秒控制、开流前预填、退出淡出。

| 文件 | 作用 |
|---|---|
| `engine/audio/include/dream/audio/rate_convert.h`（新增） | 24 抽头 windowed-sinc 多相插值器（4096 相位、连续小数相位）；真实音乐残余 -53.0 dB（SDL ratio 1.005 为 -41.2 dB） |
| `engine/audio/include/dream/audio/sink.h`、`engine/audio/src/sdl_sink.cpp` | 按设备原生率开流；预填 100 ms；目标 100 ms / 高水位 400 ms 按毫秒折算；双窗口平均控制器（slow 192 块≈2.2 s、gain 0.02、dead_zone 1%、修正死区 min_change 0.05%；fast 16 块应急 <0.65 / >1.35 倍目标、gain 0.08、上限 2%）；20 ms 余弦淡出并等队列播完；`Sink::ratio` 记录转换器真实 correction |
| `engine/audio/CMakeLists.txt`、`engine/audio/tests/test_rate_convert.cpp`（新增） | `dream_audio_tests`（19 项检查）+ CTest `audio.resampler` |

`v0.27` 的发布包就是用本补丁 + `port/` 构建的（exe 内嵌版本 0.27.0；`-DDREAMCOMP_FRONTEND=OFF`，与 0.26 相同，无 RmlUi 启动器）。

验证（2026-12-17）：`dream_render_tests` 99/99、`dream_runtime_tests` 76/76、`dream_audio_tests` 19/19；300 帧 0 未翻译 / 0 未映射；capture-000 回放 MD5 `2A1D87D44BF126B07C1A42C026256906`；sink 套件全过（real 20 s 稳态 ratio 0.9991–1.0002 pp 0.0012；hitch 2.56 s 回填、ratio min 0.9800）；60 s 真机 0 dropped / 0 underruns，稳态 ratio 0.9992–1.0002（pp 0.0010）、队列 3234–5702；1200 帧磁盘抓包 0 dropped / 0 underruns、零值缺口 0、mixer 0 clicks；Flycast 2.7 对照相关 0.9310、RMS +0.48 dB、>12 kHz +0.15 dB、削顶 6 样本（0.0011%）vs 0，5/5 PASS。
