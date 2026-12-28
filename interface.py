import json
import FreeSimpleGUI as sg
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from motor_simulacao import CONFIG_PADRAO, DISTRIBUICOES, URGENTE, executar_simulacao, validar_config
from graficos import criar_figura_graficos

sg.theme("LightBlue")

def cria_cartao_kpi(titulo: str, valor_inicial: str, key_valor: str) -> sg.Frame:
    """Gera um cartão estilizado para apresentar uma métrica chave."""
    return sg.Frame(
        titulo,
        [[sg.Text(valor_inicial, key=key_valor, font=("Arial", 14, "bold"),
                  size=(12, 1), justification="center", text_color="#10375c")]],
        font=("Arial", 10, "bold"),
        title_color="#10375c",
        element_justification="center",
        border_width=2
    )

def monta_painel_kpis() -> list[list[sg.Frame]]:
    """Monta duas linhas de cartões: os 5 KPIs principais e as métricas complementares."""
    return [
        [
            cria_cartao_kpi("Concluídas / Recebidas", "--", "-KPI_VOL-"),
            cria_cartao_kpi("Espera Média (Wq)", "--", "-KPI_WQ-"),
            cria_cartao_kpi("Turnaround (W)", "--", "-KPI_W-"),
            cria_cartao_kpi("Fila Média (Lq)", "--", "-KPI_LQ-"),
            cria_cartao_kpi("Ocupação (rho)", "--", "-KPI_RHO-"),
            cria_cartao_kpi("Espera Urgentes", "--", "-KPI_WQURG-"),
        ],
        [
            cria_cartao_kpi("Concluídas no Turno", "--", "-KPI_TURNO-"),
            cria_cartao_kpi("Espera Máxima", "--", "-KPI_WQMAX-"),
            cria_cartao_kpi("Sem Espera", "--", "-KPI_SEMESP-"),
            cria_cartao_kpi("Pico da Fila", "--", "-KPI_PICO-"),
            cria_cartao_kpi("Por Analisar / Rejeitadas", "--", "-KPI_PORAN-"),
            cria_cartao_kpi("Espera Rotina", "--", "-KPI_WQROT-"),
        ],
    ]

CHAVES_KPI = [
    "-KPI_VOL-", "-KPI_WQ-", "-KPI_W-", "-KPI_LQ-", "-KPI_RHO-",
    "-KPI_TURNO-", "-KPI_WQMAX-", "-KPI_SEMESP-", "-KPI_PICO-", "-KPI_PORAN-",
    "-KPI_WQURG-", "-KPI_WQROT-",
]

def ler_decimal(texto: str) -> float:
    """Converte texto em número, aceitando vírgula ou ponto decimal."""
    return float(texto.strip().replace(",", "."))

