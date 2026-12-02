# Avaliação da qualidade das respostas

`casos-teste-triagem.csv` é o conjunto de referência (*golden set*) usado para medir a
qualidade da classificação e da recuperação de contexto.

## Como usar com o n8n Evaluations
1. Importe o CSV em uma aba `Avaliacao` da planilha do projeto (ou em outra planilha).
2. No workflow **01**, aba *Evaluations*, crie uma avaliação apontando para essa aba e
   mapeie `mensagem` → entrada do webhook.
3. Adicione as métricas: **Categoria correta** (`categoria == categoria_esperada`),
   **Prioridade correta** e **Fonte recuperada** (`fontes` contém `fonte_esperada`).
4. Rode a avaliação. O painel mostra a taxa de acerto por métrica a cada mudança de prompt,
   modelo ou base de conhecimento.

## Indicadores de qualidade acompanhados
| Indicador | Meta | Onde aparece |
|---|---|---|
| Categoria correta | ≥ 90% | n8n Evaluations |
| Prioridade correta | ≥ 80% | n8n Evaluations |
| Fonte esperada recuperada (RAG) | ≥ 85% | n8n Evaluations / coluna `fontes` |
| Respostas sem contexto | ≤ 10% | `Metricas` e ferramenta `metricas_fluxo` |
| Concordância IA × revisão humana | ≥ 85% | colunas `prioridade` × `decisao_humana` |
| Feedback positivo do bot | ≥ 80% | tabela `feedback_respostas` (Supabase) |

Rode também `testes/testar-wsl.sh` para os cenários funcionais 01–10.
