---
id: PROC-001
tipo: procedimento
titulo: Procedimento de investigação de incidentes
equipe: Suporte Técnico
versao: 1
---

# PROC-001 – Como investigar um incidente

1. **Confirmar o impacto**: quantos clientes/usuários, desde quando, há solução de contorno?
2. **Procurar ocorrências parecidas** no histórico de chamados dos últimos 30 dias (mesma categoria, palavras-chave parecidas). Se houver 3 ou mais, tratar como *falha recorrente* e abrir problema (não só incidente).
3. **Consultar o runbook** correspondente (RB-001 a RB-005). Se não houver runbook, registrar "sem base de conhecimento" e envolver o especialista.
4. **Aplicar a correção** descrita; se envolver ação com impacto externo, pedir aprovação (POL-001).
5. **Comunicar** o cliente com linguagem simples: o que aconteceu, o que foi feito, próximo passo.
6. **Registrar** causa raiz, solução e tempo de resolução. Atualizar o runbook se algo novo foi aprendido.

## Indicadores acompanhados
- Taxa de execuções bem-sucedidas do fluxo de triagem.
- Tempo médio de processamento por chamado.
- Percentual de chamados que precisaram de revisão humana.
- Percentual de respostas sem contexto na base (sinal de que falta documentação).
- Concordância entre a classificação da IA e a revisão humana.
