---
id: RB-005
tipo: runbook
titulo: Relatório não gerado / exportação vazia
equipe: Suporte Técnico
severidade_padrao: media
versao: 1
---

# RB-005 – Relatório não gerado ou exportação vazia

## Sintomas
- "Exportei o relatório e veio em branco", "o PDF não chega por e-mail".

## Causas prováveis
1. Filtro de período fora do intervalo com dados.
2. *Worker* de relatórios parado (fila `reports` sem consumidores).
3. Permissão do usuário sem acesso ao módulo.

## Diagnóstico
1. Reproduzir com o mesmo filtro em conta de suporte.
2. Verificar a fila `reports` (consumidores > 0?).
3. Checar o perfil de acesso do usuário.

## Ação de correção
- Causa 1: orientar o cliente sobre o filtro.
- Causa 2: reiniciar o *worker* (`kubectl rollout restart deploy/reports-worker`) e reprocessar.
- Causa 3: ajustar a permissão com aprovação do administrador da conta.
