import json
import FreeSimpleGUI as sg
from motor_simulacao import CONFIG_PADRAO, executar_simulacao
from graficos import mostrar_todos_graficos

sg.theme("LightBlue")

def cria_cartao_kpi(titulo, valor_inicial, key_valor):
    """Gera um cartão estilizado para apresentar uma métrica chave."""
    return sg.Frame(
        titulo,
        [[sg.Text(valor_inicial, key=key_valor, font=("Arial", 16, "bold"),
                  size=(14, 1), justification="center", text_color="#10375c")]],
        font=("Arial", 11, "bold"),
        title_color="#10375c",
        element_justification="center",
        border_width=2
    )


def monta_painel_kpis():
    """Monta uma linha com os 5 cartões de KPIs principais."""
    return [
        cria_cartao_kpi("Volume Concluído", "--", "-KPI_VOL-"),
        cria_cartao_kpi("Espera Média (Wq)", "--", "-KPI_WQ-"),
        cria_cartao_kpi("Turnaround (W)", "--", "-KPI_W-"),
        cria_cartao_kpi("Fila Média (Lq)", "--", "-KPI_LQ-"),
        cria_cartao_kpi("Ocupação (rho)", "--", "-KPI_RHO-"),
    ]

def abrir_janela_config(config_atual):
    """Abre a janela de parametrização e devolve a nova configuração (ou None se cancelada)."""
    col_labels = [
        [sg.Text("Taxa de Chegada (amostras/hora):", size=(30, 1))],
        [sg.Text("Nº de Analisadores em Paralelo:", size=(30, 1))],
        [sg.Text("Distribuição de Serviço:", size=(30, 1))],
        [sg.Text("Duração Média da Análise (min):", size=(30, 1))],
        [sg.Text("Desvio-Padrão (minutos):", size=(30, 1))],
        [sg.Text("Tempo de Simulação (minutos):", size=(30, 1))],
        [sg.Text("Drenar Fila no Final (drain_queue):", size=(30, 1))],
    ]

    col_inputs = [
        [sg.InputText(str(config_atual["lambda_rate"]), key="-LAMBDA-", size=(15, 1))],
        [sg.InputText(str(config_atual["num_maquinas"]), key="-MAQUINAS-", size=(15, 1))],
        [sg.Combo(["normal", "exponential", "uniform"],
                  default_value=config_atual["service_distribution"],
                  key="-DISTRIB-", size=(13, 1), readonly=True)],
        [sg.InputText(str(config_atual["mean_service_time"]), key="-MEDIA_SERV-", size=(15, 1))],
        [sg.InputText(str(config_atual["service_std_dev"]), key="-DESVIO-", size=(15, 1))],
        [sg.InputText(str(config_atual["simulation_time"]), key="-TEMPO_SIM-", size=(15, 1))],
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
                nova_config = {
                    "lambda_rate": float(values["-LAMBDA-"]),
                    "num_maquinas": int(values["-MAQUINAS-"]),
                    "service_distribution": values["-DISTRIB-"],
                    "mean_service_time": float(values["-MEDIA_SERV-"]),
                    "service_std_dev": float(values["-DESVIO-"]),
                    "simulation_time": float(values["-TEMPO_SIM-"]),
                    "drain_queue": bool(values["-DRAIN-"]),
                    "t_minimo": config_atual.get("t_minimo", 1.0),
                }
                if nova_config["lambda_rate"] <= 0 or nova_config["num_maquinas"] <= 0 or nova_config["simulation_time"] <= 0:
                    raise ValueError("Os valores devem ser positivos.")
                break
            except ValueError:
                sg.popup_error("Introduz números válidos e positivos em todos os campos!")

    win_cfg.close()
    return nova_config

CABECALHOS_TABELA = [
    "ID Amostra", "Chegada (min)", "Início (min)",
    "Saída (min)", "Espera Wq (min)", "Duração (min)", "Analisador"
]

def guardar_cenario_json(config):
    """Pede um caminho ao utilizador e guarda a configuração atual em JSON."""
    caminho = sg.popup_get_file(
        "Guardar cenário como...",
        save_as=True,
        default_extension=".json",
        file_types=(("Ficheiros JSON", "*.json"),),
        no_window=True,
    )
    if caminho:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        sg.popup(f"Cenário guardado com sucesso em:\n{caminho}", title="Guardar JSON")


def carregar_cenario_json():
    """Pede um ficheiro JSON ao utilizador e devolve o dicionário de configuração."""
    caminho = sg.popup_get_file(
        "Selecionar ficheiro de cenário...",
        file_types=(("Ficheiros JSON", "*.json"),),
        no_window=True,
    )
    if caminho:
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            sg.popup_error(f"Erro ao carregar o ficheiro JSON:\n{e}")
    return None


def executar_interface():
    """Janela principal que integra configuração, JSON, KPIs e tabela de amostras."""
    config_atual = CONFIG_PADRAO.copy()
    ultimos_resultados = None

    layout = [
        [sg.Text("🔬 Simulador de Laboratório de Análises Clínicas", font=("Arial", 18, "bold"))],
        [
            sg.Button("⚙️ Configurar Parâmetros", key="-CONFIG-"),
            sg.Button("💾 Guardar JSON", key="-GUARDAR-"),
            sg.Button("📂 Carregar JSON", key="-CARREGAR-"),
            sg.Button("▶️ Executar Simulação", key="-CORRER-", button_color=("white", "#10375c")),
            sg.Button("📊 Ver Gráficos", key="-GRAFICOS-"),
        ],
        [sg.HorizontalSeparator()],
        monta_painel_kpis(),
        [sg.HorizontalSeparator()],
        [sg.Text("📋 Registo de Amostras Processadas", font=("Arial", 12, "bold"))],
        [sg.Table(
            values=[],
            headings=CABECALHOS_TABELA,
            auto_size_columns=True,
            display_row_numbers=True,
            justification="center",
            num_rows=10,
            key="-TABELA_AMOSTRAS-",
            expand_x=True,
        )],
        [sg.Button("Fechar", key="-FECHAR-")],
    ]

    window = sg.Window("Simulador Laboratorial - ATP 2026", layout, finalize=True)

    while True:
        event, values = window.read()
        if event in (sg.WINDOW_CLOSED, "-FECHAR-"):
            break

        elif event == "-CONFIG-":
            nova = abrir_janela_config(config_atual)
            if nova is not None:
                config_atual = nova

        elif event == "-GUARDAR-":
            guardar_cenario_json(config_atual)

        elif event == "-CARREGAR-":
            carregada = carregar_cenario_json()
            if carregada is not None:
                config_atual = carregada
                sg.popup("Cenário carregado com sucesso!", title="Carregar JSON")

        elif event == "-CORRER-":
            resultados = executar_simulacao(config_atual)
            ultimos_resultados = resultados

            # Atualizar os 5 cartões de KPIs
            window["-KPI_VOL-"].update(str(resultados["volume_concluido"]))
            window["-KPI_WQ-"].update(f"{resultados['wq_medio']} min")
            window["-KPI_W-"].update(f"{resultados['w_medio']} min")
            window["-KPI_LQ-"].update(str(resultados["lq_medio"]))
            window["-KPI_RHO-"].update(f"{resultados['rho_medio']}%")

            # Atualizar a tabela com as amostras concluídas
            dados_tabela = [
                [
                    a["id"], a["tempo_chegada"], a["tempo_inicio"],
                    a["tempo_saida"], a["tempo_espera"], a["tempo_servico"], a["maquina"]
                ]
                for a in resultados["log_amostras"]
            ]
            window["-TABELA_AMOSTRAS-"].update(values=dados_tabela)
        elif event == "-GRAFICOS-":
                    if ultimos_resultados is None:
                        sg.popup("Executa primeiro uma simulação para gerar os gráficos!", title="Aviso")
                    else:
                        mostrar_todos_graficos(ultimos_resultados, config_atual)
    window.close()