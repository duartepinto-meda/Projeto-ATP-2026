# Simulador de Laboratório de Análises Clínicas (ATP 2026)

- **UC:** Algoritmos e Técnicas de Programação (2026/2027)
- **Instituição:** Universidade do Minho
- **Autores:** José Duarte de Oliveira Pinto (a110647), Sofia Araújo Meirinhos (a109855)

Aplicação desenvolvida em Python que utiliza **Simulação de Eventos Discretos (DES)** para modelar um turno de trabalho num laboratório de análises clínicas com vários analisadores em paralelo, fila de espera FIFO, triagem opcional de amostras urgentes, rejeição de amostras degradadas, interface gráfica e gráficos de análise.

## 1. Estrutura do Projeto

- `main.py` — Ponto de entrada da aplicação.
- `motor_simulacao.py` — Motor de simulação (FEL, fila de espera com prioridades, métricas) e validação dos parâmetros.
- `interface.py` — Interface gráfica em `FreeSimpleGUI` (configuração, cenários em JSON, cartões de KPIs, tabela de amostras e gráficos).
- `graficos.py` — Criação dos 4 gráficos em `matplotlib`.
- `cenario_2_maquinas.json` — Exemplo de cenário guardado (gargalo com 2 máquinas).
- `cenario_urgencias.json` — Exemplo de cenário com 2 máquinas e 20% de amostras urgentes.
- `cenario_degradacao.json` — O mesmo cenário, com um prazo máximo de 90 minutos na fila.
- `requirements.txt` — Dependências (`FreeSimpleGUI`, `numpy`, `matplotlib`).

## 2. Como Executar

1. Instalar as dependências: `pip install -r requirements.txt`
2. Executar a aplicação: `python main.py`

Na janela é possível configurar os parâmetros, guardar e carregar cenários em JSON, executar a simulação, ver os gráficos, guardá-los em PNG ou PDF e limpar os dados. Os parâmetros são validados antes de serem aceites, tanto no formulário como nos ficheiros JSON.

## 3. Modelo de Simulação

- **Chegadas:** processo de Poisson. O tempo entre chegadas segue uma distribuição exponencial, com λ convertido de amostras/hora para amostras/minuto.
- **Tempo de análise:** distribuição normal, exponencial ou uniforme, nunca inferior a 1 minuto. Na uniforme, o intervalo é [média − desvio, média + desvio].
- **Fila:** única, com disciplina FIFO (*First In, First Out*) dentro de cada prioridade.
- **Fim do turno:** deixam de chegar amostras e as análises já iniciadas terminam sempre. Com `drain_queue` ativo, a fila que sobra também é analisada; sem ele, essas amostras ficam por analisar.

O motor usa uma **Lista de Eventos Futuros (FEL)** para avançar o relógio diretamente de evento em evento.

### Triagem com prioridades (funcionalidade extra)

Cada amostra que chega é classificada como **urgente** (prioridade 1) ou de **rotina** (prioridade 2). O parâmetro `pct_urgentes` indica a percentagem de urgentes e é 0 por omissão; nesse caso, a fila é FIFO simples.

- As urgentes passam à frente das amostras de rotina que estão na fila.
- Entre amostras com a mesma prioridade, mantém-se a ordem de chegada.
- Uma análise já iniciada nunca é interrompida, por isso uma amostra urgente também pode ter de esperar.

É uma versão simplificada, com dois níveis, da ideia da triagem de Manchester. Na tabela da interface, as amostras urgentes aparecem destacadas a laranja.

### Degradação de amostras (funcionalidade extra)

Uma amostra biológica não pode esperar indefinidamente. O parâmetro `tempo_max_espera` define o prazo máximo na fila, em minutos, e é 0 por omissão (sem limite).

- Quando uma amostra entra na fila, é agendado na FEL um evento `DEGRADACAO` para o fim do seu prazo.
- Se a amostra ainda estiver na fila nesse instante, é retirada e contada como **rejeitada por degradação**.
- Se já tiver começado a ser analisada, o evento é ignorado.
- Sem `drain_queue`, as amostras que estão na fila no fim do turno contam como "por analisar" e não como rejeitadas.

### Fluxo de eventos

