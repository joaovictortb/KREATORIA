import os, re, ast, sys
os.environ["HF_HUB_OFFLINE"]="1"; os.environ["HF_HUB_CACHE"]=r"D:\caches\hf\hub"
src=open(sys.argv[1],encoding="utf-8").read()
neg=ast.literal_eval(re.search(r"NEG_BASE = (\(.*?\))\nFMT",src,re.S).group(1))
from transformers import CLIPTokenizer
t=CLIPTokenizer.from_pretrained(sys.argv[2])
x=t.tokenize(neg); print(len(x)); print("cortado:",t.convert_tokens_to_string(x[75:]))