def abrir_janela_config(config_atual: dict) -> dict | None:
    """Abre a janela de parametrização e devolve a nova configuração (ou None se cancelada)."""
    col_labels = [
        [sg.Text("Taxa de Chegada (amostras/hora):", size=(30, 1))],
        [sg.Text("Nº de Analisadores em Paralelo:", size=(30, 1))],
        [sg.Text("Distribuição de Serviço:", size=(30, 1))],
        [sg.Text("Duração Média da Análise (min):", size=(30, 1))],
        [sg.Text("Desvio-Padrão (minutos):", size=(30, 1))],
        [sg.Text("Tempo de Simulação (minutos):", size=(30, 1))],
        [sg.Text("Amostras Urgentes (%):", size=(30, 1))],
        [sg.Text("Prazo na Fila (min, 0 = sem limite):", size=(30, 1))],
        [sg.Text("Drenar Fila no Final (drain_queue):", size=(30, 1))],
    ]

    col_inputs = [
        [sg.InputText(str(config_atual["lambda_rate"]), key="-LAMBDA-", size=(15, 1))],
        [sg.InputText(str(config_atual["num_maquinas"]), key="-MAQUINAS-", size=(15, 1))],
        [sg.Combo(DISTRIBUICOES,
                  default_value=config_atual["service_distribution"],
                  key="-DISTRIB-", size=(13, 1), readonly=True)],
        [sg.InputText(str(config_atual["mean_service_time"]), key="-MEDIA_SERV-", size=(15, 1))],
        [sg.InputText(str(config_atual["service_std_dev"]), key="-DESVIO-", size=(15, 1))],
        [sg.InputText(str(config_atual["simulation_time"]), key="-TEMPO_SIM-", size=(15, 1))],
        [sg.InputText(str(config_atual.get("pct_urgentes", 0.0)), key="-URGENTES-", size=(15, 1))],
        [sg.InputText(str(config_atual.get("tempo_max_espera", 0.0)), key="-PRAZO-", size=(15, 1))],
        [sg.Checkbox("Sim", default=config_atual["drain_queue"], key="-DRAIN-")],
    ]

    layout = [
        [sg.Text("Parametrização da Simulação Laboratorial", font=("Arial", 16, "bold"))],
        [sg.HorizontalSeparator()],
        [sg.Column(col_labels), sg.Column(col_inputs)],
        [sg.HorizontalSeparator()],
        [sg.Button("Guardar e Fechar", key="-SALVAR-"), sg.Button("Cancelar", key="-CANCELAR-")],
    ]

    win_cfg = sg.Window("Configuração do Laboratório", layout, modal=True)
    nova_config = None

    while True:
        event, values = win_cfg.read()
        if event in (sg.WINDOW_CLOSED, "-CANCELAR-"):
            break
        elif event == "-SALVAR-":
            try:
                config_lida = {
                    "lambda_rate": ler_decimal(values["-LAMBDA-"]),
                    "num_maquinas": int(values["-MAQUINAS-"]),
                    "service_distribution": values["-DISTRIB-"],
                    "mean_service_time": ler_decimal(values["-MEDIA_SERV-"]),
                    "service_std_dev": ler_decimal(values["-DESVIO-"]),
                    "simulation_time": ler_decimal(values["-TEMPO_SIM-"]),
                    "drain_queue": bool(values["-DRAIN-"]),
                    "t_minimo": config_atual.get("t_minimo", 1.0),
                    "pct_urgentes": ler_decimal(values["-URGENTES-"]),
                    "tempo_max_espera": ler_decimal(values["-PRAZO-"]),
                }
            except ValueError:
                sg.popup_error("Introduz números válidos em todos os campos!\n"
                               "O nº de analisadores tem de ser inteiro.")
                continue

            erros = validar_config(config_lida)
            if erros:
                sg.popup_error("\n".join(erros))
            else:
                nova_config = config_lida
                break

    win_cfg.close()
    return nova_config

CABECALHOS_TABELA = [
    "ID Amostra", "Prioridade", "Chegada (min)", "Início (min)",
    "Saída (min)", "Espera Wq (min)", "Duração (min)", "Analisador"
]

def guardar_cenario_json(config: dict) -> None:
    """Pede um caminho ao utilizador e guarda a configuração atual em JSON."""
    caminho = sg.popup_get_file(
        "Guardar cenário como...",
        save_as=True,
        default_extension=".json",
        file_types=(("Ficheiros JSON", "*.json"),),
        no_window=True,
    )
    if caminho:
        try:
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
            sg.popup(f"Cenário guardado com sucesso em:\n{caminho}", title="Guardar JSON")
        except OSError as e:
            sg.popup_error(f"Não foi possível guardar o ficheiro:\n{e}")

def carregar_cenario_json() -> dict | None:
    """Pede um ficheiro JSON e devolve a configuração (ou None se for inválida)."""
    caminho = sg.popup_get_file(
        "Selecionar ficheiro de cenário...",
        file_types=(("Ficheiros JSON", "*.json"),),
        no_window=True,
    )
    if not caminho:
        return None

    try:
        with open(caminho, "r", encoding="utf-8") as f:
            config = json.load(f)
    except (OSError, ValueError) as e:
        sg.popup_error(f"Erro ao carregar o ficheiro JSON:\n{e}")
        return None

    erros = validar_config(config)
    if erros:
        sg.popup_error("O cenário não é válido:\n" + "\n".join(erros))
        return None
    return config