```mermaid
flowchart TD
    A[Gerar todas as chegadas do turno] --> B{Há eventos na FEL?}
    B -- Não --> Z[Calcular as métricas]
    B -- Sim --> C[Retirar o próximo evento e avançar o relógio]
    C --> D{Tipo de evento}
    D -- CHEGADA --> E{Há uma máquina livre?}
    E -- Sim --> F[Ocupar a máquina e agendar a SAIDA]
    E -- Não --> G[Colocar a amostra na fila e agendar a DEGRADACAO, se houver prazo]
    D -- DEGRADACAO --> L{A amostra ainda está na fila?}
    L -- Sim --> M[Retirar da fila e contar como rejeitada]
    L -- Não --> B
    D -- SAIDA --> H[Registar a amostra concluída]
    H --> I{Há fila e pode ser atendida?}
    I -- Sim --> J[Retirar a primeira da fila e agendar a sua SAIDA]
    I -- Não --> K[Libertar a máquina]
    F --> B
    G --> B
    M --> B
    J --> B
    K --> B
```

## 4. Métricas

- **Concluídas / Recebidas:** amostras analisadas e amostras que chegaram.
- **Concluídas no Turno:** amostras cuja análise terminou antes do fim do turno.
- **Por Analisar:** amostras que ficaram na fila no fim (só sem `drain_queue`).
- **Rejeitadas:** amostras retiradas da fila por terem ultrapassado o prazo de degradação.
- **Espera Média (Wq), Espera Máxima e Sem Espera:** tempo na fila e percentagem de amostras atendidas de imediato.
- **Espera Urgentes e Espera Rotina:** tempo médio na fila de cada prioridade.
- **Turnaround (W):** tempo médio total no laboratório (espera + análise).
- **Fila Média (Lq) e Pico da Fila:** tamanho médio da fila, ponderado pelo tempo, e tamanho máximo.
- **Ocupação (rho):** percentagem do tempo total simulado em que os analisadores estiveram a trabalhar.

Os tempos de espera e o turnaround só contam as amostras analisadas.

## 5. Gráficos

O botão **Ver Gráficos** mostra os 4 gráficos dentro da janela principal e o botão **Guardar Gráficos** exporta-os para um ficheiro PNG ou PDF:

1. **Evolução da Fila de Espera**, com a fila média (Lq).
2. **Taxa de Ocupação por Analisador**, com a ocupação média (rho).
3. **Distribuição dos Tempos de Espera**, com a espera média (Wq). Quando há urgentes, aparecem numa cor diferente.
4. **Análise de Gargalos (Wq vs. λ)**, com λ entre 10 e 60 amostras/hora e a capacidade máxima do laboratório. Cada ponto é a média de 10 simulações. Este estudo ignora o prazo de degradação, porque as amostras rejeitadas não entram na média e a espera pareceria descer com o laboratório sobrecarregado.

## 6. Análise de Cenários (λ = 20 amostras/h, turno de 480 min)

Como cada simulação depende de valores aleatórios, a tabela apresenta a **média de 200 simulações** por cenário. Pode ser reproduzida com `python motor_simulacao.py`.

| Métrica | 4 máquinas | 2 máquinas | 2 máquinas, sem drenar |
|---|---|---|---|
| Amostras recebidas | 160.09 | 160.26 | 159.83 |
| Amostras concluídas (total) | 160.09 | 160.26 | 119.06 |
| Concluídas dentro do turno | 156.94 | 117.14 | 117.06 |
| Por analisar no fim | 0.00 | 0.00 | 40.77 |
| Espera média Wq (min) | 1.20 | 83.97 | 61.04 |
| Espera máxima (min) | 9.51 | 169.92 | 124.21 |
| Amostras sem espera | 65.04% | 2.36% | 3.14% |
| Turnaround médio W (min) | 9.20 | 91.98 | 69.06 |
| Fila média Lq | 0.40 | 20.67 | 20.83 |
| Pico da fila | 5.20 | 42.94 | 42.58 |
| Ocupação média rho | 65.77% | 98.48% | 98.18% |
| Tempo total simulado (min) | 487.16 | 651.25 | 485.88 |

**Capacidade.** Cada analisador faz em média 60 / 8 = 7.5 análises por hora. Com 4 máquinas, a capacidade é de 30 amostras/hora, acima das 20 que chegam. Com 2 máquinas é de apenas 15 amostras/hora, por isso a fila cresce durante todo o turno.

**4 máquinas.** O laboratório responde bem à procura: cerca de 65% das amostras não esperam e a espera média é de 1.2 minutos.

**2 máquinas.** Só cerca de 117 das 160 amostras ficam prontas dentro do turno. Para analisar as restantes, o laboratório tem de funcionar, em média, mais 171 minutos (quase 3 horas).

**2 máquinas, sem drenar a fila.** O trabalho termina perto da hora de fecho, mas cerca de 41 amostras ficam por analisar. A espera média parece menor, mas apenas porque essas amostras não entram no cálculo.

**Ponto de saturação.** Com 4 máquinas, a espera começa a subir de forma acentuada perto de λ = 30 amostras/hora, que é a capacidade máxima do laboratório. Acima desse valor chegam mais amostras do que as que podem ser analisadas.

