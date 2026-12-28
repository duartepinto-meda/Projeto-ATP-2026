import math
import numpy as np

CONFIG_PADRAO = {
    "lambda_rate": 20.0,               # amostras por hora
    "num_maquinas": 4,
    "service_distribution": "normal",  # "normal", "exponential" ou "uniform"
    "mean_service_time": 8.0,          # minutos
    "service_std_dev": 2.0,            # minutos
    "simulation_time": 480.0,          # minutos (turno de 8 horas)
    "drain_queue": True,               # analisar a fila que sobra no fim do turno
    "t_minimo": 1.0,                   # duração mínima de uma análise (minutos)
    "pct_urgentes": 0.0,               # % de amostras urgentes (0 = fila FIFO simples)
    "tempo_max_espera": 0.0            # minutos na fila até a amostra se degradar (0 = sem limite)
}

# Parâmetros que podem faltar num cenário JSON
PARAMETROS_OPCIONAIS = ["t_minimo", "pct_urgentes", "tempo_max_espera"]

# Prioridades clínicas: menor número = maior urgência
URGENTE = 1
ROTINA = 2

DISTRIBUICOES = ["normal", "exponential", "uniform"]

def validar_config(config: dict) -> list[str]:
    """
    Verifica se a configuração pode ser simulada.
    Devolve a lista de erros encontrados (vazia se estiver tudo bem).
    """
    if not isinstance(config, dict):
        return ["O cenário tem de ser um conjunto de parâmetros."]

    erros = []
    for chave in CONFIG_PADRAO:
        if chave not in config and chave not in PARAMETROS_OPCIONAIS:
            erros.append(f"Falta o parâmetro '{chave}'.")

    for chave in ["lambda_rate", "mean_service_time", "simulation_time", "service_std_dev", "t_minimo",
                  "tempo_max_espera"]:
        if chave in config:
            valor = config[chave]
            if type(valor) not in (int, float) or not math.isfinite(valor):
                erros.append(f"'{chave}' tem de ser um número.")
            elif chave in ["service_std_dev", "tempo_max_espera"]:
                if valor < 0:
                    erros.append(f"'{chave}' não pode ser negativo.")
            elif valor <= 0:
                erros.append(f"'{chave}' tem de ser maior do que zero.")

    if "pct_urgentes" in config:
        valor = config["pct_urgentes"]
        if type(valor) not in (int, float) or not 0 <= valor <= 100:
            erros.append("'pct_urgentes' tem de ser um número entre 0 e 100.")

    if "num_maquinas" in config:
        if type(config["num_maquinas"]) is not int or config["num_maquinas"] < 1:
            erros.append("'num_maquinas' tem de ser um número inteiro maior do que zero.")

    if "service_distribution" in config and config["service_distribution"] not in DISTRIBUICOES:
        erros.append("'service_distribution' tem de ser normal, exponential ou uniform.")

    if "drain_queue" in config and type(config["drain_queue"]) is not bool:
        erros.append("'drain_queue' tem de ser verdadeiro ou falso.")

    if not erros and config["mean_service_time"] < config.get("t_minimo", 1.0):
        erros.append("'mean_service_time' não pode ser menor do que a duração mínima de uma análise.")

    return erros

def gerar_intervalo_chegada(lambda_rate_hora: float) -> float:
    """
    Calcula quantos minutos passam até chegar a próxima amostra.
    """
    lambda_por_minuto = lambda_rate_hora / 60.0
    media_intervalo = 1.0 / lambda_por_minuto
    return float(np.random.exponential(scale=media_intervalo))

def gerar_tempo_servico(config: dict) -> float:
    """
    Sorteia quanto tempo (em minutos) demora uma análise,
    garantindo que é sempre >= t_minimo.
    """
    dist = config["service_distribution"]
    media = config["mean_service_time"]
    desvio = config["service_std_dev"]
    t_min = config.get("t_minimo", 1.0)

    if dist == "normal":
        duracao = np.random.normal(loc=media, scale=desvio)
    elif dist == "exponential":
        duracao = np.random.exponential(scale=media)
    elif dist == "uniform":
        limite_inf = max(t_min, media - desvio)
        limite_sup = media + desvio
        duracao = np.random.uniform(low=limite_inf, high=limite_sup)
    else:
        raise ValueError(f"Distribuição desconhecida: {dist}")

    return float(max(t_min, duracao))

