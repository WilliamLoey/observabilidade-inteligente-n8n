---
id: RB-002
tipo: runbook
titulo: Cobrança duplicada ou valor incorreto na fatura
equipe: Financeiro
severidade_padrao: alta
versao: 1
---

# RB-002 – Cobrança duplicada ou valor incorreto

## Sintomas
- Cliente informa que foi cobrado duas vezes no cartão ou recebeu dois boletos no mesmo mês.
- Valor diferente do plano contratado.

## Causas prováveis
1. *Retry* do gateway de pagamento após *timeout* (cobrança processada duas vezes).
2. Mudança de plano no meio do ciclo sem o ajuste pró-rata.
3. Cupom ou desconto expirado não renovado.

## Diagnóstico
1. Localizar o cliente no painel de cobrança pelo e-mail.
2. Verificar na aba *Transações* se há dois lançamentos com o mesmo `order_id` ou intervalo < 5 min (causa 1).
3. Conferir histórico de alterações de plano (causa 2).

## Ação de correção
- Causa 1: estornar a segunda transação pelo painel do gateway (prazo de 5 a 10 dias úteis para o cliente ver o crédito) e registrar no chamado o ID do estorno.
- Causa 2: emitir nota de crédito proporcional.
- Causa 3: reaplicar o desconto e informar a validade.
- **Estornos acima de R$ 2.000 exigem aprovação do gestor financeiro.**

## Resposta sugerida
Pedir desculpas, confirmar que o estorno foi solicitado, informar o prazo e o ID do estorno.

## Prevenção
- Chave de idempotência em todas as chamadas ao gateway.