def descrever_config(config: dict) -> str:
    """Resume um cenário numa linha de texto."""
    drenar = "sim" if config["drain_queue"] else "não"
    prazo = config.get("tempo_max_espera", 0.0)
    texto_prazo = f"{prazo} min" if prazo > 0 else "sem limite"
    return (f"λ = {config['lambda_rate']}/h | {config['num_maquinas']} máquina(s) | "
            f"{config['service_distribution']} (média {config['mean_service_time']} min, "
            f"desvio {config['service_std_dev']} min) | {config['simulation_time']} min | "
            f"urgentes: {config.get('pct_urgentes', 0.0)}% | prazo: {texto_prazo} | drenar fila: {drenar}")

def mostrar_resultados(window: sg.Window, resultados: dict) -> None:
    """Preenche os cartões de KPIs e a tabela com os resultados da simulação."""
    window["-KPI_VOL-"].update(f"{resultados['volume_concluido']} / {resultados['volume_recebido']}")
    window["-KPI_WQ-"].update(f"{resultados['wq_medio']} min")
    window["-KPI_W-"].update(f"{resultados['w_medio']} min")
    window["-KPI_LQ-"].update(str(resultados["lq_medio"]))
    window["-KPI_RHO-"].update(f"{resultados['rho_medio']}%")
    window["-KPI_TURNO-"].update(str(resultados["concluidas_no_turno"]))
    window["-KPI_WQMAX-"].update(f"{resultados['espera_maxima']} min")
    window["-KPI_SEMESP-"].update(f"{resultados['pct_sem_espera']}%")
    window["-KPI_PICO-"].update(str(resultados["pico_fila"]))
    window["-KPI_PORAN-"].update(f"{resultados['por_analisar']} / {resultados['rejeitadas']}")
    window["-KPI_WQROT-"].update(f"{resultados['wq_rotina']} min")
    if resultados["urgentes_concluidas"] > 0:
        window["-KPI_WQURG-"].update(f"{resultados['wq_urgentes']} min")
    else:
        window["-KPI_WQURG-"].update("--")

    dados_tabela = [
        [
            a["id"], "Urgente" if a["prioridade"] == URGENTE else "Rotina",
            a["tempo_chegada"], a["tempo_inicio"],
            a["tempo_saida"], a["tempo_espera"], a["tempo_servico"], a["maquina"]
        ]
        for a in resultados["log_amostras"]
    ]
    # As linhas das amostras urgentes ficam destacadas a laranja
    linhas_urgentes = [
        (i, "black", "#f7c98b")
        for i, a in enumerate(resultados["log_amostras"]) if a["prioridade"] == URGENTE
    ]
    window["-TABELA_AMOSTRAS-"].update(values=dados_tabela, row_colors=linhas_urgentes)

def desenhar_graficos(window: sg.Window, figura: Figure) -> FigureCanvasTkAgg:
    """Desenha a figura do matplotlib dentro do separador de gráficos."""
    tela = FigureCanvasTkAgg(figura, master=window["-TELA-"].TKCanvas)
    tela.draw()
    tela.get_tk_widget().pack(fill="both", expand=True)
    return tela

def apagar_graficos(tela: FigureCanvasTkAgg | None) -> None:
    """Retira da janela os gráficos desenhados antes (se existirem)."""
    if tela is not None:
        tela.get_tk_widget().destroy()

def exportar_graficos(figura: Figure) -> None:
    """Pede um caminho ao utilizador e guarda os 4 gráficos numa imagem PNG ou num PDF."""
    caminho = sg.popup_get_file(
        "Guardar gráficos como...",
        save_as=True,
        default_extension=".png",
        file_types=(("Imagem PNG", "*.png"), ("Documento PDF", "*.pdf")),
        no_window=True,
    )
    if caminho:
        try:
            figura.savefig(caminho, dpi=200)
            sg.popup(f"Gráficos guardados com sucesso em:\n{caminho}", title="Guardar Gráficos")
        except (OSError, ValueError) as e:
            sg.popup_error(f"Não foi possível guardar os gráficos:\n{e}")

def limpar_dados(window: sg.Window) -> None:
    """Volta a pôr os cartões e a tabela como no início."""
    for chave in CHAVES_KPI:
        window[chave].update("--")
    window["-TABELA_AMOSTRAS-"].update(values=[])
    window["-CFG_SIMULADA-"].update("Ainda sem resultados")

