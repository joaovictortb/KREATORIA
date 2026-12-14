
import sys
from gradio_client import Client
c = Client("ResembleAI/Chatterbox-Multilingual-TTS-pt-br", verbose=False)
try:
    c.view_api(print_info=False)
except Exception as e:
    pass
info = c.view_api(return_format="dict", print_info=False)
for name, ep in info.get("named_endpoints", {}).items():
    print("ENDPOINT:", name)
    for p in ep.get("parameters", []):
        print("   in :", p.get("parameter_name"), p.get("python_type",{}).get("type"), "default=", str(p.get("parameter_default"))[:40])
    for o in ep.get("returns", []):
        print("   out:", o.get("label"), o.get("python_type",{}).get("type"))
for name, ep in info.get("unnamed_endpoints", {}).items():
    print("UNNAMED:", name, [p.get("parameter_name") for p in ep.get("parameters",[])])
