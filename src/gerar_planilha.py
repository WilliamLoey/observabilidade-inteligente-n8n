#!/usr/bin/env python3
"""Gera planilha-modelo.xlsx (importar no Google Sheets)."""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

RAIZ = os.path.join(os.path.dirname(__file__), "..")
CAB = PatternFill("solid", fgColor="1F3A5F")
BRANCO = Font(color="FFFFFF", bold=True)

ABAS = {
    "Chamados": [
        "id_chamado", "recebido_em", "canal", "nome", "email", "cidade", "uf", "mensagem",
        "categoria", "prioridade", "sentimento", "confianca", "resumo", "resposta_sugerida",
        "acao_recomendada", "fontes", "docs_recuperados", "similaridade_max", "sem_contexto",
        "equipe", "status", "requer_revisao", "ia_status", "decisao_humana", "sla_horas",
        "prazo_sla", "causa_raiz", "solucao_aplicada", "hash", "execucao_id",
    ],
    "Log_Execucoes": [
        "data_hora", "execucao_id", "id_chamado", "resultado", "categoria", "prioridade",
        "ia_status", "docs_recuperados", "sem_contexto", "decisao_humana", "notificacao",
        "persistencia", "duracao_ms", "detalhes",
    ],
    "Log_Erros": ["data_hora", "workflow", "execucao_id", "no_com_erro", "mensagem_erro", "url_execucao"],
    "Consultas_Bot": [
        "data_hora", "execucao_id", "chat_id", "usuario", "pergunta", "resposta", "status",
        "ferramentas_usadas", "fontes", "sem_contexto", "duracao_ms",
    ],
}

LEIAME = [
    "Planilha de registro – Observabilidade Inteligente (n8n + RAG + MCP)",
    "",
    "Como usar: importe este arquivo no Google Sheets (Arquivo → Importar → Substituir planilha).",
    "Copie o ID da planilha (trecho da URL entre /d/ e /edit) e cole no nó 'Configuração' dos workflows 00, 01, 04 e 05 e nos nós de ferramenta do 03.",
    "",
    "Abas:",
    "• Chamados – um registro por chamado triado (classificação da IA, fontes consultadas, decisão humana, causa raiz e solução).",
    "• Log_Execucoes – uma linha por execução do fluxo de triagem, com duração e status de cada etapa.",
    "• Log_Erros – preenchida pelo workflow de erros (02) quando algo quebra.",
    "• Consultas_Bot – perguntas feitas ao bot de observabilidade (04) e as respostas.",
    "• Metricas – indicadores calculados por fórmula (não edite; só acompanhe).",
    "",
    "Preencha causa_raiz e solucao_aplicada ao encerrar um chamado (status = resolvido):",
    "o workflow 00 lê esses registros e os adiciona à base de conhecimento.",
]

