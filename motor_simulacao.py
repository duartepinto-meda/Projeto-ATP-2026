import numpy as np
CONFIG_PADRAO = {
    "lambda_rate": 20.0,               # amostras que chegam por hora
    "num_maquinas": 4,                 # número de máquinas a trabalhar
    "service_distribution": "normal",  # tipo de distribuição: normal, exponential ou uniform
    "mean_service_time": 8.0,          # tempo médio de cada análise (minutos)
    "service_std_dev": 2.0,            # desvio-padrão (minutos)
    "simulation_time": 480.0,          # duração do turno (8h = 480 minutos)
    "drain_queue": True,               # terminar as amostras que ainda estejam na fila no fim
    "t_minimo": 1.0                    # tempo mínimo de uma análise (minutos)
}

def gerar_intervalo_chegada(lambda_rate_hora):
    """
    Calcula quantos minutos passam até chegar a próxima amostra.
    """
    lambda_por_minuto = lambda_rate_hora / 60.0
    media_intervalo = 1.0 / lambda_por_minuto
    return float(np.random.exponential(scale=media_intervalo))


def gerar_tempo_servico(config):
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

def executar_simulacao(config):
    """
    Executa uma simulação de eventos discretos (DES) completa
    para o laboratório de análises clínicas.
    """
    tempo_limite = config["simulation_time"]
    num_maquinas = config["num_maquinas"]
    drain_queue = config.get("drain_queue", True)

    # 1. Estado das máquinas (analisadores em paralelo)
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

    # 2. Fila de espera FIFO e Lista de Eventos Futuros (FEL)
    fila_espera = []
    fel = []  # lista de tuplos: (tempo_evento, tipo_evento, id_amostra)

    # 3. Registos para calcular as métricas e gráficos no fim
    log_amostras = []
    historico_fila = [(0.0, 0)]  # (tempo, tamanho_da_fila)
    chegadas_registo = {}        # guarda a hora de chegada de cada amostra
    contador_amostras = 0
    # 4. Gerar todas as chegadas de amostras até ao fim do turno
    tempo_chegada = gerar_intervalo_chegada(config["lambda_rate"])
    while tempo_chegada < tempo_limite:
        contador_amostras += 1
        id_amostra = f"A_{contador_amostras:03d}"
        chegadas_registo[id_amostra] = tempo_chegada
        fel.append((tempo_chegada, "CHEGADA", id_amostra))
        tempo_chegada += gerar_intervalo_chegada(config["lambda_rate"])

    # Ordenar a FEL por tempo de ocorrência (do mais cedo para o mais tarde)
    fel.sort(key=lambda evento: evento[0])
    # 5. Ciclo principal da Simulação de Eventos Discretos (DES)
    tempo_atual = 0.0
    while fel:
        tempo_atual, tipo_evento, id_amostra = fel.pop(0)

        # Se drain_queue for False, paramos quando o relógio passar do fim do turno
        if not drain_queue and tempo_atual > tempo_limite:
            break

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
                fila_espera.append(id_amostra)
                historico_fila.append((tempo_atual, len(fila_espera)))

        elif tipo_evento == "SAIDA":
            # Encontrar a máquina que estava a processar esta amostra
            maquina = None
            for m in maquinas:
                if m["amostra_atual"] == id_amostra:
                    maquina = m
                    break

            t_chegada = chegadas_registo[id_amostra]
            t_inicio = maquina["tempo_inicio_atual"]
            duracao = tempo_atual - t_inicio
            espera = t_inicio - t_chegada

            # Atualizar o tempo ocupado total da máquina
            maquina["tempo_ocupado_total"] += duracao

            # Guardar o registo completo da amostra concluída
            log_amostras.append({
                "id": id_amostra,
                "tempo_chegada": round(t_chegada, 2),
                "tempo_inicio": round(t_inicio, 2),
                "tempo_saida": round(tempo_atual, 2),
                "tempo_espera": round(espera, 2),
                "tempo_servico": round(duracao, 2),
                "maquina": maquina["id"],
            })

            # Se houver amostras na fila, atender logo a próxima (FIFO)
            if fila_espera:
                prox_amostra = fila_espera.pop(0)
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
    # 6. Cálculo das métricas finais
    tempo_total_sim = max(tempo_atual, tempo_limite)
    volume_concluido = len(log_amostras)

    if volume_concluido > 0:
        wq_medio = sum(a["tempo_espera"] for a in log_amostras) / volume_concluido
        w_medio = sum(a["tempo_espera"] + a["tempo_servico"] for a in log_amostras) / volume_concluido
    else:
        wq_medio = 0.0
        w_medio = 0.0

    # Comprimento médio da fila (Lq) ponderado no tempo
    area_fila = 0.0
    for i in range(len(historico_fila) - 1):
        t0, tam0 = historico_fila[i]
        t1, _ = historico_fila[i + 1]
        area_fila += tam0 * (t1 - t0)
    # Somar o último intervalo até ao fim da simulação
    t_ult, tam_ult = historico_fila[-1]
    area_fila += tam_ult * max(0.0, tempo_total_sim - t_ult)
    lq_medio = area_fila / tempo_total_sim if tempo_total_sim > 0 else 0.0

    # Taxa de ocupação (%) por máquina e global (rho)
    ocupacao_por_maquina = {}
    for m in maquinas:
        ocup_pct = (m["tempo_ocupado_total"] / tempo_total_sim) * 100.0 if tempo_total_sim > 0 else 0.0
        ocupacao_por_maquina[m["id"]] = round(min(ocup_pct, 100.0), 2)

    rho_medio = sum(ocupacao_por_maquina.values()) / len(maquinas) if maquinas else 0.0

    return {
        "volume_recebido": contador_amostras,
        "volume_concluido": volume_concluido,
        "wq_medio": round(wq_medio, 2),
        "w_medio": round(w_medio, 2),
        "lq_medio": round(lq_medio, 2),
        "rho_medio": round(rho_medio, 2),
        "ocupacao_por_maquina": ocupacao_por_maquina,
        "historico_fila": historico_fila,
        "log_amostras": log_amostras,
        "tempo_total": round(tempo_total_sim, 2),
    }            

if __name__ == "__main__":
    resultados = executar_simulacao(CONFIG_PADRAO)
    print(f"Amostras recebidas: {resultados['volume_recebido']}")
    print(f"Amostras concluídas: {resultados['volume_concluido']}")
    print(f"Espera média (Wq): {resultados['wq_medio']} min")
    print(f"Turnaround médio (W): {resultados['w_medio']} min")
    print(f"Fila média (Lq): {resultados['lq_medio']} amostras")
    print(f"Ocupação média (rho): {resultados['rho_medio']}%")
    print(f"Ocupação por máquina: {resultados['ocupacao_por_maquina']}")