---
id: RB-003
tipo: runbook
titulo: Integração/webhook com erro ou timeout
equipe: Suporte Técnico
severidade_padrao: alta
versao: 1
---

# RB-003 – Integração ou webhook com erro / timeout

## Sintomas
- Cliente diz que "os pedidos não estão chegando no ERP", "a integração parou", "webhook retornando 504".
- Fila de eventos com acúmulo acima de 1.000 mensagens.

## Causas prováveis
1. Endpoint do cliente fora do ar ou lento (> 10 s).
2. Mudança de autenticação (token do cliente expirado).
3. Limite de taxa (429) da API parceira.
4. Alteração de *payload* em release recente.

## Diagnóstico
1. Consultar o log de entregas do webhook (`/admin/webhooks/<id>/deliveries`): status e tempo de resposta.
2. Testar o endpoint do cliente com `curl -m 10`.
3. Verificar se o token do cliente está válido na tela *Integrações*.

## Ação de correção
- Causa 1: pausar as entregas, orientar o cliente a corrigir o endpoint, reprocessar a fila pelo botão *Reenviar falhas*.
- Causa 2: solicitar novo token ao cliente e atualizar.
- Causa 3: reduzir o *batch* e aplicar *backoff* exponencial.
- Causa 4: *rollback* da release e abrir bug para o time de produto.

## Prevenção
- *Dead-letter queue* com alerta quando passar de 100 eventos.
