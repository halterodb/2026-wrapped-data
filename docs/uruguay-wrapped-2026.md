# Uruguay en cifras 2026 · Levantamiento de pesas

[Datos originales](../data/uruguay-wrapped-2026.json) · [Presentación interactiva](../uruguay/index.html)

## Formato

El archivo JSON usa UTF-8. La versión del formato (`schemaVersion`) es 1, el país (`country`) es UY, el año (`year`) es 2026 y la fuente (`source`) combina PostgreSQL con el libro de récords de la FUP.

La página presenta las 24 estadísticas de `stats` en orden. Cada tarjeta tiene un identificador único (`id`), una descripción (`headline`), un valor numérico (`value`), una unidad (`unit`), un alcance (`scope`) y datos complementarios (`context`). Los porcentajes ya están expresados sobre 100. Los múltiplos se muestran con ×.

El botón «Descargar datos» genera una versión en español para lectura. Incluye país, año, fuente, los cuatro podios de progreso y 24 estadísticas con título, descripción, valor, unidad y torneos. El archivo original conserva los identificadores técnicos y los datos complementarios para reproducir los cálculos.

## Torneos incluidos

Se vincula `results.competition_id` con `competitions.id` para Uruguay en 2026. Se seleccionan los tres torneos por identificador porque su campo `is_domestic` es nulo. Las cifras de participación, edad y asistencia se limitan al circuito nacional. Los logros y totales del año incluyen también los diez resultados en el exterior.

- **Temporada** (`season`). El Apertura del 28 de febrero tuvo 32 participaciones, el Federal del 6 de junio tuvo 54 y el Nacional del 7 de noviembre tuvo 77. Las 166 filas se agrupan por torneo y deportista (`competition_id` y `athlete_id`). Se conserva el mayor total, con los valores nulos al final. En caso de empate se elige el menor identificador de resultado. Una persona que compitió en varios torneos cuenta una vez en cada uno.
- **Todos los torneos** (`allMeets`). A los tres nacionales se suman el Panamericano de Panamá, el Sudamericano juvenil, los Juegos Suramericanos de Santa Fe y Concordia. Se aplica la misma agrupación por torneo y atleta. De 173 participaciones, 167 tienen total válido. En Santa Fe, Nicolas Pisano sumó 126 + 160 = 286 kg y Emilia Sarraute 90 + 111 = 201 kg.
- **Con pesaje** (`weighed`). Los dos resultados de Santa Fe carecen de peso corporal. Se usan los otros 165 totales válidos con pesaje positivo para Sinclair y las comparaciones de peso corporal. No se usan pesajes de otros torneos.
- **Intentos** (`attempts`). Apertura, Juegos Suramericanos, Nacional y Concordia tienen 117 participaciones con planillas de intentos. De 702 casillas, 694 tienen resultado conocido y 467 son aciertos. Los valores positivos indican aciertos, los negativos fallos.

El total y el peso corporal provienen de `results.total_kg` y `results.body_weight_kg`. Los nombres se obtienen de `athletes.name` mediante `athlete_id`.

## Cálculo de las tarjetas

