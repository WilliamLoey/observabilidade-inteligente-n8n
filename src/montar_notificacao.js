// Monta o texto da notificação (HTML escapado) e consolida o encaminhamento.
const d = $input.first().json;
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const emoji = { critica: '🔴', alta: '🟠', media: '🟡', baixa: '🟢' }[d.prioridade] || '⚪';
const linhas = [
  `${emoji} <b>Chamado ${esc(d.id_chamado)}</b> — ${esc(d.equipe)}`,
  `Prioridade: <b>${esc(d.prioridade)}</b> | Categoria: ${esc(d.categoria)} | Sentimento: ${esc(d.sentimento)}`,
  `Cliente: ${esc(d.nome)} (${esc(d.email_mascarado)})${d.cidade ? ' · ' + esc(d.cidade) + '/' + esc(d.uf) : ''}`,
  `SLA: ${d.sla_horas} h (até ${esc(String(d.prazo_sla).slice(0, 16).replace('T', ' '))} UTC)`,
  ``,
  `<b>Resumo:</b> ${esc(d.resumo)}`,
  d.causa_provavel ? `<b>Causa provável:</b> ${esc(d.causa_provavel)}` : null,
  d.acao_recomendada ? `<b>Ação recomendada:</b> ${esc(d.acao_recomendada)}` : null,
  `<b>Fontes consultadas:</b> ${esc(d.fontes || 'nenhuma')} (${d.docs_recuperados} trecho(s))`,
  d.sem_contexto ? `⚠️ Sem base de conhecimento suficiente para este caso.` : null,
  d.ia_status !== 'ok' ? `⚠️ Revisão humana necessária (IA: ${esc(d.ia_status)}${d.ia_erro ? ' – ' + esc(d.ia_erro) : ''})` : null,
  d.requer_aprovacao ? `🛂 Ação aguardando aprovação do gestor.` : null,
  d.resposta_sugerida ? `\n<b>Resposta sugerida:</b>\n${esc(d.resposta_sugerida)}` : null,
  `\nConfiança da IA: ${Math.round((d.confianca || 0) * 100)}%`,
].filter(l => l !== null);
return [{ json: { ...d, texto_notificacao: linhas.join('\n').slice(0, 4000) } }];
