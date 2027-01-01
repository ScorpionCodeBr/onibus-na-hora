# Ônibus na Hora — Kit Municipal de GTFS

**De la planilla que el municipio ya tiene a la tabla de horarios que
toda aplicación de pasajeros entiende — sin servidor, sin hardware,
sin proveedor.**

Fuera de las capitales, el horario del autobús muchas veces solo existe
en papel, en el garaje del operador. ITDP Brasil (2024) constató que
el 62% de los sistemas de autobús brasileños ya tiene datos GTFS, pero
solo el 35% los publica — y la Ley n.º 15.432/2026 hace obligatoria, a
partir de junio de 2027, la publicación activa de la oferta de servicio
planificada y realizada (art. 14, V). Este kit es el puente paso a
paso para el municipio pequeño:

1. **Modelos → GTFS.** Complete planillas CSV simples (agencia,
   paradas, líneas, calendario, viajes y horarios); el conversor emite
   un GTFS comprimido y válido, que Google Maps y las aplicaciones de
   transporte ya consumen.
2. **Validador en lenguaje simple.** Revisiones estructurales —
   archivos y campos obligatorios, integridad referencial, sanidad de
   los horarios, códigos duplicados — relatadas como instrucciones que
   un funcionario no técnico puede ejecutar.
3. **Tarifas (opcional).** Completando `fare_attributes` /
   `fare_rules`, el feed lleva la tarifa (precio, moneda, forma de
   pago, transbordo); el validador la revisa y la aplicación la
   muestra. Sin ellos, el feed sigue siendo válido.
4. **Recorridos en el mapa (opcional).** Complete `shapes` con una lista
   de puntos del mapa (una fila por punto, en el orden del viaje) y
   vincule los viajes a un `shape_id`; el feed lleva `shapes.txt`, el
   validador revisa los puntos y la aplicación dibuja el recorrido como
   mapa esquemático (sin mapa de calles, sin conexión). Sin él, el feed
   sigue siendo válido.
5. **Aplicación de horarios sin conexión.** Una página HTML estática
   generada del feed: el pasajero busca la parada y ve las próximas
   salidas programadas, calculadas en su propio aparato. Después del
   primer acceso, funciona sin internet.

Límites honestos: **solo datos estáticos de horario** — sin GPS en
tiempo real, sin predicción de retrasos, sin hardware en ningún lugar.
La ciudad de demostración (Vale do Rio Claro) es ficticia.

## Inicio rápido

```bash
PYTHONPATH=src python -m onibus_na_hora convert examples/cidade-ficticia gtfs.zip
PYTHONPATH=src python -m onibus_na_hora validate gtfs.zip
PYTHONPATH=src python -m onibus_na_hora app gtfs.zip horarios.html --lang es
PYTHONPATH=src python -m onibus_na_hora next gtfs.zip P01 --at "2027-01-04 05:30"
```

## Lea más

- Nota técnica: [docs/design.es.md](docs/design.es.md) ·
  [Português](docs/design.pt-BR.md) · [English](docs/design.md)
- Manifiesto: [MANIFESTO.es.md](MANIFESTO.es.md)
- Roadmap y regla: [docs/ROADMAP.md](docs/ROADMAP.md)

> Las ideas, la arquitectura y los métodos aquí publicados son
> abiertos: **cualquier país, gobierno, órgano público o regulador,
> institución o empresa puede aplicarlos e implementarlos — en todo o
> en parte, en lo que corresponda a su competencia y a su ordenamiento
> jurídico — adaptándolos a su realidad, sin necesidad de
> autorización.**

Código abierto bajo AGPLv3.
