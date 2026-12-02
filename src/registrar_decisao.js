// Interpreta a resposta do gestor (Send and Wait) e define o novo status.
const d = $('Recuperar Dados do Chamado').first().json;
const r = $input.first().json || {};
let decisao = 'sem_resposta';
if (r.data && typeof r.data.approved === 'boolean') decisao = r.data.approved ? 'aprovado' : 'rejeitado';
const status = decisao === 'aprovado' ? 'acao_aprovada' : decisao === 'rejeitado' ? 'acao_rejeitada' : 'aprovacao_expirada';
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const texto = decisao === 'aprovado'
  ? `✅ <b>Ação aprovada</b> para o chamado ${esc(d.id_chamado)}.\n${esc(d.acao_recomendada)}\nExecutar e registrar a solução na planilha.`
  : decisao === 'rejeitado'
  ? `⛔ <b>Ação rejeitada</b> para o chamado ${esc(d.id_chamado)}. Tratar manualmente pela equipe ${esc(d.equipe)}.`
  : `⏰ <b>Aprovação expirou</b> para o chamado ${esc(d.id_chamado)}. Escalar ao gestor de plantão.`;
return [{ json: { ...d, decisao_humana: decisao, status, texto_decisao: texto } }];