| Tarjeta | Unidad | Cálculo |
| --- | --- | --- |
| Atletas en 2026 | Atletas | Se cuenta cada atleta una sola vez por año según su identificador en el Apertura, el Federal y el Nacional, incluso sin total válido. En 2026 participaron 94 y en 2025, 106. La diferencia fue de −12 atletas (−11,3 % respecto de 2025). |
| Clubes en la tarima | Clubes | El gráfico cuenta los identificadores de atleta distintos por club en el Apertura, el Federal y el Nacional de 2026. Club L&M y L&M comparten identificador. Los 11 clubes suman 96 representaciones de 94 atletas porque dos atletas representaron a dos clubes. |
| La comunidad que vuelve | Atletas | Se cuentan los identificadores únicos presentes en ambos años, con al menos una participación en el Apertura, el Federal o el Nacional de cada año. Son 63 de los 94 atletas de 2026 (67,0 %). |
| La nueva generación | Atletas | De los 94 atletas de los tres torneos, 23 (24,5 %) tienen 2026 como primer año de competencia registrado. Se toma el menor año de todas las competencias vinculadas al mismo identificador, incluidas las internacionales. El historial uruguayo comienza en 1986 y puede tener lagunas. La primera aparición en la base no confirma un debut deportivo. |
| De generación en generación | Años | Se resta el menor año de nacimiento del mayor entre los 94 atletas. La diferencia es 2015 − 1982 = 33 años calendario. No se conocen las fechas completas. Una discrepancia de un año entre registros de un atleta no modifica los extremos. |
| Más en la tarima | Porcentaje | 100 × (participaciones del Nacional − participaciones del Apertura) / participaciones del Apertura. Se redondea a un decimal. |
| Kilos en total | kg | Se suman los totales positivos de cada participación, sin agregar otros intentos. |
| Doble peso | Participaciones | Se cuentan los totales iguales o superiores al doble del peso corporal. Ambos valores deben ser positivos. |
| Total más alto femenino | kg | Mayor total positivo de la rama femenina en los siete torneos. |
| Total más alto masculino | kg | Mayor total positivo de la rama masculina en los siete torneos. |
| Fuerza relativa | Múltiplo | Se divide el total por el peso corporal, ambos positivos. Se elige el mayor cociente entre ambas ramas y se redondea a dos decimales. Es independiente del puntaje oficial. |
| Aciertos | Porcentaje | 100 × intentos válidos / intentos con resultado conocido. Se redondea a un decimal. |
| Seis de seis | Participaciones | Se exigen tres aciertos en arranque y tres en envión. |
| A la tercera | Levantamientos | Se cuentan dos fallos seguidos de un acierto, por separado en arranque y envión. Cada participación puede aportar dos casos. |

## Progresión y cierre

La presentación incluye la portada «halterodb wrapped: Uruguay 2026», la sección de progreso con una introducción y cuatro podios, 24 estadísticas y un agradecimiento final. El recorrido termina ahí y «Volver al inicio» lleva a la portada. Cada una de las 31 tarjetas se puede descargar como PNG sin botones.

Las tarjetas avanzan desde la participación y los mejores totales hasta los intentos, la fuerza relativa, las mejoras individuales y las comparaciones de peso.

### El progreso del año

La sección `progress.countries.UY` solo incluye a Uruguay, con resultados nacionales e internacionales de 2025 y 2026. Se elige el mejor Sinclair por atleta, rama y año, independientemente de la categoría. Se aplican los coeficientes 2025–2028 detallados más abajo en ambos años. Se exigen peso corporal y total positivos en una misma actuación. Un resultado sin pesaje no se completa con datos de otro torneo.

- **Revelaciones del año** ordena por 100 × (puntaje 2026 − puntaje 2025) / puntaje 2025.
- **Grandes avances del año** ordena por puntaje 2026 − puntaje 2025.

Cada podio admite hasta tres mejoras positivas por rama. Se usa precisión decimal de 40 cifras, sin redondear antes de ordenar. En caso de empate exacto se usa el identificador del atleta. Solo se redondea a un decimal al exportar. El club corresponde a la mejor actuación de 2026 o, si falta, al único club identificado ese año. El texto metodológico aparece en la introducción y la descarga incluye los cuatro podios.

Para regenerar solo esta sección, configurá DATABASE_URL en el entorno y ejecutá `python scripts/generate_progress.py` desde la raíz con Python 3 y psql disponibles. La consulta es de solo lectura. El navegador consume el archivo estático. Las pruebas se ejecutan con `python -B -m unittest discover -s scripts`.

### Peso acumulado

