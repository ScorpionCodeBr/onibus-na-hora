# Ônibus na Hora — Kit Municipal de GTFS

**Da planilha que a prefeitura já tem para a tabela de horários que
todo aplicativo de passageiro entende — sem servidor, sem hardware,
sem fornecedor.**

Fora das capitais, o horário do ônibus muitas vezes só existe no papel,
na garagem da operadora. O ITDP Brasil (2024) constatou que 62% dos
sistemas de ônibus brasileiros já têm dados GTFS, mas só 35% publicam —
e a Lei nº 15.432/2026 torna obrigatória, a partir de junho de 2027, a
publicação ativa da oferta de serviço planejada e realizada (art. 14,
V). Este kit é a ponte passo a passo para o município pequeno:

1. **Modelos → GTFS.** Preencha planilhas CSV simples (agência, pontos,
   linhas, calendário, viagens e horários); o conversor emite um GTFS
   zipado e válido, que Google Maps e aplicativos de transporte já
   consomem.
2. **Validador em linguagem simples.** Conferências estruturais —
   arquivos e campos obrigatórios, integridade referencial, sanidade
   dos horários, códigos duplicados — relatadas como instruções que um
   servidor não técnico consegue executar.
3. **Tarifas (opcional).** Preenchendo `fare_attributes` /
   `fare_rules`, o feed leva a tarifa (preço, moeda, forma de
   pagamento, integração); o validador confere e o aplicativo mostra a
   tarifa. Sem eles, o feed continua válido.
4. **Trajetos no mapa (opcional).** Preencha `shapes` com uma lista de
   pontos do mapa (uma linha por ponto, na ordem da viagem) e ligue as
   viagens a um `shape_id`; o feed leva `shapes.txt`, o validador confere
   os pontos e o aplicativo desenha o trajeto como mapa esquemático (sem
   mapa de ruas, offline). Sem ele, o feed continua válido.
5. **Aplicativo de horários offline.** Uma página HTML estática gerada
   do feed: o passageiro busca o ponto e vê as próximas saídas
   programadas, calculadas no próprio aparelho. Depois do primeiro
   acesso, funciona sem internet.

Limites honestos: **apenas dados estáticos de horário** — sem GPS em
tempo real, sem previsão de atraso, sem hardware em lugar nenhum. A
cidade de demonstração (Vale do Rio Claro) é fictícia.

## Início rápido

```bash
PYTHONPATH=src python -m onibus_na_hora convert examples/cidade-ficticia gtfs.zip
PYTHONPATH=src python -m onibus_na_hora validate gtfs.zip
PYTHONPATH=src python -m onibus_na_hora app gtfs.zip horarios.html --lang pt
PYTHONPATH=src python -m onibus_na_hora next gtfs.zip P01 --at "2027-01-04 05:30"
```

## Leia mais

- Nota técnica: [docs/design.pt-BR.md](docs/design.pt-BR.md) ·
  [English](docs/design.md) · [Español](docs/design.es.md)
- Manifesto: [MANIFESTO.pt-BR.md](MANIFESTO.pt-BR.md)
- Roadmap e régua: [docs/ROADMAP.md](docs/ROADMAP.md)

> As ideias, a arquitetura e os métodos aqui publicados são abertos:
> **qualquer país, governo, órgão público ou regulador, instituição ou
> empresa pode aplicá-los e implementá-los — no todo ou em parte, no
> que couber à sua competência e ao seu ordenamento jurídico —
> adaptando-os à sua realidade, sem necessidade de autorização.**

Código aberto sob AGPLv3.