def sortear_prioridade(pct_urgentes: float) -> int:
    """Decide se uma amostra que chega é urgente ou de rotina."""
    if pct_urgentes > 0 and np.random.uniform(0, 100) < pct_urgentes:
        return URGENTE
    return ROTINA

def inserir_na_fila(fila: list[dict], amostra: dict) -> None:
    """
    Insere uma amostra na fila respeitando a prioridade clínica:
    as urgentes passam à frente das de rotina e, dentro da mesma
    prioridade, mantém-se a ordem de chegada (FIFO).
    """
    i = 0
    while i < len(fila) and fila[i]["prioridade"] <= amostra["prioridade"]:
        i += 1
    fila.insert(i, amostra)

def media(valores: list[float]) -> float:
    """Média de uma lista (0 se estiver vazia)."""
    if not valores:
        return 0.0
    return sum(valores) / len(valores)

def executar_simulacao(config: dict) -> dict:
    """
    Executa uma simulação de eventos discretos (DES) completa
    para o laboratório de análises clínicas.
    """
    erros = validar_config(config)
    if erros:
        raise ValueError("\n".join(erros))

    tempo_limite = config["simulation_time"]
    num_maquinas = config["num_maquinas"]
    drain_queue = config["drain_queue"]
    pct_urgentes = config.get("pct_urgentes", 0.0)
    tempo_max_espera = config.get("tempo_max_espera", 0.0)

    maquinas = [
        {
            "id": f"Máquina {i + 1}",
            "ocupada": False,
            "amostra_atual": None,
            "tempo_inicio_atual": None,
            "tempo_ocupado_total": 0.0,
        }
        for i in range(num_maquinas)
    ]

    fila_espera = []
    fel = []

    log_amostras = []
    historico_fila = [(0.0, 0)]
    chegadas_registo = {}
    contador_amostras = 0
    rejeitadas = 0

    # Todas as chegadas do turno são geradas antes de a simulação começar
    tempo_chegada = gerar_intervalo_chegada(config["lambda_rate"])
    while tempo_chegada < tempo_limite:
        contador_amostras += 1
        id_amostra = f"A_{contador_amostras:03d}"
        chegadas_registo[id_amostra] = {
            "id": id_amostra,
            "tempo_chegada": tempo_chegada,
            "prioridade": sortear_prioridade(pct_urgentes),
        }
        fel.append((tempo_chegada, "CHEGADA", id_amostra))
        tempo_chegada += gerar_intervalo_chegada(config["lambda_rate"])

    fel.sort(key=lambda evento: evento[0])
    tempo_atual = 0.0
    while fel:
        tempo_evento, tipo_evento, id_amostra = fel.pop(0)

        # O prazo de uma amostra só interessa se ela ainda estiver na fila
        # e se o laboratório ainda estiver a atender a fila.
        if tipo_evento == "DEGRADACAO":
            fila_ativa = drain_queue or tempo_evento <= tempo_limite
            if chegadas_registo[id_amostra] not in fila_espera or not fila_ativa:
                continue

        tempo_atual = tempo_evento

        if tipo_evento == "CHEGADA":
            maquina_livre = None
            for m in maquinas:
                if not m["ocupada"]:
                    maquina_livre = m
                    break

            if maquina_livre is not None:
                duracao = gerar_tempo_servico(config)
                maquina_livre["ocupada"] = True
                maquina_livre["amostra_atual"] = id_amostra
                maquina_livre["tempo_inicio_atual"] = tempo_atual
                fel.append((tempo_atual + duracao, "SAIDA", id_amostra))
                fel.sort(key=lambda evento: evento[0])
            else:
                inserir_na_fila(fila_espera, chegadas_registo[id_amostra])
                historico_fila.append((tempo_atual, len(fila_espera)))
                if tempo_max_espera > 0:
                    fel.append((tempo_atual + tempo_max_espera, "DEGRADACAO", id_amostra))
                    fel.sort(key=lambda evento: evento[0])

        elif tipo_evento == "DEGRADACAO":
            # A amostra passou o prazo sem ser analisada: sai da fila e é rejeitada
            fila_espera.remove(chegadas_registo[id_amostra])
            historico_fila.append((tempo_atual, len(fila_espera)))
            rejeitadas += 1

        elif tipo_evento == "SAIDA":
            maquina = None
            for m in maquinas:
                if m["amostra_atual"] == id_amostra:
                    maquina = m
                    break

            t_chegada = chegadas_registo[id_amostra]["tempo_chegada"]
            t_inicio = maquina["tempo_inicio_atual"]
            duracao = tempo_atual - t_inicio
            espera = t_inicio - t_chegada

            maquina["tempo_ocupado_total"] += duracao

            log_amostras.append({
                "id": id_amostra,
                "prioridade": chegadas_registo[id_amostra]["prioridade"],
                "tempo_chegada": round(t_chegada, 2),
                "tempo_inicio": round(t_inicio, 2),
                "tempo_saida": round(tempo_atual, 2),
                "tempo_espera": round(espera, 2),
                "tempo_servico": round(duracao, 2),
                "maquina": maquina["id"],
            })

            # Depois do fim do turno, a fila só continua a ser atendida com drain_queue.
            # As análises que já tinham começado terminam sempre.
            pode_atender = drain_queue or tempo_atual <= tempo_limite

            if fila_espera and pode_atender:
                prox_amostra = fila_espera.pop(0)["id"]
                historico_fila.append((tempo_atual, len(fila_espera)))
                nova_duracao = gerar_tempo_servico(config)
                maquina["amostra_atual"] = prox_amostra
                maquina["tempo_inicio_atual"] = tempo_atual
                fel.append((tempo_atual + nova_duracao, "SAIDA", prox_amostra))
                fel.sort(key=lambda evento: evento[0])
            else:
                maquina["ocupada"] = False
                maquina["amostra_atual"] = None
                maquina["tempo_inicio_atual"] = None

    tempo_total_sim = max(tempo_atual, tempo_limite)
    historico_fila.append((tempo_total_sim, len(fila_espera)))

    # Métricas das amostras analisadas
    volume_concluido = len(log_amostras)
    concluidas_no_turno = sum(1 for a in log_amostras if a["tempo_saida"] <= tempo_limite)
    esperas = [a["tempo_espera"] for a in log_amostras]
    esperas_urgentes = [a["tempo_espera"] for a in log_amostras if a["prioridade"] == URGENTE]
    esperas_rotina = [a["tempo_espera"] for a in log_amostras if a["prioridade"] == ROTINA]

    if volume_concluido > 0:
        wq_medio = sum(esperas) / volume_concluido
        w_medio = sum(a["tempo_espera"] + a["tempo_servico"] for a in log_amostras) / volume_concluido
        espera_maxima = max(esperas)
        pct_sem_espera = sum(1 for e in esperas if e == 0) / volume_concluido * 100.0
    else:
        wq_medio = 0.0
        w_medio = 0.0
        espera_maxima = 0.0
        pct_sem_espera = 0.0

    # Fila média = área debaixo do gráfico da fila / tempo total
    area_fila = 0.0
    for i in range(len(historico_fila) - 1):
        t0, tam0 = historico_fila[i]
        t1, _ = historico_fila[i + 1]
        area_fila += tam0 * (t1 - t0)
    lq_medio = area_fila / tempo_total_sim
    pico_fila = max(tamanho for _, tamanho in historico_fila)

    ocupacao_por_maquina = {}
    for m in maquinas:
        ocup_pct = (m["tempo_ocupado_total"] / tempo_total_sim) * 100.0
        ocupacao_por_maquina[m["id"]] = round(ocup_pct, 2)

    rho_medio = sum(ocupacao_por_maquina.values()) / len(maquinas)

    return {
        "volume_recebido": contador_amostras,
        "volume_concluido": volume_concluido,
        "concluidas_no_turno": concluidas_no_turno,
        "por_analisar": len(fila_espera),
        "rejeitadas": rejeitadas,
        "wq_medio": round(wq_medio, 2),
        "urgentes_concluidas": len(esperas_urgentes),
        "wq_urgentes": round(media(esperas_urgentes), 2),
        "wq_rotina": round(media(esperas_rotina), 2),
        "espera_maxima": round(espera_maxima, 2),
        "pct_sem_espera": round(pct_sem_espera, 2),
        "w_medio": round(w_medio, 2),
        "lq_medio": round(lq_medio, 2),
        "pico_fila": pico_fila,
        "rho_medio": round(rho_medio, 2),
        "ocupacao_por_maquina": ocupacao_por_maquina,
        "historico_fila": historico_fila,
        "log_amostras": log_amostras,
        "tempo_total": round(tempo_total_sim, 2),
    }