### Efeito da triagem

Com 2 máquinas, comparou-se a fila FIFO simples com um cenário em que 20% das amostras são urgentes (média de 200 simulações):

| Métrica | FIFO simples | Com 20% de urgentes |
|---|---|---|
| Espera média global Wq (min) | 83.97 | 82.48 |
| Espera média das urgentes (min) | — | 3.25 |
| Espera média da rotina (min) | 83.97 | 102.16 |
| Espera máxima (min) | 169.92 | 174.23 |
| Concluídas dentro do turno | 117.14 | 116.99 |
| Ocupação média rho | 98.48% | 98.42% |

As urgentes esperam cerca de 3 minutos, mesmo com o laboratório saturado. Em troca, a espera da rotina sobe cerca de 18 minutos. A espera média global e as amostras concluídas no turno quase não mudam: a triagem não aumenta a capacidade do laboratório, apenas altera quem espera. As pequenas diferenças nestes valores devem-se à aleatoriedade das simulações.

### Efeito da degradação

Ainda com 2 máquinas, aplicou-se um prazo máximo de 90 minutos na fila (média de 200 simulações):

| Métrica | Sem prazo | Prazo de 90 min | Prazo de 90 min e 20% de urgentes |
|---|---|---|---|
| Amostras recebidas | 160.26 | 159.12 | 159.52 |
| Amostras concluídas (total) | 160.26 | 139.53 | 137.67 |
| Rejeitadas por degradação | 0.00 | 19.59 | 21.85 |
| Espera média Wq (min) | 83.97 | 55.99 | 46.49 |
| Espera média das urgentes (min) | — | — | 3.31 |
| Concluídas dentro do turno | 117.14 | 117.02 | 116.86 |

Com o prazo, perdem-se cerca de 20 amostras por turno (12%), que teriam de ser colhidas de novo. A espera média desce, mas isso não é uma melhoria: as amostras que mais esperaram foram rejeitadas e deixaram de contar para a média. A triagem mantém a espera das urgentes perto dos 3 minutos, mas não evita as rejeições.

### Soluções para eliminar o gargalo

Partindo do laboratório com 2 máquinas, compararam-se três formas de aumentar a capacidade (λ = 20 amostras/h, média de 200 simulações). As máquinas rápidas demoram metade do tempo: 4 minutos em média, com desvio-padrão de 1 minuto.

| Métrica | 2 normais | 3 normais | 4 normais | 2 rápidas |
|---|---|---|---|---|
| Capacidade (amostras/h) | 15 | 22.5 | 30 | 30 |
| Espera média Wq (min) | 83.97 | 7.17 | 1.20 | 1.66 |
| Espera máxima (min) | 169.92 | 24.66 | 9.51 | 10.09 |
| Turnaround médio W (min) | 91.98 | 15.14 | 9.20 | 5.66 |
| Concluídas dentro do turno | 117.14 | 154.57 | 156.94 | 157.94 |
| Ocupação média rho | 98.48% | 86.04% | 65.77% | 66.12% |

- **Acrescentar uma máquina (3 normais)** elimina o gargalo: a capacidade passa a ser superior à procura e a espera média cai de 84 para 7 minutos. No entanto, a ocupação de 86% deixa pouca margem para picos de procura.
- **Trocar 3 máquinas normais por 2 rápidas** reduz a espera média de 7.2 para 1.7 minutos e o turnaround de 15.1 para 5.7 minutos, com menos equipamentos.
- **4 normais ou 2 rápidas** têm a mesma capacidade e esperas parecidas. As rápidas entregam os resultados mais cedo, porque cada análise demora menos; em contrapartida, se uma avariar, perde-se metade da capacidade, em vez de um quarto.
- **A triagem e o prazo de degradação não eliminam o gargalo**, porque não aumentam a capacidade.

Para esta procura, a troca por 2 máquinas rápidas é a melhor solução em tempo de resposta. Se não for possível, a terceira máquina normal já resolve o essencial. O modelo não considera custos nem avarias, que teriam de ser pesados na decisão real.

## 7. Conclusão

Este projeto permitiu aplicar conceitos de Simulação de Eventos Discretos, modularização de código, persistência de dados em JSON e construção de interfaces gráficas em Python. Os resultados mostram como o número de analisadores influencia diretamente os tempos de espera e a capacidade de resposta de um laboratório clínico, e que a triagem protege as amostras urgentes, mas não resolve a falta de capacidade. Para eliminar o gargalo é preciso aumentar a capacidade acima da procura, com mais analisadores ou com analisadores mais rápidos.
