# Ônibus na Hora — Nota Técnica

## 1. O problema

Fora das capitais, o passageiro de ônibus municipal muitas vezes não tem
nenhuma tabela de horários confiável: o horário mora numa folha de papel
na garagem da operadora ou na memória do motorista. Sem dados publicados,
nenhum aplicativo de mapas pode mostrar a linha, nenhum pesquisador pode
medir o serviço e o próprio município não consegue fiscalizar o que
contratou.

Os números mostram que o problema não é a ausência de dados, e sim a
ausência de publicação. Segundo o ITDP Brasil (estudo *Insumos para a
Estratégia Nacional de Mobilidade Urbana*, 2024), **62% dos sistemas de
transporte público coletivo por ônibus possuem dados em formato GTFS,
mas apenas 35% desses dados são disponibilizados publicamente**; quanto
ao GPS, 75% dos sistemas têm a tecnologia, mas **só 13% dos dados de
localização estão acessíveis** à população ou às autoridades. Fonte:
ITDP Brasil, https://itdpbrasil.org/diagnostico-realizado-pelo-itdp-aponta-para-necessidade-de-aprimorar-a-regulacao-do-transporte-publico-no-pais-2/
(consultado em 2026-12-31).

## 2. O relógio jurídico: Lei nº 15.432/2026

A Lei nº 15.432, de 13 de junho de 2026, institui o marco legal do
transporte público coletivo urbano (publicada no Diário Oficial da União
em 14 de junho de 2026; Ministério das Cidades,
https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/mobilidade-urbana/marco-legal-do-transporte-publico-coletivo,
consultado em 2026-12-31). Pelo seu art. 44, a lei entra em vigor um ano
após a publicação — **junho de 2027**. O art. 14 impõe ao titular do
serviço a transparência ativa de custos, gratuidades, tarifa, relatórios
de fiscalização e, no inciso V, da **oferta de serviço planejada e
realizada** (frota, linhas e distância percorrida), entre outros itens.

Duas precisões honestas:

- A lei **não nomeia o GTFS**. Ela exige a publicação dos dados; o GTFS
  é o padrão técnico aberto com o qual os aplicativos que o passageiro
  já usa consomem esses dados. Publicar em GTFS é a forma mais barata de
  cumprir a obrigação de transparência da oferta — mas é uma escolha
  técnica, não uma imposição literal da lei.
- Cumprir a lei inteira (custos, tarifa, indicadores) é maior do que
  este kit. Este kit cobre a fatia dos horários e itinerários — a parte
  que o passageiro sente todo dia.

Para uma prefeitura pequena, junho de 2027 é amanhã: o gargalo não é
tecnologia cara, é que ninguém mostrou, passo a passo, como transformar
a planilha que já existe na secretaria no arquivo padrão.

## 3. O que o kit faz

Três peças, todas em software livre e sem servidor:

1. **Conversor planilha → GTFS.** O servidor municipal preenche modelos
   CSV simples (agência, pontos, linhas, calendário, viagens e horários —
   abertos em qualquer programa de planilha) e o conversor emite o feed
   GTFS zipado, no formato que Google Maps, aplicativos de transporte e
   pesquisadores já consomem.
2. **Validador em linguagem simples.** Conferência estrutural completa:
   arquivos e campos obrigatórios, integridade referencial (viagem que
   aponta para ponto inexistente, linha desconhecida), sanidade dos
   horários (tempo que anda para trás, sequência duplicada), coordenadas
   e calendário. Cada erro vem com a explicação do que está errado e
   como corrigir — escrito para o servidor que preencheu a planilha, não
   para um programador.
3. **Tarifas (opcional).** Se o município preencher os modelos
   `fare_attributes.csv` (preço, moeda, forma de pagamento, regras de
   integração/baldeação) e `fare_rules.csv` (a quais linhas ou zonas a
   tarifa se aplica), o conversor emite `fare_attributes.txt` e
   `fare_rules.txt` no feed, o validador confere preço, moeda, forma de
   pagamento e referências em linguagem simples, e o aplicativo de
   horários mostra a tarifa ao passageiro. Sem os modelos, o feed
   continua válido — tarifa é camada opcional do GTFS.
4. **Trajetos no mapa (opcional).** Se o município preencher o modelo
   `shapes.csv` — uma lista simples de pontos do mapa, uma linha por
   ponto na ordem da viagem — e ligar cada viagem a um `shape_id` em
   `trips.csv`, o conversor emite `shapes.txt` no feed, o validador
   confere coordenadas, sequência dos pontos e referências das viagens
   em linguagem simples, e o aplicativo de horários desenha o trajeto
   como mapa esquemático feito só desses pontos (sem mapa de ruas, por
   isso continua offline). Sem o modelo, o feed continua válido —
   trajeto é camada opcional do GTFS.
5. **Aplicativo de horários offline gerado.** A partir do GTFS, o kit
   gera uma página estática de horários: o passageiro busca o ponto e vê
   as próximas saídas calculadas no próprio aparelho, a partir do
   horário programado. Depois do primeiro acesso, funciona **sem
   internet** — importante onde o sinal é ruim justamente no ponto de
   ônibus. A demonstração neste site usa a cidade fictícia de Vale do
   Rio Claro.

## 4. Limites honestos

- **Dados estáticos apenas.** O kit publica o horário programado. Ele
  não mostra onde o ônibus está (isso é GTFS-Realtime/GPS), não prevê
  atrasos e não substitui a fiscalização da oferta realizada.
- **Sem hardware.** Nenhum equipamento é necessário — nem no ônibus, nem
  no ponto. Se um dia o município tiver GPS, os 13% do ITDP mostram que
  publicar esses dados é outra conversa, posterior.
- **A qualidade do dado é a qualidade da planilha.** O validador pega
  erros estruturais; ele não sabe se o horário das 06:00 é o horário
  verdadeiro. Conferir a planilha com a operadora continua sendo tarefa
  humana.
- **Vale do Rio Claro não existe.** A cidade de demonstração é fictícia
  e todos os seus dados são inventados para teste.

## 5. Como um município adota

1. Baixar os modelos CSV de `examples/` e preencher com as linhas reais.
2. Rodar o conversor e o validador; corrigir o que o validador apontar.
3. Publicar o `gtfs.zip` no site da prefeitura e enviar o endereço do
   feed aos agregadores de transporte.
4. Gerar o aplicativo de horários e linkar na página da prefeitura —
   o passageiro ganha a tabela sem a prefeitura manter servidor algum.
5. Repetir a cada mudança de horário. O feed é um arquivo; versionar é
   republicar.
