# Rotas saindo de Marte

Site estático (GitHub Pages) com as rotas VFR já traçadas saindo do Campo de Marte: mapa de satélite, pontos com altitude, rumo e frequência, câmeras ao vivo, METAR/TAF, Windy, links de NOTAM e arquivos GPX (NexAtlas), KML e FPL.

Material de preparação, não oficial. Não substitui AIC, ROTAER, cartas, NOTAM, meteorologia oficial nem o plano de voo.

## Acrescentar uma rota
1. Gere o HTML da rota no mesmo modelo das outras (com o bloco `<script id="d">`) e o GPX.
2. Acrescente uma linha em `ROUTES` em `tools/build_routes.py`.
3. Rode `python3 tools/build_routes.py` dentro desta pasta (com os HTMLs na pasta acima) e envie os arquivos.
Câmeras: o jeito de cada uma aparecer (vídeo embutido ou link) fica em `data/cams.js`.
