# GymFlow (@appgymflow)

Mesmo robô da Rodtech (`robo/publicar.py`), lendo `gymflow/posts.json`.

- **Feed** (`tipo: feed`): 1 imagem ou carrossel, 1080x1350.
- **Reels** (`tipo: reels`): vídeo .mp4 1080x1920 enviado direto para a Meta. O robô busca uma
  música no catálogo liberado pela Meta (API de áudio do Instagram) com os termos de `musica.buscas`;
  se não achar nenhuma, publica sem música.
- **Story** (`tipo: story`): imagem 1080x1920. A API não permite stickers (link, enquete, música).

Token: Secret `GF_IG_ACCESS_TOKEN` (token da página GymFlow). Sem ele, o passo do GymFlow só avisa e não faz nada.

Gerar as artes de novo: `python3 gymflow/social.py gymflow/midia` (precisa de Playwright e ffmpeg).
O conteúdo fica em `gymflow/conteudo.py`; depois de mudar, recrie o `posts.json`.
