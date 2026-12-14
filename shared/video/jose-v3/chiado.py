# procura chiado (ruido branco) no comeco e no fim de cada narracao
import subprocess, sys, os
import numpy as np
D = os.path.dirname(os.path.abspath(__file__))
SR = 24000
for p in sys.argv[1:]:
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(D, p), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                                     capture_output=True, check=True).stdout, np.float32)
    n = int(SR * 0.05)
    out = []
    for i in range(0, len(a) - n, n):
        x = a[i:i + n]
        rms = 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
        s = np.abs(np.fft.rfft(x * np.hanning(n))) ** 2 + 1e-12
        flat = np.exp(np.log(s).mean()) / s.mean()
        out.append((i / SR, rms, flat))
    dur = len(a) / SR
    f = lambda l: ' '.join('%.2f:%d/%.2f' % (t, r, fl) for t, r, fl in l)
    print(p, 'dur %.2f' % dur)
    print('  ini', f(out[:10]))
    print('  fim', f(out[-14:]))
    bad = [(round(t, 2), int(r), round(float(fl), 2)) for t, r, fl in out if fl > 0.25 and r > -35]
    print('  ruido', bad[:30])
