# API (Swagger em /docs)
Com ADMIN_TOKEN definido, rotas marcadas com * exigem o header `X-Admin-Token`.

| Método | Rota | Função |
|---|---|---|
| GET | /api/health | Saúde do serviço |
| GET | /api/cameras | Informa que a enumeração é no cliente |
| POST * | /api/monitoring/start, /stop | Liga e desliga o processamento |
| GET | /api/monitoring/status | Estado e conexões |
| GET * | /api/detections | Últimas detecções e eventos |
| GET, PUT * | /api/settings | Lê e altera os ajustes |

## WebSocket /ws/detect
1. Se houver ADMIN_TOKEN, envie-o como primeira mensagem de texto.
2. Envie um JPEG binário e aguarde a resposta antes do próximo.
3. Resposta: `{detections, width, height, events}` ou `{error}`.

Estado, eventos e ajustes ficam em memória e são globais: o projeto é para um único usuário e um único processo.
