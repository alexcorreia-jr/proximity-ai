# Proximity AI
Detecção de pessoas e objetos pela câmera do navegador, com rastreamento, distância estimada e alertas.
Stack: FastAPI, YOLOv8 nano, OpenCV, WebSocket e JavaScript puro.

## Instalação no CachyOS
```bash
sudo pacman -S --needed git uv
uv venv --python 3.12
source .venv/bin/activate.fish   # bash/zsh: source .venv/bin/activate
uv pip install -r requirements.txt
uvicorn backend.main:app --ws-max-size 1100000
```
Abra http://localhost:8000. O modelo é baixado no primeiro uso (precisa de internet).

## Docker
`docker compose up --build`

## Testes
`python -m pytest`

## Usar no celular
A câmera exige HTTPS fora do localhost. Na rede local, com `ADMIN_TOKEN` definido:
```bash
sudo pacman -S --needed mkcert
mkcert -install
mkcert -cert-file cert.pem -key-file key.pem SEU_IP
env ADMIN_TOKEN=troque-isto uvicorn backend.main:app --host 0.0.0.0 --ssl-certfile cert.pem --ssl-keyfile key.pem
```
O celular precisa confiar na CA do mkcert (arquivo rootCA.pem, veja `mkcert -CAROOT`).

## Limitações
A distância usa o modelo pinhole com alturas médias: varia com postura, corte na borda e lente. Calibre pelo painel.
Classes sem altura de referência aparecem sem distância. Não use como sistema de segurança.

## Próximos passos
Profundidade monocular, gráficos, exportação de relatórios e perfis.

## Publicar no GitHub
```bash
git init && git add . && git commit -m "feat: versão inicial do Proximity AI"
git branch -M main
git remote add origin git@github.com:SEU_USUARIO/proximity-ai.git
git push -u origin main
```
Confira que `.env` e `*.pem` não foram incluídos. O Ultralytics usa licença AGPL-3.0: considere isso ao escolher a sua.
