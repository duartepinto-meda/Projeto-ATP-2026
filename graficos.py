import matplotlib.pyplot as plt
from motor_simulacao import executar_simulacao


def grafico_evolucao_fila(resultados):
    """Gráfico 1: Evolução do tamanho da fila ao longo do tempo."""
    historico = resultados["historico_fila"]
    tempos = [ponto[0] for ponto in historico]
    tamanhos = [ponto[1] for ponto in historico]

    plt.figure(figsize=(8, 4))
    plt.step(tempos, tamanhos, where="post", color="#10375c", linewidth=1.8)
    plt.title("Evolução da Fila de Espera ao Longo do Turno")
    plt.xlabel("Tempo (minutos)")
    plt.ylabel("Nº de Amostras na Fila")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()


def grafico_ocupacao_maquinas(resultados):
    """Gráfico 2: Percentagem de ocupação de cada analisador."""
    ocupacao = resultados["ocupacao_por_maquina"]
    maquinas = list(ocupacao.keys())
    valores = list(ocupacao.values())

    plt.figure(figsize=(7, 4))
    barras = plt.bar(maquinas, valores, color="#26669b")
    plt.title("Taxa de Ocupação por Analisador (%)")
    plt.ylabel("Ocupação (%)")
    plt.ylim(0, 105)
    plt.grid(axis="y", linestyle="--", alpha=0.5)

    for barra, val in zip(barras, valores):
        plt.text(barra.get_x() + barra.get_width() / 2, val + 1.5,
                 f"{val:.1f}%", ha="center", va="bottom", fontweight="bold")

    plt.tight_layout()
    plt.show()

def grafico_histograma_espera(resultados):
    """Gráfico 3: Distribuição dos tempos de espera (Wq) das amostras."""
    esperas = [a["tempo_espera"] for a in resultados["log_amostras"]]

    plt.figure(figsize=(7, 4))
    plt.hist(esperas, bins=15, color="#10375c", edgecolor="white", alpha=0.9)
    plt.title("Distribuição dos Tempos de Espera na Fila (Wq)")
    plt.xlabel("Tempo de Espera (minutos)")
    plt.ylabel("Nº de Amostras")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()


def grafico_gargalos_lambda(config_base):
    """Gráfico 4: Análise de gargalos variando lambda de 10 a 60 amostras/h."""
    taxas_lambda = list(range(10, 65, 5))
    esperas_medias = []

    for taxa in taxas_lambda:
        cfg_teste = config_base.copy()
        cfg_teste["lambda_rate"] = float(taxa)
        res = executar_simulacao(cfg_teste)
        esperas_medias.append(res["wq_medio"])

    plt.figure(figsize=(8, 4))
    plt.plot(taxas_lambda, esperas_medias, marker="o", color="#a82828", linewidth=2)
    plt.title("Análise de Gargalos: Espera Média (Wq) vs. Taxa de Chegada (λ)")
    plt.xlabel("Taxa de Chegada λ (amostras/hora)")
    plt.ylabel("Espera Média Wq (minutos)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()


def mostrar_todos_graficos(resultados, config_atual):
    """Abre os 4 gráficos de análise em sequência."""
    grafico_evolucao_fila(resultados)
    grafico_ocupacao_maquinas(resultados)
    grafico_histograma_espera(resultados)
    grafico_gargalos_lambda(config_atual)