- **Kilos en total**. Los 28.572 kg de los siete torneos corresponden a los mejores levantamientos que forman cada total válido. Equivalen a 1.428 barras de 20 kg más 12 kg.
- **¿Un avión entero?** El mínimo documentado de los siete torneos es **47.461 kg**. Se cuenta una participación por atleta y torneo. Los 467 aciertos con intentos registrados aportan 37.763 kg (Apertura 9.578, Nacional 24.859, Santa Fe 1.413 y Concordia 1.913). En los otros tres torneos se suma una vez la mejor marca positiva de cada prueba por participación, sin agregar el total. Son 110 marcas que aportan 9.698 kg (Federal 9.359, Panamericano 190 y Sudamericano juvenil 149). Se incluyen los levantamientos válidos aun sin total válido. Las marcas sin desglose no intervienen en el porcentaje de aciertos.

El mínimo equivale a 1.898 discos de 25 kg más 11 kg. Supera en 14.557 kg el peso operativo en vacío de una configuración del [Boeing 737-300, sección 2.1.6](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737CL_REVD.pdf). La referencia de 32.904 kg varía según la configuración.

## Podios GAMX

La tarjeta introductoria `gamx_intro` explica el puntaje antes de los dos podios y enlaza al [comunicado oficial de la IWF del 22 de abril de 2026](https://iwf.sport/2026/04/22/iwf-introduces-gamx-as-a-new-official-points-system/).

Las tarjetas `gamx_f` y `gamx_m` muestran los tres mejores puntajes individuales de Uruguay en 2026. Se toma el mejor total puntuado por atleta en competencias nacionales e internacionales con total y pesaje positivos. Se usa GAMX Total Senior para todas las edades, sin ajuste por edad. El pesaje se redondea a la décima más cercana (mitades hacia arriba) para consultar la tabla de cada rama. La tarjeta conserva el pesaje original. Se ordena antes de redondear los puntos a dos decimales.

Para regenerar los podios con `DATABASE_URL` configurada, descargá la [calculadora de totales](https://osf.io/download/96hav/) del [proyecto GAMX](https://osf.io/wy5mr/) y ejecutá `python scripts/generate_gamx.py GAMX_calculator_allages_v1.xlsx`. El generador comprueba los dos ejemplos Senior de la planilla y guarda los resultados en el JSON.

## Podios Sinclair

Después de Fuerza relativa aparecen los podios femenino y masculino. Se toma la mejor marca por atleta en los seis torneos con pesaje, con total y peso corporal positivos. Se ordenan los puntajes sin redondear y se muestran los tres primeros con dos decimales. El puntaje permite comparar totales entre atletas de distinto peso corporal.

Se usaron los [coeficientes Sinclair 2025–2028](https://www.strengthacademy.app/tools/sinclair-calculator) para estas dos tarjetas. La fórmula es total × 10^(A × log10(mínimo(1, peso corporal / b))²), con ambos pesos en kg.

| Rama | A | b (kg) |
| --- | --- | --- |
| Femenina | 0,674107991 | 163,918 |
| Masculina | 0,700767819 | 201,159 |

En ambas tarjetas, el valor principal corresponde al primer puesto. El contexto incluye la edición y una lista ordenada de tres atletas con nombre, peso corporal, total, puntaje y torneo. La descarga en español incluye los tres puestos de cada rama.


## Récords nacionales de 2026

[Fuente oficial de la FUP · National Records 2026](https://docs.google.com/spreadsheets/d/1HRZ2LghM5_z9m1QPpRMV3zrjMkgVpn-X/edit?ouid=115450695044408163234&rtpof=true&sd=true&usp=sharing)

Se revisaron las 16 hojas. Se incluyen las 44 marcas de 15 atletas con fecha de 2026, de ambas ramas y de todos los grupos de edad. Se excluyen los estándares sin titular. Cada combinación de rama, grupo de edad, peso y prueba cuenta una sola vez. Una marca compartida por varios grupos se muestra una vez con todos los grupos acreditados. El total se toma directamente del libro. Solo se muestran pruebas con récord.

Las fechas proceden de los valores de Excel convertidos a formato ISO. Para el Nacional el libro indica 2026-08-11, mientras que la base de resultados sitúa el torneo en noviembre. Se conserva el dato de la fuente en las filas de récords y se usa únicamente el año para el filtro. La fuente está enlazada en las tarjetas y la descarga.
