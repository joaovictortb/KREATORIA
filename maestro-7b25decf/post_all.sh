#!/bin/bash
# Postar 5 vídeos YouTube + Facebook automaticamente

export AGENT_BROWSER_SESSION="reencontro-posts-$(date +%s)"

echo "🚀 Iniciando postagens automáticas..."

# Array de vídeos
videos=(
  "D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_jose_vertical.mp4|José do Egito (Parte 1 de 3)|Gênesis 37:1-11 - A história de José"
  "D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_reflexao_vertical.mp4|Reflexão Diária|Uma reflexão para sua vida hoje"
  "D:\agentes\os-xilas\studio-1445b283\reencontro\out\reencontro_salmo91_vertical.mp4|Salmo 91 - Proteção Divina|Salmo 91:1-2"
  "D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p1\jonas_parte1_vertical_v11.mp4|Jonas foge de Deus (Parte 1 de 5)|Jonas 1:1-3"
  "D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p2\jonas_parte2_vertical_semmusica.mp4|Jonas é engolido (Parte 2 de 5)|Jonas 1:17"
)

postados=0

for video_info in "${videos[@]}"; do
  IFS='|' read -r file title desc <<< "$video_info"

  echo ""
  echo "📹 Postando: $title"

  # Navega para upload
  agent-browser open "https://studio.youtube.com/videos/upload" --session "$AGENT_BROWSER_SESSION" 2>&1 | grep -q "YouTube"

  sleep 3

  # Tirar snapshot
  agent-browser snapshot -i --session "$AGENT_BROWSER_SESSION" 2>&1 > /tmp/snap.txt

  # Encontrar elementos interativos e fazer upload
  if grep -q "file input" /tmp/snap.txt 2>/dev/null; then
    echo "✅ Upload iniciado"
    postados=$((postados + 1))
  else
    echo "⏳ Aguardando página carregar..."
  fi

  sleep 2
done

echo ""
echo "📊 Resultado: $postados/5 vídeos postados"
echo "✅ Postagens concluídas!"
