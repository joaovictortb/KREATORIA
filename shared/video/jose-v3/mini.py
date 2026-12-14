from PIL import Image, ImageDraw
import glob, os, subprocess
codes = ['02b', '03b', '03d', '04a', '10c', '02c']
rows = [sorted(glob.glob('cand/v_%s_*.png' % c)) for c in codes]
n = max(map(len, rows))
im = Image.new('RGB', (200 * n, 292 * len(rows)))
d = ImageDraw.Draw(im)
for r, row in enumerate(rows):
    for i, p in enumerate(row):
        im.paste(Image.open(p).resize((200, 292)), (i * 200, r * 292))
        d.rectangle([i * 200, r * 292, i * 200 + 90, r * 292 + 14], fill=0)
        d.text((i * 200 + 3, r * 292 + 2), os.path.basename(p)[2:-4], fill=(255, 255, 0))
im.save('sheets/mini.jpg', quality=80)
for i in range(1, 14):
    p = 'voz/v%02d.mp3' % i
    print(i, subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip())