def executar_interface() -> None:
    """Janela principal que integra configuração, JSON, KPIs, tabela e gráficos."""
    config_atual = CONFIG_PADRAO.copy()
    config_simulada = None      # configuração que deu origem aos resultados mostrados
    ultimos_resultados = None
    tela = None                 # gráficos desenhados na janela

    separador_amostras = [
        [sg.Table(
            values=[],
            headings=CABECALHOS_TABELA,
            auto_size_columns=False,
            col_widths=[11, 11, 13, 12, 12, 15, 13, 12],
            display_row_numbers=True,
            justification="center",
            num_rows=12,
            key="-TABELA_AMOSTRAS-",
            expand_x=True,
            expand_y=True,
        )],
    ]
    separador_graficos = [
        [sg.Canvas(key="-TELA-", size=(950, 350), expand_x=True, expand_y=True)],
    ]

    layout = [
        [sg.Text("🔬 Simulador de Laboratório de Análises Clínicas", font=("Arial", 18, "bold"))],
        [
            sg.Button("⚙️ Configurar Parâmetros", key="-CONFIG-"),
            sg.Button("💾 Guardar JSON", key="-GUARDAR-"),
            sg.Button("📂 Carregar JSON", key="-CARREGAR-"),
            sg.Button("▶️ Executar Simulação", key="-CORRER-", button_color=("white", "#10375c")),
            sg.Button("📊 Ver Gráficos", key="-GRAFICOS-"),
            sg.Button("💾 Guardar Gráficos", key="-EXPORTAR-"),
            sg.Button("🧹 Limpar Dados", key="-LIMPAR-"),
            sg.Button("Fechar", key="-FECHAR-"),
        ],
        [sg.Text("Cenário configurado:", size=(19, 1)),
         sg.Text(descrever_config(config_atual), key="-CFG_ATUAL-", size=(105, 1))],
        [sg.Text("Resultados de:", size=(19, 1)),
         sg.Text("Ainda sem resultados", key="-CFG_SIMULADA-", size=(105, 1))],
        *monta_painel_kpis(),
        [sg.TabGroup([[
            sg.Tab("📋 Registo de Amostras", separador_amostras, key="-TAB_AMOSTRAS-"),
            sg.Tab("📊 Gráficos", separador_graficos, key="-TAB_GRAFICOS-"),
        ]], key="-SEPARADORES-", expand_x=True, expand_y=True)],
    ]

    window = sg.Window("Simulador Laboratorial - ATP 2026", layout, finalize=True, resizable=True)

    while True:
        event, values = window.read()
        if event in (sg.WINDOW_CLOSED, "-FECHAR-"):
            break

        elif event == "-CONFIG-":
            nova = abrir_janela_config(config_atual)
            if nova is not None:
                config_atual = nova
                window["-CFG_ATUAL-"].update(descrever_config(config_atual))

        elif event == "-GUARDAR-":
            guardar_cenario_json(config_atual)

        elif event == "-CARREGAR-":
            carregada = carregar_cenario_json()
            if carregada is not None:
                config_atual = carregada
                window["-CFG_ATUAL-"].update(descrever_config(config_atual))
                sg.popup("Cenário carregado com sucesso!", title="Carregar JSON")

        elif event == "-CORRER-":
            ultimos_resultados = executar_simulacao(config_atual)
            config_simulada = config_atual.copy()
            mostrar_resultados(window, ultimos_resultados)
            window["-CFG_SIMULADA-"].update(descrever_config(config_simulada))
            # Os gráficos antigos já não correspondem a estes resultados
            apagar_graficos(tela)
            tela = None
            window["-TAB_AMOSTRAS-"].select()

        elif event in ("-GRAFICOS-", "-EXPORTAR-"):
            if ultimos_resultados is None:
                sg.popup("Executa primeiro uma simulação para gerar os gráficos!", title="Aviso")
            else:
                if tela is None:
                    figura = criar_figura_graficos(ultimos_resultados, config_simulada)
                    tela = desenhar_graficos(window, figura)
                window["-TAB_GRAFICOS-"].select()
                if event == "-EXPORTAR-":
                    window.refresh()
                    exportar_graficos(tela.figure)

        elif event == "-LIMPAR-":
            limpar_dados(window)
            apagar_graficos(tela)
            tela = None
            ultimos_resultados = None
            config_simulada = None
            window["-TAB_AMOSTRAS-"].select()

    window.close()
