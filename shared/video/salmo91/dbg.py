import os, subprocess, sys
import numpy as np
D = os.path.dirname(os.path.abspath(__file__))
SR = 24000
for n in (1, 8):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(D, 'voz_raw', 'v%02d.mp3' % n), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                                     capture_output=True, check=True).stdout, np.float32)
    r = [int(20 * np.log10(np.sqrt((a[i:i + 240] ** 2).mean()) + 1e-9)) for i in range(0, len(a) - 239, 240)]
    print(n, len(a) / SR, r[-60:])
