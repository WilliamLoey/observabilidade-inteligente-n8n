// A IA sugere, o código decide: valida cada campo, aplica regras de negócio e calcula o SLA.
const dados = $('Enriquecer Endereço').first().json;
const cfg   = $('Configuração').first().json;
const ent   = $input.first().json || {};

const CATEGORIAS  = ['financeiro', 'tecnico', 'comercial', 'outros'];
const PRIORIDADES = ['critica', 'alta', 'media', 'baixa'];
const SENTIMENTOS = ['positivo', 'neutro', 'negativo'];
const SLA = { critica: 2, alta: 8, media: 24, baixa: 72 };

let ia = null;
let ia_status = 'ok';
let ia_erro = '';
if (ent.ia_bruto === null) { ia_status = 'falha'; ia_erro = ent.ia_erro || 'agente indisponível'; }
else if (ent.output && typeof ent.output === 'object') ia = ent.output;
else {
  try { ia = JSON.parse(String(ent.output || '').replace(/```json|```/g, '')); }
  catch (e) { ia_status = 'falha'; ia_erro = 'resposta da IA não é JSON válido'; }
}

const norm = (v) => String(v || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').trim();
let categoria  = ia && CATEGORIAS.includes(norm(ia.categoria))   ? norm(ia.categoria)   : 'outros';
let prioridade = ia && PRIORIDADES.includes(norm(ia.prioridade)) ? norm(ia.prioridade) : 'media';
let sentimento = ia && SENTIMENTOS.includes(norm(ia.sentimento)) ? norm(ia.sentimento) : 'neutro';
let confianca  = ia && !isNaN(Number(ia.confianca)) ? Math.max(0, Math.min(1, Number(ia.confianca))) : 0;
const limpar = (v, n) => String(v || '').replace(/\s+/g, ' ').trim().slice(0, n);

const resumo            = limpar(ia?.resumo, 300)            || limpar(dados.mensagem, 200);
const causa_provavel    = limpar(ia?.causa_provavel, 300);
const acao_recomendada  = limpar(ia?.acao_recomendada, 500);
const resposta_sugerida = limpar(ia?.resposta_sugerida, 1200);
const fontesArr = Array.isArray(ia?.fontes) ? ia.fontes.map(f => limpar(f, 40)).filter(Boolean).slice(0, 8) : [];
let sem_contexto = ia ? Boolean(ia.sem_contexto) || fontesArr.length === 0 : true;

// Quantidade de documentos recuperados, pelas chamadas de ferramenta do agente
let docs_recuperados = 0;
const passos = Array.isArray(ent.intermediateSteps) ? ent.intermediateSteps : [];
for (const p of passos) {
  if (!p?.action?.tool) continue;
  const obs = p.observation;
  try { const arr = typeof obs === 'string' ? JSON.parse(obs) : obs; if (Array.isArray(arr)) docs_recuperados += arr.length; }
  catch (e) { if (obs) docs_recuperados += 1; }
}
const ferramentas_usadas = [...new Set(passos.map(p => p?.action?.tool).filter(Boolean))].join(', ');

// ---- regras de negócio (sempre sobre a sugestão da IA) ----
const msg = norm(dados.mensagem);
const sobe = (p) => PRIORIDADES[Math.max(0, PRIORIDADES.indexOf(p) - 1)];
if (sentimento === 'negativo' && prioridade === 'baixa') prioridade = 'media';
if (/\b(procon|juridico|advogad|cancelamento imediato)\b/.test(msg)) prioridade = sobe(prioridade);
if (ia_status === 'ok' && confianca < Number(cfg.limiar_confianca || 0.6)) ia_status = 'baixa_confianca';

const requer_revisao = ia_status !== 'ok' || sem_contexto;
const requer_aprovacao = ia_status === 'ok' && (prioridade === 'critica' || Boolean(ia?.requer_aprovacao));
const sla_horas = SLA[prioridade];
const prazo_sla = new Date(Date.now() + sla_horas * 3600 * 1000).toISOString();

const email_mascarado = String(dados.email || '').replace(/^(.)(.*)(@.*)$/, (m, a, b, c) => a + '*'.repeat(Math.min(b.length, 5)) + c);

return [{ json: {
  ...dados,
  categoria, prioridade, sentimento, confianca, resumo, causa_provavel, acao_recomendada,
  resposta_sugerida, fontes: fontesArr.join(', '), docs_recuperados, sem_contexto, ferramentas_usadas,
  ia_status, ia_erro, requer_revisao, requer_aprovacao, sla_horas, prazo_sla, email_mascarado,
  decisao_humana: requer_aprovacao ? 'pendente' : '',
}}];
