# Simulador de Laboratório de Análises Clínicas (ATP 2026)

Aplicação em Python que utiliza **Simulação de Eventos Discretos (DES)** para modelar um turno de trabalho num laboratório de análises clínicas com múltiplos analisadores em paralelo, fila de espera FIFO, interface gráfica interativa e visualização analítica.

## Estrutura do Projeto

- `main.py` — Ponto de entrada da aplicação.
- `motor_simulacao.py` — Motor de simulação de eventos discretos (FEL, fila FIFO, cálculo de KPIs).
- `interface.py` — Interface gráfica em `FreeSimpleGUI` (configuração modal, persistência JSON, cartões de KPIs e tabela de amostras).
- `graficos.py` — Geração dos 4 gráficos analíticos em `matplotlib`.
- `cenario_2_maquinas.json` — Exemplo de cenário guardado em JSON.

## Como Executar

1. Instalar as dependências:
pip install -r requirements.txt
2. Executar a aplicação:
python main.py

## Análise de Cenários Testados (λ = 20 amostras/h, 480 min)

| Métrica | 4 Máquinas (Padrão) | 2 Máquinas (Gargalo) |
| :--- | :---: | :---: |
| **Volume Concluído** | 155 amostras | 153 amostras |
| **Espera Média (Wq)** | 1.22 min | 93.55 min |
| **Turnaround Médio (W)** | 9.22 min | 101.5 min |
| **Fila Média (Lq)** | 0.39 | 23.17 |
| **Ocupação Média (rho)** | 63.57% | 98.48% |

Com 4 máquinas o sistema absorve bem a procura. Ao reduzir para 2 máquinas, a ocupação encosta nos 98.5% e forma-se um gargalo severo. Adicionalmente, a análise de gargalos variando λ entre 10 e 60 amostras/h mostra que, para 4 máquinas, o tempo de espera dispara de forma acentuada a partir de λ = 30 amostras/hora.