METRICAS = [
    ("Indicador", "Valor", "Como é calculado"),
    ("Total de execuções", '=COUNTA(Log_Execucoes!A:A)-1', "linhas em Log_Execucoes"),
    ("Chamados encaminhados", '=COUNTIF(Log_Execucoes!D:D,"encaminhado")', "resultado = encaminhado"),
    ("Rejeitados (validação)", '=COUNTIF(Log_Execucoes!D:D,"rejeitado")', "resultado = rejeitado"),
    ("Duplicados ignorados", '=COUNTIF(Log_Execucoes!D:D,"duplicado_ignorado")', "resultado = duplicado_ignorado"),
    ("Taxa de sucesso", '=IFERROR((B3+B5)/B2,0)', "(encaminhados + duplicados) / total"),
    ("Fallback da IA", '=COUNTIF(Log_Execucoes!G:G,"falha")', "ia_status = falha"),
    ("Taxa de fallback da IA", '=IFERROR(B7/B2,0)', "fallback / total"),
    ("Sem contexto na base", '=COUNTIF(Log_Execucoes!I:I,TRUE)', "sem_contexto = TRUE"),
    ("Revisão humana necessária", '=COUNTIF(Chamados!V:V,TRUE)', "requer_revisao = TRUE"),
    ("Aprovações humanas", '=COUNTIF(Chamados!X:X,"aprovado")', "decisao_humana = aprovado"),
    ("Rejeições humanas", '=COUNTIF(Chamados!X:X,"rejeitado")', "decisao_humana = rejeitado"),
    ("Tempo médio de processamento (ms)", '=IFERROR(AVERAGE(Log_Execucoes!M:M),0)', "média de duracao_ms"),
    ("Tempo máximo (ms)", '=IFERROR(MAX(Log_Execucoes!M:M),0)', "máximo de duracao_ms"),
    ("Média de documentos recuperados", '=IFERROR(AVERAGE(Log_Execucoes!H:H),0)', "média de docs_recuperados"),
    ("Confiança média da IA", '=IFERROR(AVERAGE(Chamados!L:L),0)', "média de confianca"),
    ("Consultas ao bot", '=COUNTA(Consultas_Bot!A:A)-1', "linhas em Consultas_Bot"),
    ("Consultas sem contexto", '=COUNTIF(Consultas_Bot!G:G,"sem_contexto")', "status = sem_contexto"),
    ("Falhas do bot", '=COUNTIF(Consultas_Bot!G:G,"falha_agente")', "status = falha_agente"),
    ("Tempo médio do bot (ms)", '=IFERROR(AVERAGE(Consultas_Bot!K:K),0)', "média de duracao_ms"),
    ("Erros graves (Log_Erros)", '=COUNTA(Log_Erros!A:A)-1', "linhas em Log_Erros"),
    ("", "", ""),
    ("Por categoria", "", ""),
    ("tecnico", '=COUNTIF(Chamados!I:I,"tecnico")', ""),
    ("financeiro", '=COUNTIF(Chamados!I:I,"financeiro")', ""),
    ("comercial", '=COUNTIF(Chamados!I:I,"comercial")', ""),
    ("outros", '=COUNTIF(Chamados!I:I,"outros")', ""),
    ("", "", ""),
    ("Por prioridade", "", ""),
    ("critica", '=COUNTIF(Chamados!J:J,"critica")', ""),
    ("alta", '=COUNTIF(Chamados!J:J,"alta")', ""),
    ("media", '=COUNTIF(Chamados!J:J,"media")', ""),
    ("baixa", '=COUNTIF(Chamados!J:J,"baixa")', ""),
]


def main():
    wb = Workbook()
    ws = wb.active
    ws.title = "Leia-me"
    for i, linha in enumerate(LEIAME, 1):
        ws.cell(row=i, column=1, value=linha)
    ws["A1"].font = Font(bold=True, size=13)
    ws.column_dimensions["A"].width = 120

    for aba, cols in ABAS.items():
        s = wb.create_sheet(aba)
        for j, c in enumerate(cols, 1):
            cell = s.cell(row=1, column=j, value=c)
            cell.fill, cell.font = CAB, BRANCO
            s.column_dimensions[get_column_letter(j)].width = max(12, min(28, len(c) + 4))
        s.freeze_panes = "A2"

    m = wb.create_sheet("Metricas")
    for i, (a, b, c) in enumerate(METRICAS, 1):
        m.cell(row=i, column=1, value=a)
        m.cell(row=i, column=2, value=b)
        m.cell(row=i, column=3, value=c)
        if i == 1 or a in ("Por categoria", "Por prioridade"):
            for col in (1, 2, 3):
                m.cell(row=i, column=col).fill, m.cell(row=i, column=col).font = CAB, BRANCO
    m["B6"].number_format = m["B8"].number_format = "0.0%"
    m.column_dimensions["A"].width = 36
    m.column_dimensions["B"].width = 16
    m.column_dimensions["C"].width = 44

    saida = os.path.join(RAIZ, "planilha-modelo.xlsx")
    wb.save(saida)
    print("ok ", saida)


if __name__ == "__main__":
    main()
