---
id: RB-004
tipo: runbook
titulo: Lentidão generalizada / banco de dados saturado
equipe: Suporte Técnico
severidade_padrao: alta
versao: 1
---

# RB-004 – Lentidão generalizada / banco de dados saturado

## Sintomas
- "O sistema está muito lento", "relatórios demoram minutos", "tela trava ao salvar".
- Latência p95 acima de 2 s; CPU do PostgreSQL acima de 85%.

## Causas prováveis
1. Consulta pesada sem índice disparada por um relatório novo.
2. *Vacuum* atrasado em tabelas grandes (`pedidos`, `eventos`).
3. Pico de uso (ex.: Black Friday, fechamento de mês).
4. Conexões esgotadas no *pool* (`too many connections`).

## Diagnóstico
1. `select * from pg_stat_activity where state <> 'idle' order by query_start;` → consultas longas.
2. `select relname, n_dead_tup from pg_stat_user_tables order by 2 desc limit 10;`
3. Conferir o gráfico de conexões ativas.

## Ação de correção
- Causa 1: cancelar a consulta (`pg_cancel_backend`), criar o índice faltante.
- Causa 2: `vacuum analyze` na tabela.
- Causa 3: escalar réplicas de leitura temporariamente.
- Causa 4: aumentar o pool do PgBouncer e procurar conexões vazadas.

## Prevenção
- Revisão de consultas em todo relatório novo antes do deploy.
