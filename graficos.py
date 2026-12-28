import matplotlib
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from motor_simulacao import media_de_simulacoes, URGENTE, ROTINA

REPETICOES_GARGALO = 10

# Letra mais pequena para os 4 gráficos caberem na janela
matplotlib.rcParams.update({"font.size": 8, "axes.titlesize": 9})

def grafico_evolucao_fila(eixo: Axes, resultados: dict) -> None:
    """Gráfico 1: Evolução do tamanho da fila ao longo do tempo."""
    historico = resultados["historico_fila"]
    tempos = [ponto[0] for ponto in historico]
    tamanhos = [ponto[1] for ponto in historico]
    media = resultados["lq_medio"]

    eixo.step(tempos, tamanhos, where="post", color="#10375c", linewidth=1.5)
    eixo.axhline(media, color="#a82828", linestyle="--", label=f"Média Lq = {media:.2f}")
    eixo.set_title("Evolução da Fila de Espera")
    eixo.set_xlabel("Tempo (minutos)")
    eixo.set_ylabel("Nº de amostras na fila")
    eixo.grid(True, linestyle="--", alpha=0.5)
    eixo.legend()

def grafico_ocupacao_maquinas(eixo: Axes, resultados: dict) -> None:
    """Gráfico 2: Percentagem de ocupação de cada analisador."""
    ocupacao = resultados["ocupacao_por_maquina"]
    # Só o número da máquina, para os nomes não se sobreporem
    maquinas = [nome.replace("Máquina ", "M") for nome in ocupacao]
    valores = list(ocupacao.values())
    media = resultados["rho_medio"]

    barras = eixo.bar(maquinas, valores, color="#26669b")
    eixo.axhline(media, color="#a82828", linestyle="--", label=f"Média rho = {media:.1f}%")
    eixo.set_title("Taxa de Ocupação por Analisador")
    eixo.set_ylabel("Ocupação (%)")
    eixo.set_ylim(0, 125)
    eixo.grid(axis="y", linestyle="--", alpha=0.5)
    eixo.legend(loc="upper right")

    if len(maquinas) <= 8:
        for barra, val in zip(barras, valores):
            eixo.text(barra.get_x() + barra.get_width() / 2, val / 2,
                      f"{val:.1f}%", ha="center", va="center", color="white", fontweight="bold")

def grafico_histograma_espera(eixo: Axes, resultados: dict) -> None:
    """Gráfico 3: Distribuição dos tempos de espera (Wq) das amostras."""
    amostras = resultados["log_amostras"]
    rotina = [a["tempo_espera"] for a in amostras if a["prioridade"] == ROTINA]
    urgentes = [a["tempo_espera"] for a in amostras if a["prioridade"] == URGENTE]
    media = resultados["wq_medio"]

    if urgentes:
        # Barras empilhadas, para comparar as urgentes com a rotina
        eixo.hist([urgentes, rotina], bins=15, stacked=True, color=["#e08a1e", "#10375c"],
                  edgecolor="white", label=["Urgentes", "Rotina"])
    else:
        eixo.hist(rotina, bins=15, color="#10375c", edgecolor="white", alpha=0.9)
    eixo.axvline(media, color="#a82828", linestyle="--", label=f"Média Wq = {media:.2f} min")
    eixo.set_title("Distribuição dos Tempos de Espera (Wq)")
    eixo.set_xlabel("Tempo de espera (minutos)")
    eixo.set_ylabel("Nº de amostras")
    eixo.grid(axis="y", linestyle="--", alpha=0.5)
    eixo.legend()

def grafico_gargalos_lambda(eixo: Axes, config_base: dict) -> None:
    """
    Gráfico 4: Análise de gargalos variando lambda de 10 a 60 amostras/h.
    Cada ponto é a média de várias simulações.
    O prazo de degradação é ignorado: as amostras rejeitadas não entram na média
    e a espera pareceria descer quando o laboratório está sobrecarregado.
    """
    taxas_lambda = list(range(10, 65, 5))
    esperas_medias = []

    for taxa in taxas_lambda:
        cfg_teste = config_base.copy()
        cfg_teste["lambda_rate"] = float(taxa)
        cfg_teste["tempo_max_espera"] = 0.0
        medias = media_de_simulacoes(cfg_teste, REPETICOES_GARGALO)
        esperas_medias.append(medias["wq_medio"])

    # Amostras por hora que as máquinas conseguem analisar, no máximo
    capacidade = config_base["num_maquinas"] * 60.0 / config_base["mean_service_time"]

    eixo.plot(taxas_lambda, esperas_medias, marker="o", color="#a82828", linewidth=2)
    if capacidade <= 60:
        eixo.axvline(capacidade, color="#10375c", linestyle=":",
                     label=f"Capacidade máxima = {capacidade:.0f}/h")
        eixo.legend()
    titulo = "Análise de Gargalos: Wq vs. λ"
    if config_base.get("tempo_max_espera", 0.0) > 0:
        titulo += " (sem prazo na fila)"
    eixo.set_title(titulo)
    eixo.set_xlabel("Taxa de chegada λ (amostras/hora)")
    eixo.set_ylabel("Espera média Wq (min)")
    eixo.grid(True, linestyle="--", alpha=0.5)

def criar_figura_graficos(resultados: dict, config: dict) -> Figure:
    """Cria uma única figura com os 4 gráficos de análise."""
    figura = Figure(figsize=(9.5, 3.5), dpi=100, layout="constrained")
    eixos = figura.subplots(2, 2)
    grafico_evolucao_fila(eixos[0, 0], resultados)
    grafico_ocupacao_maquinas(eixos[0, 1], resultados)
    grafico_histograma_espera(eixos[1, 0], resultados)
    grafico_gargalos_lambda(eixos[1, 1], config)
    return figura
