// Junta o resultado do ViaCEP (quando houve consulta) aos dados do chamado.
const dados = $('Verificar Duplicidade').first().json;
const entrada = $input.first().json || {};
let cidade = '', uf = '', cep_status = dados.cep ? 'nao_consultado' : 'sem_cep';
if (dados.cep) {
  if (entrada.error)            cep_status = 'api_indisponivel';
  else if (entrada.erro)        cep_status = 'nao_encontrado';
  else if (entrada.localidade) { cidade = entrada.localidade; uf = entrada.uf || ''; cep_status = 'ok'; }
}
return [{ json: { ...dados, cidade, uf, cep_status } }];