METRICAS = [
    ("volume_recebido", "Amostras recebidas"),
    ("volume_concluido", "Amostras concluídas (total)"),
    ("concluidas_no_turno", "Concluídas dentro do turno"),
    ("por_analisar", "Por analisar no fim"),
    ("rejeitadas", "Rejeitadas por degradação"),
    ("wq_medio", "Espera média Wq (min)"),
    ("urgentes_concluidas", "Urgentes concluídas"),
    ("wq_urgentes", "Espera média das urgentes (min)"),
    ("wq_rotina", "Espera média da rotina (min)"),
    ("espera_maxima", "Espera máxima (min)"),
    ("pct_sem_espera", "Amostras sem espera (%)"),
    ("w_medio", "Turnaround médio W (min)"),
    ("lq_medio", "Fila média Lq (amostras)"),
    ("pico_fila", "Pico da fila (amostras)"),
    ("rho_medio", "Ocupação média rho (%)"),
    ("tempo_total", "Tempo total simulado (min)"),
]

def media_de_simulacoes(config: dict, repeticoes: int) -> dict[str, float]:
    """
    Repete a simulação várias vezes e devolve a média de cada métrica.
    Uma só simulação depende muito da sorte; a média é mais fiável.
    """
    resultados = [executar_simulacao(config) for _ in range(repeticoes)]
    medias = {}
    for chave, _ in METRICAS:
        medias[chave] = sum(r[chave] for r in resultados) / repeticoes
    return medias

