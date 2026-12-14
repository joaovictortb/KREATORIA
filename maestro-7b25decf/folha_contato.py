from PIL import Image, ImageDraw

SRC = "C:/Users/João/agentes/os-xilas/shared/video/jose-v3/img/"
OUT = "C:/Users/João/agentes/os-xilas/maestro-7b25decf/"

for prefix, (w, h), cols in (("v", (260, 380), 7), ("h", (448, 256), 4)):
    rows = (26 + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), "black")
    d = ImageDraw.Draw(sheet)
    for i in range(26):
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(Image.open(SRC + "%s%02d.png" % (prefix, i)).convert("RGB").resize((w, h)), (x, y))
        d.rectangle([x, y, x + 34, y + 18], fill="black")
        d.text((x + 6, y + 4), "%02d" % i, fill="yellow")
    sheet.save(OUT + "folha_%s.jpg" % prefix, quality=85)
print("ok")
