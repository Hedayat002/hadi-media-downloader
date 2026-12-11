"""Generate the original synthetic fixture used by the test suite."""
import subprocess
import sys
from pathlib import Path

target = Path(sys.argv[1]).resolve()
target.parent.mkdir(parents=True, exist_ok=True)
subprocess.run([
    "ffmpeg", "-y", "-v", "error", "-filter_threads", "1",
    "-f", "lavfi", "-i", "testsrc2=size=854x480:rate=24",
    "-f", "lavfi", "-i", "sine=frequency=520:sample_rate=48000",
    "-t", "2", "-c:v", "libx264", "-threads:v", "2", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-metadata", "title=Hadi Test Clip", "-metadata", "artist=Hadi Media Test",
    str(target),
], check=True)
