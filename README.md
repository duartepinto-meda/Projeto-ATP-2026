# Simulador de Laboratório de Análises Clínicas (ATP 2026)

- **UC:** Algoritmos e Técnicas de Programação (2026/2027)
- **Instituição:** Universidade do Minho
- **Autores:** José Duarte de Oliveira Pinto (a110647), Meira [Nome Completo e Número de Aluno]

Aplicação desenvolvida em Python que utiliza **Simulação de Eventos Discretos (DES)** para modelar um turno de trabalho num laboratório de análises clínicas com múltiplos analisadores em paralelo, fila de espera FIFO, interface gráfica interativa e visualização analítica.

## 1. Estrutura do Projeto

- `main.py` — Ponto de entrada da aplicação.
- `motor_simulacao.py` — Motor de simulação de eventos discretos (FEL, fila FIFO, cálculo de KPIs).
- `interface.py` — Interface gráfica em `FreeSimpleGUI` (configuração modal, persistência JSON, cartões de KPIs e tabela de amostras).
- `graficos.py` — Geração dos 4 gráficos analíticos em `matplotlib`.
- `cenario_2_maquinas.json` — Exemplo de cenário guardado em JSON (gargalo com 2 máquinas).
- `requirements.txt` — Lista de dependências necessárias (`FreeSimpleGUI`, `numpy`, `matplotlib`).

## 2. Como Executar

1. Instalar as dependências:
   pip install -r requirements.txt

2. Executar a aplicação:
   python main.py

## 3. Metodologia e Indicadores (KPIs)

O motor de simulação recorre a uma **Lista de Eventos Futuros (FEL)** para avançar o relógio diretamente entre eventos relevantes (chegada de uma amostra ou fim de análise), em vez de iterar segundo a segundo. Quando todas as máquinas estão ocupadas, as amostras aguardam numa fila única com disciplina **FIFO** (*First In, First Out*). Os tempos entre chegadas e de serviço são gerados com recurso à biblioteca `numpy`.

No final do turno, a interface apresenta **5 indicadores de desempenho (KPIs)**:

- **Volume Concluído:** Número total de amostras totalmente analisadas durante o turno.
- **Espera Média (Wq):** Tempo médio (em minutos) que cada amostra aguarda na fila antes de entrar num analisador.
- **Turnaround Médio (W):** Tempo médio total de permanência no laboratório (espera + tempo de serviço).
- **Fila Média (Lq):** Número médio ponderado de amostras retidas na fila ao longo do turno.
- **Ocupação Média (rho):** Percentagem média do tempo em que os analisadores estiveram em funcionamento.

## 4. Visualização Gráfica (`graficos.py`)

Após executar uma simulação, o botão **Ver Gráficos** gera 4 representações em `matplotlib`:

1. **Evolução da Fila de Espera ao Longo do Turno:** Gráfico de degraus (`step`) que ilustra o comportamento discreto do número de amostras em espera.
2. **Taxa de Ocupação por Analisador (%):** Gráfico de barras comparando a carga de trabalho individual de cada máquina.
3. **Distribuição dos Tempos de Espera (Wq):** Histograma que evidencia a concentração de amostras com espera reduzida face aos picos ocasionais.
4. **Análise de Gargalos (Wq vs. λ):** Curva de sensibilidade variando a taxa de chegada (λ) entre 10 e 60 amostras/hora para identificar o ponto de saturação do laboratório.

## 5. Análise de Cenários Testados (λ = 20 amostras/h, 480 min)

| Métrica | 4 Máquinas (Padrão) | 2 Máquinas (Gargalo) |
| :--- | :---: | :---: |
| **Volume Concluído** | 155 amostras | 153 amostras |
| **Espera Média (Wq)** | 1.22 min | 93.55 min |
| **Turnaround Médio (W)** | 9.22 min | 101.5 min |
| **Fila Média (Lq)** | 0.39 | 23.17 |
| **Ocupação Média (rho)** | 63.57% | 98.48% |

Com 4 máquinas o sistema absorve confortavelmente a procura. Ao reduzir para 2 máquinas, a ocupação encosta nos 98.5% e forma-se um gargalo severo. Adicionalmente, a análise de gargalos variando λ entre 10 e 60 amostras/h mostra que, para 4 máquinas, o tempo de espera dispara de forma acentuada a partir de λ = 30 amostras/hora.

## 6. Conclusão

Este projeto permitiu aplicar conceitos de Simulação de Eventos Discretos, modularização de código, persistência de dados em JSON e construção de interfaces gráficas em Python. Os resultados demonstram na prática como o dimensionamento dos recursos impacta diretamente os tempos de espera e a eficiência operacional de um laboratório clínico.
