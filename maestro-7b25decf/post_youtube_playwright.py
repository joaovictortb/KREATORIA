#!/usr/bin/env python3
"""
Postar vídeos YouTube com Playwright - VISÍVEL
Você vê agentes postando em tempo real
"""

import asyncio
from playwright.async_api import async_playwright
import os
import time

videos = [
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_jose_vertical.mp4",
        "title": "José do Egito (Parte 1 de 3)",
        "description": "Gênesis 37:1-11\n\nA história de José começa com seus sonhos..."
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_reflexao_vertical.mp4",
        "title": "Reflexão Diária",
        "description": "Uma reflexão para sua vida hoje. Que Deus abençoe você."
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_salmo91_vertical.mp4",
        "title": "Salmo 91 - Proteção Divina",
        "description": "Salmo 91:1-2\n\nO Senhor é nosso refúgio e fortaleza."
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p1\jonas_parte1_vertical_v11.mp4",
        "title": "Jonas foge de Deus (Parte 1 de 5)",
        "description": "Jonas 1:1-3\n\nA história de Jonas e sua fuga de Deus."
    },
    {
        "file": r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p2\jonas_parte2_vertical_semmusica.mp4",
        "title": "Jonas é engolido (Parte 2 de 5)",
        "description": "Jonas 1:17\n\nJonas é lançado ao mar e engolido por um peixe."
    }
]

async def postar_videos():
    async with async_playwright() as p:
        # Abre Chrome VISÍVEL
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        await page.goto("https://studio.youtube.com")
        await page.wait_for_load_state("networkidle")

        postados = 0
        for video in videos:
            try:
                print(f"📹 Postando: {video['title']}")

                # Upload
                await page.goto("https://studio.youtube.com/videos/upload")
                await page.wait_for_load_state("networkidle")

                # Encontra input file e envia arquivo
                file_input = await page.query_selector("input[type='file']")
                await file_input.set_input_files(video['file'])

                await page.wait_for_timeout(3000)

                # Preenche título
                await page.fill("input[name='title']", video['title'])
                await page.wait_for_timeout(1000)

                # Preenche descrição
                await page.fill("textarea[name='description']", video['description'])
                await page.wait_for_timeout(1000)

                # Clica Próximo
                await page.click("#next-button")
                await page.wait_for_timeout(2000)

                # Clica Próximo novamente
                await page.click("#next-button")
                await page.wait_for_timeout(2000)

                # Publica
                await page.click("#publish-button")
                await page.wait_for_timeout(5000)

                print(f"✅ Publicado: {video['title']}")
                postados += 1

            except Exception as e:
                print(f"❌ Erro: {e}")

        print(f"\n📊 {postados}/{len(videos)} vídeos postados!")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(postar_videos())