if __name__ == "__main__":
    # Reproduz as tabelas de cenários do README
    REPETICOES = 200
    cenarios = [
        ("4 máquinas", {**CONFIG_PADRAO}),
        ("2 máquinas", {**CONFIG_PADRAO, "num_maquinas": 2}),
        ("2 máquinas, sem drenar a fila", {**CONFIG_PADRAO, "num_maquinas": 2, "drain_queue": False}),
        ("2 máquinas, 20% de urgentes", {**CONFIG_PADRAO, "num_maquinas": 2, "pct_urgentes": 20.0}),
        ("3 máquinas", {**CONFIG_PADRAO, "num_maquinas": 3}),
        ("2 máquinas rápidas (4 min)", {**CONFIG_PADRAO, "num_maquinas": 2,
                                        "mean_service_time": 4.0, "service_std_dev": 1.0}),
        ("2 máquinas, prazo de 90 min", {**CONFIG_PADRAO, "num_maquinas": 2, "tempo_max_espera": 90.0}),
        ("2 máquinas, prazo de 90 min, 20% de urgentes", {**CONFIG_PADRAO, "num_maquinas": 2,
                                                          "tempo_max_espera": 90.0, "pct_urgentes": 20.0}),
    ]
    np.random.seed(42)
    for nome, cfg in cenarios:
        medias = media_de_simulacoes(cfg, REPETICOES)
        print(f"\n{nome} (média de {REPETICOES} simulações)")
        for chave, descricao in METRICAS:
            print(f"  {descricao}: {medias[chave]:.2f}")
