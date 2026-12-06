# analyze_wav.py - summarize a recorded WAV: level, silence, and level over time
import math
import struct
import sys
import wave

path = sys.argv[1]
w = wave.open(path, "rb")
sr = w.getframerate()
ch = w.getnchannels()
n = w.getnframes()
sw = w.getsampwidth()
raw = w.readframes(n)
print("file=%s channels=%d rate=%d width=%d frames=%d duration=%.2fs"
      % (path, ch, sr, sw, n, n / sr if sr else 0))

if sw != 2:
    print("only 16-bit supported")
    sys.exit(0)

s = struct.unpack("<%dh" % (len(raw) // 2), raw)
frames = len(s) // ch
peak = max(abs(x) for x in s) if s else 0
rms = math.sqrt(sum(x * x for x in s) / len(s)) if s else 0
silent = sum(1 for i in range(0, len(s), ch) if all(abs(s[i + c]) < 32 for c in range(ch)))
print("peak=%d (%.1f dBFS)  rms=%.0f (%.1f dBFS)  silent_frames=%.1f%%"
      % (peak, 20 * math.log10(peak / 32768) if peak else -999,
         rms, 20 * math.log10(rms / 32768) if rms else -999,
         100.0 * silent / frames if frames else 0))

win = sr  # one second
print("per-second RMS (dBFS):")
line = []
for start in range(0, frames, win):
    chunk = s[start * ch:(start + win) * ch]
    if not chunk:
        break
    r = math.sqrt(sum(x * x for x in chunk) / len(chunk))
    db = 20 * math.log10(r / 32768) if r > 0 else -999
    line.append("%.0f" % db if db > -99 else "-inf")
    if len(line) == 20:
        print("  " + " ".join(line))
        line = []
if line:
    print("  " + " ".join(line))
