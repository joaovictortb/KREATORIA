from PIL import Image
D = r"C:\Users\João\agentes\os-xilas\shared\imagens"
n = ['fil_b0', 'fil_b1', 'fil_b2', 'fil_b3a', 'fil_b3b', 'fil_b4']
s = Image.new('RGB', (6 * 320, 468))
for i, k in enumerate(n):
    s.paste(Image.open(D + r"\sdxl\cenas\%s.png" % k).convert("RGB").resize((320, 468)), (i * 320, 0))
s.save(D + r"\_fil_sheet.png")
