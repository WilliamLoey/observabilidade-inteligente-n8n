---
id: POL-001
tipo: politica
titulo: Política de SLA, prioridades e escalonamento
equipe: Todas
versao: 2
---

# POL-001 – SLA, prioridades e escalonamento

## Definição de prioridade
| Prioridade | Critério | Prazo de primeira resposta | Prazo de solução (SLA) |
|---|---|---|---|
| Crítica | Sistema indisponível ou muitos usuários impedidos de trabalhar; perda financeira em curso | 15 min | 2 h |
| Alta | Funcionalidade importante sem solução de contorno; cobrança indevida | 1 h | 8 h |
| Média | Funcionalidade com solução de contorno; dúvida que bloqueia um processo | 4 h | 24 h |
| Baixa | Dúvida geral, sugestão, pedido comercial sem urgência | 1 dia útil | 72 h |

## Regras
- Cliente com sentimento claramente negativo nunca recebe prioridade **baixa**.
- Chamados com a palavra "jurídico", "Procon" ou "cancelamento imediato" sobem um nível de prioridade.
- Reincidência (mesmo cliente, mesmo problema em 7 dias) sobe um nível de prioridade.

## Escalonamento
1. Crítica: notificar o gestor de plantão imediatamente e abrir sala de guerra.
2. Alta sem resposta em 1 h: escalar para o líder da equipe.
3. **Ações com impacto externo** (estorno acima de R$ 2.000, desligar integração de um cliente, enviar comunicado em massa) **exigem aprovação humana antes da execução.**

## Encerramento
- Todo chamado encerrado deve ter *causa raiz* e *solução aplicada* preenchidas; esses registros alimentam a base de conhecimento.
