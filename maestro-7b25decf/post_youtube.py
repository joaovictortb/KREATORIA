#!/usr/bin/env python3
"""
Postar vídeos no YouTube automaticamente
Controla o Chrome já aberto e logado via Selenium
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time
import os

# Vídeos a postar
videos = [
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_jose_vertical.mp4",
        "title": "José do Egito (Parte 1 de 3)",
        "description": "Gênesis 37:1-11\n\nA história de José começa com seus sonhos e o amor especial do pai Jacó...\n\nInscreva-se no canal!"
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_reflexao_vertical.mp4",
        "title": "Reflexão Diária",
        "description": "Uma reflexão para sua vida hoje. Que Deus abençoe você.\n\nInscreva-se no canal!"
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_salmo91_vertical.mp4",
        "title": "Salmo 91 - Proteção Divina",
        "description": "Salmo 91:1-2\n\nO Senhor é nosso refúgio e fortaleza.\n\nInscreva-se no canal!"
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p1\jonas_parte1_vertical_v11.mp4",
        "title": "Jonas foge de Deus (Parte 1 de 5)",
        "description": "Jonas 1:1-3\n\nA história de Jonas e sua fuga de Deus. Próxima parte em breve!\n\nInscreva-se no canal!"
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p2\jonas_parte2_vertical_semmusica.mp4",
        "title": "Jonas é engolido (Parte 2 de 5)",
        "description": "Jonas 1:17\n\nJonas é lançado ao mar e engolido por um grande peixe.\n\nInscreva-se no canal!"
    }
]

def conectar_chrome():
    """Conecta ao Chrome já aberto"""
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

    driver = webdriver.Chrome(options=chrome_options)
    return driver

def postar_video(driver, video_info):
    """Posta um vídeo no YouTube"""
    try:
        print(f"📹 Postando: {video_info['title']}")

        # Navega para upload
        driver.get("https://studio.youtube.com/videos/upload")
        time.sleep(3)

        # Encontra input de arquivo
        file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
        file_input.send_keys(os.path.abspath(video_info['file']))

        time.sleep(5)  # Aguarda upload começar

        # Preenche título
        title_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "title"))
        )
        title_input.clear()
        title_input.send_keys(video_info['title'])

        # Preenche descrição
        desc_input = driver.find_element(By.NAME, "description")
        desc_input.clear()
        desc_input.send_keys(video_info['description'])

        time.sleep(2)

        # Próximo botão
        next_btn = driver.find_element(By.ID, "next-button")
        next_btn.click()

        time.sleep(2)

        # Próximo novamente (para pular a seção de público)
        next_btn = driver.find_element(By.ID, "next-button")
        next_btn.click()

        time.sleep(2)

        # Publicar
        publish_btn = driver.find_element(By.ID, "publish-button")
        publish_btn.click()

        print(f"✅ Publicado: {video_info['title']}")
        time.sleep(5)

        return True
    except Exception as e:
        print(f"❌ Erro ao postar {video_info['title']}: {e}")
        return False

def main():
    print("🚀 Iniciando postagem automática...")

    try:
        driver = conectar_chrome()
        print("✅ Conectado ao Chrome")

        postados = 0
        for video in videos:
            if postar_video(driver, video):
                postados += 1
            time.sleep(3)

        print(f"\n📊 Resultado: {postados}/{len(videos)} vídeos postados")
        driver.quit()

    except Exception as e:
        print(f"Erro fatal: {e}")

if __name__ == "__main__":
    main()
