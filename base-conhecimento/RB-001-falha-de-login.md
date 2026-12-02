---
id: RB-001
tipo: runbook
titulo: Falha de login / autenticação indisponível
equipe: Suporte Técnico
severidade_padrao: critica
versao: 2
---

# RB-001 – Falha de login / autenticação indisponível

## Sintomas
- Clientes relatam "não consigo fazer login", "sistema fora do ar", "erro 500 na tela de login".
- Vários usuários da mesma empresa afetados ao mesmo tempo.
- Painel de status mostra aumento de erros 5xx no serviço `auth-api`.

## Causas prováveis (em ordem de frequência)
1. Expiração do certificado ou segredo do provedor de identidade (OAuth/SSO).
2. Fila de sessões do Redis cheia (`maxmemory` atingido).
3. Deploy recente do `auth-api` com migração de banco pendente.
4. Bloqueio por excesso de tentativas (rate limit) após troca de senha em massa.

## Diagnóstico (10 minutos)
1. Verificar o painel de status e o alerta `auth-api 5xx > 5%`.
2. Rodar `kubectl logs deploy/auth-api --since=15m | grep -i error`.
3. Checar `redis-cli info memory` → se `used_memory` ≥ `maxmemory`, é a causa 2.
4. Confirmar data do último deploy no pipeline.

## Ação de correção
- Causa 1: renovar o segredo no provedor e atualizar o secret `AUTH_CLIENT_SECRET`; reiniciar o `auth-api`.
- Causa 2: aumentar `maxmemory` temporariamente e limpar sessões expiradas (`SCAN` + `DEL sess:*` com TTL vencido).
- Causa 3: executar a migração pendente ou fazer *rollback* do deploy.
- Causa 4: liberar o IP/empresa no WAF e orientar o cliente.

## Comunicação
- Incidente crítico: abrir sala de guerra, atualizar o status page a cada 30 min.
- Resposta sugerida ao cliente: reconhecer o problema, informar que a equipe técnica está atuando e dar previsão de retorno.

## Prevenção
- Alerta de expiração de certificado 15 dias antes.
- Monitorar memória do Redis (alerta em 80%).

## Histórico
- 2026-03-12: incidente INC-0412, causa 1, 1h40 de indisponibilidade.
- 2026-07-03: incidente INC-0587, causa 2, 25 min.
