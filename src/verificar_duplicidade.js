// Verifica se o hash já existe na aba Chamados (resultado do nó anterior).
const atual = $('Validar Dados').first().json;
const linhas = $input.all().map(i => i.json).filter(l => l && l.id_chamado);
const indisponivel = $input.first().json && $input.first().json.error;
const existente = linhas.find(l => String(l.hash) === String(atual.hash));
return [{ json: {
  ...atual,
  duplicado: !!existente,
  protocolo_existente: existente ? existente.id_chamado : null,
  dedup: indisponivel ? 'indisponivel' : 'ok',
}}];
