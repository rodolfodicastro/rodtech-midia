/**
 * Painel Rodtech: manda as exportações do Instagram (Google Drive) para o painel, cada conta no seu negócio.
 *
 * O Instagram cria no Drive uma pasta "meta-..." com uma subpasta por conta e por dia
 * (instagram-CONTA-AAAA-MM-DD-.../connections/followers_and_following/).
 * A primeira exportação traz tudo; as diárias trazem só o que mudou.
 *
 * Instalação: propriedade do script SENHA_PAINEL = senha principal do painel;
 * acionador de tempo a cada 6 horas para conferirSeguidores.
 */
const PAINEL = 'https://www.rodtech.com.br/api/prospeccao';
// conta do Instagram (só letras e números) -> negócio no painel
const CONTAS = { lucrastudio: 'lucra', appgymflow: 'gymflow', rodtechti: 'rodtech' };
const POR_VEZ = 60;  // o painel aceita até 60 exportações por pedido
// o que já foi enviado fica em uma propriedade por negócio e por mês (cada valor tem limite de 9 KB)
const ehEnviadas = chave => chave === 'EXPORTACOES_ENVIADAS' || chave.indexOf('ENV_') === 0;

function lerItens(arquivo) {
  const dados = JSON.parse(arquivo.getBlob().getDataAsString('UTF-8'));
  const lista = Array.isArray(dados) ? dados
    : (dados.relationships_followers || dados.relationships_following || Object.keys(dados).map(k => dados[k]).find(Array.isArray) || []);
  const out = [];
  lista.forEach(it => {
    const d = (it.string_list_data && it.string_list_data[0]) || {};
    const nome = d.value || it.title || String(d.href || '').replace(/\/+$/, '').split('/').pop();
    if (nome) out.push([nome, d.timestamp || 0]);
  });
  return out;
}

/** Sobe até a pasta instagram-CONTA-AAAA-MM-DD e diz de qual negócio e de que dia é. */
function origemDaPasta(pasta) {
  let p = pasta;
  for (let i = 0; i < 5 && p; i++) {
    const m = p.getName().match(/^instagram-(.+?)-(\d{4}-\d{2}-\d{2})/i);
    if (m) return { conta: m[1], negocio: CONTAS[m[1].toLowerCase().replace(/[^a-z0-9]/g, '')] || null, data: m[2] };
    const pais = p.getParents();
    p = pais.hasNext() ? pais.next() : null;
  }
  return { conta: null, negocio: null, data: null };
}

function lerExportacao(pasta, data) {
  const ig = { seguidores: [], seguindo: [], deixei_de_seguir: [], completo: false, data };
  const arquivos = pasta.getFiles();
  while (arquivos.hasNext()) {
    const f = arquivos.next(), nome = f.getName();
    if (/^followers(_\d+)?\.json$/.test(nome)) ig.seguidores = ig.seguidores.concat(lerItens(f));
    else if (nome === 'following.json') ig.seguindo = ig.seguindo.concat(lerItens(f));
    else if (nome === 'recently_unfollowed_profiles.json') { ig.deixei_de_seguir = lerItens(f); ig.completo = true; }
    else if (nome === 'pending_follow_requests.json') ig.completo = true;
  }
  return ig;
}

function conferirSeguidores() {
  const props = PropertiesService.getScriptProperties();
  const senha = props.getProperty('SENHA_PAINEL');
  if (!senha) throw new Error('Falta a propriedade SENHA_PAINEL nas configurações do projeto.');
  const todas = props.getProperties();
  const feitas = new Set();
  Object.keys(todas).filter(ehEnviadas).forEach(k => JSON.parse(todas[k] || '[]').forEach(id => feitas.add(id)));

  const porNegocio = {};
  const it = DriveApp.searchFolders("title = 'followers_and_following' and trashed = false");
  while (it.hasNext()) {
    const pasta = it.next();
    if (feitas.has(pasta.getId())) continue;
    const origem = origemDaPasta(pasta);
    if (!origem.negocio) { console.log('Pasta ignorada (conta desconhecida): ' + origem.conta); continue; }
    (porNegocio[origem.negocio] = porNegocio[origem.negocio] || []).push({ pasta, data: origem.data, criada: pasta.getDateCreated().getTime() });
  }
  if (!Object.keys(porNegocio).length) { console.log('Nenhuma exportação nova.'); return; }

  const erros = [];
  Object.keys(porNegocio).forEach(negocio => {
    const pastas = porNegocio[negocio].sort((a, b) => a.data.localeCompare(b.data) || a.criada - b.criada).slice(0, POR_VEZ);
    const lote = [], ids = [];
    pastas.forEach(({ pasta, data }) => {
      const ig = lerExportacao(pasta, data);
      if (ig.seguidores.length || ig.seguindo.length || ig.deixei_de_seguir.length) lote.push(ig);
      ids.push({ id: pasta.getId(), mes: data.slice(0, 7) });
    });
    if (lote.length) {
      const r = UrlFetchApp.fetch(PAINEL, {
        method: 'post', contentType: 'application/json', muteHttpExceptions: true,
        headers: { 'x-calendario-key': senha },
        payload: JSON.stringify({ negocio, exportacoes: lote, origem: 'drive' }),
      });
      if (r.getResponseCode() !== 200) { erros.push(negocio + ': ' + r.getResponseCode() + ' ' + r.getContentText().slice(0, 200)); return; }
      console.log(negocio + ': ' + r.getContentText());
    }
    ids.forEach(({ id, mes }) => {
      const k = 'ENV_' + negocio + '_' + mes;
      props.setProperty(k, JSON.stringify(JSON.parse(props.getProperty(k) || '[]').concat(id)));
    });
  });
  if (erros.length) throw new Error(erros.join(' | '));
}

/** Manda tudo de novo (use só se o painel perder os dados). */
function reenviarTudo() {
  const props = PropertiesService.getScriptProperties();
  Object.keys(props.getProperties()).filter(ehEnviadas).forEach(k => props.deleteProperty(k));
  conferirSeguidores();
}
