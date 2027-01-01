# Ônibus na Hora — Nota Técnica

## 1. El problema

Fuera de las capitales, el pasajero de autobús municipal a menudo no
tiene ninguna tabla de horarios confiable: el horario vive en una hoja
de papel en el garaje del operador o en la memoria del conductor. Sin
datos publicados, ninguna aplicación de mapas puede mostrar la línea,
ningún investigador puede medir el servicio y el propio municipio no
puede fiscalizar lo que contrató.

Las cifras muestran que el problema no es la ausencia de datos, sino la
ausencia de publicación. Según ITDP Brasil (estudio *Insumos para la
Estrategia Nacional de Movilidad Urbana*, 2024), **el 62% de los
sistemas de transporte público colectivo en autobús poseen datos en
formato GTFS, pero solo el 35% de esos datos está disponible
públicamente**; en cuanto al GPS, el 75% de los sistemas tiene la
tecnología, pero **solo el 13% de los datos de localización es
accesible** para la población o las autoridades. Fuente: ITDP Brasil,
https://itdpbrasil.org/diagnostico-realizado-pelo-itdp-aponta-para-necessidade-de-aprimorar-a-regulacao-do-transporte-publico-no-pais-2/
(consultado el 2026-12-31).

## 2. El reloj jurídico: Ley n.º 15.432/2026

La Ley n.º 15.432, del 13 de junio de 2026, instituye el marco legal
del transporte público colectivo urbano de Brasil (publicada en el
Diario Oficial de la Unión el 14 de junio de 2026; Ministerio de las
Ciudades, https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/mobilidade-urbana/marco-legal-do-transporte-publico-coletivo,
consultado el 2026-12-31). Por su art. 44, la ley entra en vigor un año
después de la publicación — **junio de 2027**. El art. 14 impone al
titular del servicio la transparencia activa de costos, gratuidades,
tarifa, informes de fiscalización y, en el inciso V, de la **oferta de
servicio planificada y realizada** (flota, líneas y distancia
recorrida), entre otros ítems.

Dos precisiones honestas:

- La ley **no nombra el GTFS**. Exige la publicación de los datos; el
  GTFS es el estándar técnico abierto con el que las aplicaciones que
  el pasajero ya usa consumen esos datos. Publicar en GTFS es la forma
  más barata de cumplir la obligación de transparencia de la oferta —
  pero es una elección técnica, no una imposición literal de la ley.
- Cumplir la ley entera (costos, tarifa, indicadores) es más que este
  kit. Este kit cubre la parte de horarios e itinerarios — la que el
  pasajero siente todos los días.

Para un municipio pequeño, junio de 2027 es mañana: el cuello de
botella no es tecnología cara, es que nadie mostró, paso a paso, cómo
transformar la planilla que ya existe en la secretaría en el archivo
estándar.

## 3. Qué hace el kit

Tres piezas, todas software libre y sin servidor:

1. **Conversor planilla → GTFS.** El funcionario municipal completa
   modelos CSV simples (agencia, paradas, líneas, calendario, viajes y
   horarios — editables en cualquier programa de planillas) y el
   conversor emite el feed GTFS comprimido, en el formato que Google
   Maps, las aplicaciones de transporte y los investigadores ya
   consumen.
2. **Validador en lenguaje simple.** Revisión estructural completa:
   archivos y campos obligatorios, integridad referencial (viaje que
   apunta a una parada inexistente, línea desconocida), sanidad de los
   horarios (tiempo que retrocede, secuencia duplicada), coordenadas y
   calendario. Cada error viene con la explicación de qué está mal y
   cómo corregirlo — escrito para el funcionario que llenó la planilla,
   no para un programador.
3. **Tarifas (opcional).** Si el municipio completa los modelos
   `fare_attributes.csv` (precio, moneda, forma de pago, reglas de
   transbordo) y `fare_rules.csv` (a qué líneas o zonas se aplica la
   tarifa), el conversor emite `fare_attributes.txt` y
   `fare_rules.txt` en el feed, el validador revisa precio, moneda,
   forma de pago y referencias en lenguaje simple, y la aplicación de
   horarios muestra la tarifa al pasajero. Sin los modelos, el feed
   sigue siendo válido — la tarifa es una capa opcional del GTFS.
4. **Recorridos en el mapa (opcional).** Si el municipio completa el
   modelo `shapes.csv` — una lista simple de puntos del mapa, una fila
   por punto en el orden del viaje — y vincula cada viaje a un
   `shape_id` en `trips.csv`, el convertidor emite `shapes.txt` en el
   feed, el validador revisa coordenadas, secuencia de los puntos y
   referencias de los viajes en lenguaje simple, y la aplicación de
   horarios dibuja el recorrido como mapa esquemático hecho solo con
   esos puntos (sin mapa de calles, por eso sigue sin conexión). Sin el
   modelo, el feed sigue siendo válido — el recorrido es una capa
   opcional del GTFS.
5. **Aplicación de horarios sin conexión generada.** A partir del GTFS,
   el kit genera una página estática de horarios: el pasajero busca la
   parada y ve las próximas salidas calculadas en su propio aparato, a
   partir del horario programado. Después del primer acceso funciona
   **sin internet** — importante donde la señal es mala justamente en
   la parada. La demostración en este sitio usa la ciudad ficticia de
   Vale do Rio Claro.

## 4. Límites honestos

- **Solo datos estáticos.** El kit publica el horario programado. No
  muestra dónde está el autobús (eso es GTFS-Realtime/GPS), no predice
  retrasos y no sustituye la fiscalización de la oferta realizada.
- **Sin hardware.** No se necesita ningún equipo — ni en el autobús ni
  en la parada. Si un día el municipio tiene GPS, el 13% de ITDP
  muestra que publicar esos datos es otra conversación, posterior.
- **La calidad del dato es la calidad de la planilla.** El validador
  detecta errores estructurales; no sabe si el horario de las 06:00 es
  el verdadero. Conferir la planilla con el operador sigue siendo tarea
  humana.
- **Vale do Rio Claro no existe.** La ciudad de demostración es
  ficticia y todos sus datos son inventados para pruebas.

## 5. Cómo lo adopta un municipio

1. Descargar los modelos CSV de `examples/` y completarlos con las
   líneas reales.
2. Ejecutar el conversor y el validador; corregir lo que el validador
   señale.
3. Publicar el `gtfs.zip` en el sitio del municipio y enviar la
   dirección del feed a los agregadores de transporte.
4. Generar la aplicación de horarios y enlazarla en la página del
   municipio — el pasajero gana la tabla sin que el municipio mantenga
   servidor alguno.
5. Repetir en cada cambio de horario. El feed es un archivo;
   versionarlo es republicarlo.
