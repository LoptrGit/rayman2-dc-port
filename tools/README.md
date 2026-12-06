# 辅助脚本

| 脚本 | 用途 |
|---|---|
| `vmu_tool.py` | 列出/格式化/修复 Dreamcast VMU 卡（128 KB，256×512B）；`repair` 会重建 FAT 链 |
| `vmu_verify.py` | 结构校验：FAT 链、目录链、块重叠 |
| `analyze_wav.py` | 录音分析（峰值/RMS/时长），用于验证音频输出 |

用法：

```
python vmu_tool.py list  path\to\card.bin
python vmu_tool.py repair raw.bin fixed.bin
python vmu_verify.py path\to\card.bin
python analyze_wav.py path\to\recording.wav
```

这些脚本不包含任何游戏数据，只处理你提供的卡镜像/录音。