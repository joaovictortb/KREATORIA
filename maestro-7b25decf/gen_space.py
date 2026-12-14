
import sys, json
from gradio_client import Client
c = Client("ResembleAI/Chatterbox-Multilingual-TTS-pt-br", verbose=False)
txt = "Antes sede uns para com os outros benignos, perdoando-vos uns aos outros, como tambem Deus vos perdoou em Cristo. Efesios, capitulo quatro, versiculo trinta e dois."
out = c.predict(text_input=txt, audio_prompt_path_input=None, exaggeration_input=0.5, temperature_input=0.8, seed_num_input=0, cfgw_input=0.5, api_name="/generate_tts_audio")
print("SAIDA:", out)
