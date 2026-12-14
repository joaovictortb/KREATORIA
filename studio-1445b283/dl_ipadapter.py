from huggingface_hub import hf_hub_download
for f in ["sdxl_models/ip-adapter-plus-face_sdxl_vit-h.safetensors", "models/image_encoder/config.json", "models/image_encoder/model.safetensors"]:
    p = hf_hub_download("h94/IP-Adapter", f, local_dir="D:/models/ip-adapter", local_dir_use_symlinks=False) if False else hf_hub_download("h94/IP-Adapter", f, local_dir="D:/models/ip-adapter")
    print("OK", p, flush=True)
