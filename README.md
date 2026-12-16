# Raio-X da Renda Fixa — Thrive

Comparador 3D de CDB, LCI e LCA de todos os bancos que publicam taxas nos dados abertos do Open Finance Brasil.

- `docs/` — o site (GitHub Pages: Settings → Pages → Branch `main`, pasta `/docs`).
- `docs/dados/taxas.json` — gerado todo dia pela rotina `.github/workflows/atualizar.yml` (6h de Brasília).
- `scripts/atualizar.mjs` — lê o diretório de participantes do Open Finance, consulta `opendata-investments/v1/bank-fixed-incomes` de cada instituição e as séries do Banco Central (CDI 4389, Selic over 1178, meta Selic 432, IPCA 12m 13522, TR 7811).
- `blender/` — base 3D (moeda e pedestal) e o script que gera os modelos.

Para rodar na hora: aba Actions → "Atualizar taxas" → Run workflow.
