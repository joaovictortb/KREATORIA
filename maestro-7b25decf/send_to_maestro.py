#!/usr/bin/env python3
"""
Envia mensagem pro Maestro automaticamente via agentes.chat
"""

import pyperclip
import time
import subprocess
import os

# Texto a enviar
message = """Postar 5 vídeos YouTube + Facebook AGORA:

1. José do Egito (Parte 1 de 3)
   Arquivo: D:\\agentes\\os-xilas\\studio-1445b283\\reencontro\\out\\reencontro_jose_vertical.mp4
   Título: José do Egito (Parte 1 de 3)
   Descrição: Gênesis 37:1-11

2. Reflexão Diária
   Arquivo: D:\\agentes\\os-xilas\\studio-1445b283\\reencontro\\out\\reencontro_reflexao_vertical.mp4
   Título: Reflexão Diária
   Descrição: Uma reflexão para sua vida hoje

3. Salmo 91 - Proteção Divina
   Arquivo: D:\\agentes\\os-xilas\\studio-1445b283\\reencontro\\out\\reencontro_salmo91_vertical.mp4
   Título: Salmo 91 - Proteção Divina
   Descrição: Salmo 91:1-2

4. Jonas foge de Deus (Parte 1 de 5)
   Arquivo: D:\\agentes\\os-xilas\\studio-1445b283\\reencontro\\jonas\\p1\\jonas_parte1_vertical_v11.mp4
   Título: Jonas foge de Deus (Parte 1 de 5)
   Descrição: Jonas 1:1-3

5. Jonas é engolido (Parte 2 de 5)
   Arquivo: D:\\agentes\\os-xilas\\studio-1445b283\\reencontro\\jonas\\p2\\jonas_parte2_vertical_semmusica.mp4
   Título: Jonas é engolido (Parte 2 de 5)
   Descrição: Jonas 1:17

Postar em: YouTube Shorts (vertical) + Facebook Reels (horizontal)
Urgência: HOJE"""

def enviar_maestro():
    print("🚀 Enviando mensagem pro Maestro...")

    # Copiar texto pro clipboard
    pyperclip.copy(message)
    print("✅ Texto copiado pro clipboard")

    # Aguardar agentes.chat estar em foco
    time.sleep(1)

    # Pressionar Ctrl+V para colar
    subprocess.run(['powershell', '-Command', 'Add-Type -A System.Windows.Forms;[System.Windows.Forms.SendKeys]::SendWait("^v")'], check=False)
    print("✅ Texto colado")

    # Aguardar colagem processar
    time.sleep(1)

    # Pressionar Enter para enviar
    subprocess.run(['powershell', '-Command', 'Add-Type -A System.Windows.Forms;[System.Windows.Forms.SendKeys]::SendWait("~")'], check=False)
    print("✅ Mensagem enviada pro Maestro!")

    print("\n📊 Status:")
    print("- 5 vídeos para postar")
    print("- YouTube Shorts + Facebook Reels")
    print("- Aguardando resposta do Maestro...")

if __name__ == "__main__":
    try:
        # Instalar pyperclip se não tiver
        try:
            import pyperclip
        except ImportError:
            print("Instalando pyperclip...")
            subprocess.run(['pip', 'install', 'pyperclip', '-q'], check=True)
            import pyperclip

        enviar_maestro()
    except Exception as e:
        print(f"❌ Erro: {e}")
