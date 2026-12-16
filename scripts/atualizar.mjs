// Atualiza docs/dados/taxas.json com:
//  - taxas de CDB, RDB, LCI e LCA publicadas por cada instituição nos dados abertos do Open Finance Brasil
//  - CDI, Selic, meta Selic, IPCA 12 meses e TR do Banco Central (SGS)
// Roda no GitHub Actions uma vez por dia. Node 20+, sem dependências.
import { writeFile, mkdir } from 'node:fs/promises';

const DIRETORIO = 'https://data.directory.openbankingbrasil.org.br/participants';
const FAMILIA = 'opendata-investments_bank-fixed-incomes';
const SGS = { cdi: 4389, selicOver: 1178, metaSelic: 432, ipca12m: 13522, tr: 7811 };
const TIMEOUT = 30000;
// faixas plausíveis por indexador, para descartar valores claramente errados publicados (ex.: 0% ou 2% do CDI)
const PLAUSIVEL = { CDI: [0.5, 2.0], DI: [0.5, 2.0], SELIC: [0.5, 2.0], PRE_FIXADO: [0.02, 0.4], IPCA: [0, 0.2] };

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function getJSON(url, tentativas = 2) {
  let ultimo;
  for (let i = 0; i < tentativas; i++) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(TIMEOUT), headers: { accept: 'application/json' } });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return await r.json();
    } catch (e) {
      const c = e.cause;
      ultimo = new Error([e.message, c?.code, c?.message].filter(Boolean).join(' | '));
      await sleep(2000);
    }
  }
  throw ultimo;
}

function hojeBR() {
  const d = new Date(Date.now() - 3 * 3600e3);
  return `${String(d.getUTCDate()).padStart(2, '0')}/${String(d.getUTCMonth() + 1).padStart(2, '0')}/${d.getUTCFullYear()}`;
}

async function serie(cod) {
  // meta Selic é publicada com datas futuras: pega o valor vigente hoje
  const hoje = hojeBR();
  const ini = new Date(Date.now() - 400 * 864e5);
  const dIni = `${String(ini.getUTCDate()).padStart(2, '0')}/${String(ini.getUTCMonth() + 1).padStart(2, '0')}/${ini.getUTCFullYear()}`;
  const url = `https://api.bcb.gov.br/dados/serie/bcdata.sgs.${cod}/dados?formato=json&dataInicial=${dIni}&dataFinal=${hoje}`;
  const arr = await getJSON(url, 3);
  const u = arr[arr.length - 1];
  return { valor: +u.valor, data: u.data, serie: cod, fonte: `Banco Central, SGS ${cod}` };
}

// mediana da faixa onde a metade das operações é alcançada
function taxaTipica(dist) {
  const p = (dist?.prices || []).map(x => ({ v: +x.value, w: +x.operationRate }));
  const tot = p.reduce((s, x) => s + x.w, 0);
  if (!p.length || !(tot > 0)) return null;
  let acc = 0;
  for (const x of p) { acc += x.w / tot; if (acc >= 0.5) return x.v; }
  return p[p.length - 1].v;
}

async function endpoints() {
  const parts = await getJSON(DIRETORIO, 3);
  const out = new Map();
  for (const org of parts) {
    for (const as of org.AuthorisationServers || []) {
      for (const res of as.ApiResources || []) {
        if (res.ApiFamilyType !== FAMILIA) continue;
        for (const ep of res.ApiDiscoveryEndpoints || []) {
          const url = ep.ApiEndpoint;
          if (!url || out.has(url)) continue;
          out.set(url, { url, organizacao: org.RegisteredName || org.OrganisationName, marca: as.CustomerFriendlyName || org.OrganisationName });
        }
      }
    }
  }
  return [...out.values()];
}

async function produtos(ep) {
  const itens = [];
  let pagina = 1, total = 1;
  do {
    const sep = ep.url.includes('?') ? '&' : '?';
    const j = await getJSON(`${ep.url}${sep}page=${pagina}&page-size=1000`, 3);
    itens.push(...(j.data || []));
    total = Math.min(+(j.meta?.totalPages) || 1, 50);
    pagina++;
  } while (pagina <= total);
  return itens;
}

const NUM = s => (s == null || s === '' ? null : +s);
function normaliza(it) {
  const idx = it.index || {}, ir = idx.issueRemunerationRate || {}, c = it.investmentConditions || {};
  return {
    tipo: it.investmentType,
    indexador: idx.indexer,
    emissor: it.issuerInstitutionName,
    marca: it.participant?.brand || it.participant?.name,
    publico: it.targetAudience,
    tipica: taxaTipica(ir),
    minima: NUM(ir.minimum),
    maxima: NUM(ir.maximum),
    vencimento: c.expirationPeriod,
    carencia: c.gracePeriod,
    resgate: c.redemptionTerm,
    minimo: NUM(c.minimumAmount?.value ?? c.minimumAmount),
  };
}

const geradoEm = new Date().toISOString();
const indicadores = {};
for (const [k, cod] of Object.entries(SGS)) {
  try { indicadores[k] = await serie(cod); } catch (e) { indicadores[k] = { erro: String(e.message || e), serie: cod }; }
}

const eps = await endpoints();
const instituicoes = [], erros = [];
const fila = [...eps];
async function trabalhador() {
  while (fila.length) {
    const ep = fila.shift();
    try {
      const brutos = (await produtos(ep)).map(normaliza).filter(p => p.publico === 'PESSOA_NATURAL' && p.tipica != null);
      const faixa = PLAUSIVEL;
      const validos = brutos.filter(p => { const f = faixa[p.indexador]; return !f || (p.tipica >= f[0] && p.tipica <= f[1]); });
      // por combinação de produto, fica só a de maior taxa típica (com o emissor dela)
      const melhor = new Map();
      for (const p of validos) {
        const k = [p.tipo, p.indexador, p.vencimento, p.resgate].join('|');
        if (!melhor.has(k) || p.tipica > melhor.get(k).tipica) melhor.set(k, p);
      }
      const its = [...melhor.values()].map(({ publico, marca, ...r }) => r);
      if (its.length) instituicoes.push({ marca: ep.marca, organizacao: ep.organizacao, endpoint: ep.url, totalPublicado: brutos.length, descartados: brutos.length - validos.length, produtos: its });
      else erros.push({ marca: ep.marca, endpoint: ep.url, erro: 'sem produtos para pessoa física com taxa' });
    } catch (e) {
      erros.push({ marca: ep.marca, endpoint: ep.url, erro: String(e.message || e) });
    }
  }
}
await Promise.all(Array.from({ length: 8 }, trabalhador));
instituicoes.sort((a, b) => a.marca.localeCompare(b.marca, 'pt-BR'));
// instituições do mesmo grupo às vezes publicam exatamente os mesmos dados: mantém uma só
const vistos = new Set();
const unicas = instituicoes.filter(i => { const k = JSON.stringify(i.produtos); if (vistos.has(k)) return false; vistos.add(k); return true; });
instituicoes.length = 0; instituicoes.push(...unicas);

const saida = {
  geradoEm,
  fonte: 'Open Finance Brasil, dados abertos de investimentos (renda fixa bancária), e Banco Central (SGS)',
  diretorio: DIRETORIO,
  endpointsEncontrados: eps.length,
  indicadores,
  instituicoes,
  erros,
};
await mkdir('docs/dados', { recursive: true });
await writeFile('docs/dados/taxas.json', JSON.stringify(saida));
console.log(`endpoints: ${eps.length} | com dados: ${instituicoes.length} | erros: ${erros.length}`);
for (const e of erros) console.log('  falhou:', e.marca, '-', e.erro);
