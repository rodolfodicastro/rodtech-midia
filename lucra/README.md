# Lucra Studio (@lucrastudio)

Mesmo robô da Rodtech (`robo/publicar.py`), lendo `lucra/posts.json`. Usa o token do usuário do sistema
"Robo Publicacao" (Secret `IG_ACCESS_TOKEN`), que não expira e já tem acesso ao Instagram do Lucra.

- **Feed**: 1 imagem ou carrossel, 1080x1350.
- **Reels**: vídeo 1080x1920; o robô tenta anexar uma música liberada pela Meta (`musica.buscas`).
- **Story**: imagem 1080x1920, 3 por dia (manhã, "post novo" 30 min depois do post do dia, e noite).

As artes seguem o manual da marca (repositório monanails, `docs/marca`): fundo lavanda clara,
Fraunces nos títulos, DM Sans no texto, menta só para o que sobra.

Refazer tudo:

```bash
python3 lucra/social.py lucra/midia        # artes e vídeos (Playwright + ffmpeg)
python3 lucra/montar_posts.py              # posts.json (mantém o status do que já foi publicado)
```

O conteúdo fica em `lucra/conteudo.py`. Para pausar o Lucra, mude `robo_ativo` para `false` em `lucra/posts.json`.
