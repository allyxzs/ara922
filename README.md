# ARA 922 — Energia

![Demonstração do ARA 922](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="Logo do ARA 922: usina em corte com turbina, medidor de latão e tanque-bateria">

> Geração, rede e transição energética inteligente — dentro da sua usina em corte, sem sair da máquina.

Ferramenta **local e privada** da família ARA: curvas horárias de carga e
geração (solar, eólica, hidro) lidas de um CSV local, com **balanço
horário**, **bateria simulada** (capacidade, SOC e eficiência declarados) e
**emissões** com fatores declarados. Python só com a stdlib, zero
dependências, sem rede, sem nuvem.

> **Honestidade científica:** o dia de `exemplo/curvas.csv` é **sintético**,
> a bateria é uma **simulação de brinquedo** (passo horário, eficiência fixa
> de 92%) e os fatores de emissão são **valores declarados de ordem de
> grandeza** (solar 45 · eólica 11 · hidro 24 · rede 420 gCO2/kWh). Nada
> aqui mede nem controla uma rede real — traga suas curvas para estudar o
> seu caso.

## O que a demo mostra (valores conferidos)

```
$ ./bin/ara922 demo
Carga do dia: 16.625 kWh · geração local: 17.980 kWh (solar 3.900 · eólica 6.520 · hidro 7.560)
Pico de carga: 985 kW às 19h · maior excedente: 255 kW às 2h · pior déficit: -300 kW às 19h
Sem bateria: excedente 2.480 kWh · déficit (rede) 1.125 kWh · autossuficiência horária 93,2%

Bateria simulada de 600 kWh (SOC inicial 50%, eficiência 92%):
  carregou 407,0 kWh do excedente · entregou 557,0 kWh à carga
  déficit restante 568,0 kWh · excedente descartado 2.073,0 kWh · SOC final 69,0 kWh

Emissões com fatores declarados (gCO2/kWh: solar 45 · eólica 11 · hidro 24 · rede 420):
  total 667,2 kg CO2 · se tudo viesse da rede: 6.982,5 kg · evitado 6.315,3 kg
```

A lição do dia: gerar mais do que se consome (17.980 × 16.625 kWh) **não**
zera a importação — o excedente cai de madrugada e ao meio-dia, o déficit no
pico das 19h. Dobrar a bateria para 1.200 kWh derruba o déficit restante de
568,0 para **16,0 kWh** (`./bin/ara922 bateria --capacidade 1200`).

![Usina em corte com turbinas, medidor e tanque-bateria](assets/print.png)

![Curvas de carga e geração do dia de exemplo](assets/grafico.svg)

## Como rodar

Requer Python ≥ 3.10, sem instalar nada.

```sh
./bin/ara922 demo                          # demonstração determinística
./bin/ara922 balanco                       # tabela horária de exemplo/curvas.csv
./bin/ara922 balanco minhas-curvas.csv     # seu CSV, mesmo formato
./bin/ara922 bateria --capacidade 1200 --soc-inicial 50
./bin/ara922 emissoes                      # fatores declarados, por fonte
./bin/ara922 grafico assets/grafico.svg    # regenera o gráfico
./bin/ara922 serve                         # http://127.0.0.1:9220/
```

### Formato do CSV de curvas

```csv
hora,carga_kw,solar_kw,eolica_kw,hidro_kw
0,430,0,310,300
12,830,520,185,320
19,985,15,330,340
```

Uma linha por hora (0–23), potências médias em kW; kWh do dia = soma das
horas. Saldo positivo = excedente; negativo = importa da rede (ou descarrega
a bateria, na simulação).

## Interface web

`./bin/ara922 serve` abre a **usina em corte** em <http://127.0.0.1:9220/>
(só localhost): sala das turbinas girando, medidor de latão da
autossuficiência, tanque-bateria cujo nível responde à simulação e as
barras de saldo por hora. Ajuste capacidade e SOC inicial e clique em
“Simular o dia”.

### API JSON local

| Rota | Descrição |
| --- | --- |
| `GET /api/health` | `{ok, agente, nome, porta}` |
| `GET /api/demo` | balanço, bateria, emissões e as 24 horas |
| `POST /api/simular` | `{"capacidade_kwh":1200,"soc_inicial_pct":50}` |

## Testes

```sh
make test    # python3 -m unittest discover -s tests -v
make check   # testes + gráfico byte a byte + demo
```

Cobrem o balanço do exemplo, a eficiência da bateria (carregar e
descarregar), as emissões, a igualdade entre `exemplo/curvas.csv` e o CSV
embutido, a CLI e o servidor (health, página, demo e `POST /api/simular`).

## Privacidade

Tudo roda na sua máquina: o servidor escuta só em `127.0.0.1:9220`, nenhum
dado é enviado para fora e não há dependências externas para baixar.

## Licença

MIT — veja [LICENSE](LICENSE). Copyright (c) 2026 allyxzs.
