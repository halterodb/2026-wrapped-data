# Uruguay en cifras 2026 · Levantamiento de pesas

[Datos originales](../data/uruguay-wrapped-2026.json) · [Presentación interactiva](../index.html)

## Formato

El archivo JSON usa UTF-8. La versión del formato (`schemaVersion`) es 1, el país (`country`) es UY, el año (`year`) es 2026 y la fuente (`source`) es PostgreSQL.

La página presenta las veinte estadísticas de `stats` en orden. Cada tarjeta tiene un identificador único (`id`), una descripción (`headline`), un valor numérico (`value`), una unidad (`unit`), un alcance (`scope`) y datos complementarios (`context`). Los porcentajes ya están expresados sobre 100. Los múltiplos se muestran con ×.

El botón «Descargar datos» genera una versión en español para lectura. Incluye país, año, fuente y veinte estadísticas con título, descripción, valor, unidad y torneos. El archivo original conserva los identificadores técnicos y los datos complementarios para reproducir los cálculos.

## Torneos incluidos

Se vincula `results.competition_id` con `competitions.id` para Uruguay en 2026. Se seleccionan los tres torneos por identificador porque su campo `is_domestic` es nulo. Las estadísticas nacionales excluyen los ocho resultados en el exterior. La tarjeta de Concordia compara por separado el Apertura con la última competencia registrada para Uruguay.

- **Temporada** (`season`). El Apertura del 28 de febrero tuvo 32 participaciones, el Federal del 6 de junio tuvo 54 y el Nacional del 7 de noviembre tuvo 77. Las 166 filas se agrupan por torneo y deportista (`competition_id` y `athlete_id`). Se conserva el mayor total, con los valores nulos al final. En caso de empate se elige el menor identificador de resultado. Una persona que compitió en varios torneos cuenta una vez en cada uno.
- **Intentos** (`attempts`). Solo se incluyen el Apertura y el Nacional, con 109 participaciones. El Federal carece de datos por intento. En las series de arranque (`snatch_attempts`) y envión (`clean_jerk_attempts`), un peso positivo indica un acierto y uno negativo indica un fallo. De 654 intentos posibles, ocho carecen de resultado conocido.

El total y el peso corporal provienen de `results.total_kg` y `results.body_weight_kg`. Los nombres se obtienen de `athletes.name` mediante `athlete_id`.

## Cálculo de las tarjetas

| Tarjeta | Unidad | Cálculo |
| --- | --- | --- |
| Atletas en 2026 | Atletas | Se cuenta cada atleta una sola vez por año según su identificador en el Apertura, el Federal y el Nacional, incluso sin total válido. En 2026 participaron 94 y en 2025, 106. La diferencia fue de −12 atletas (−11,3 % respecto de 2025). |
| La comunidad que vuelve | Atletas | Se cuentan los identificadores únicos presentes en ambos años, con al menos una participación en el Apertura, el Federal o el Nacional de cada año. Son 63 de los 94 atletas de 2026 (67,0 %). |
| La nueva generación | Atletas | De los 94 atletas de los tres torneos, 23 (24,5 %) tienen 2026 como primer año de competencia registrado. Se toma el menor año de todas las competencias vinculadas al mismo identificador, incluidas las internacionales. El historial uruguayo comienza en 1986 y puede tener lagunas. La primera aparición en la base no confirma un debut deportivo. |
| De generación en generación | Años | Se resta el menor año de nacimiento del mayor entre los 94 atletas. La diferencia es 2015 − 1982 = 33 años calendario. No se conocen las fechas completas. Una discrepancia de un año entre registros de un atleta no modifica los extremos. |
| Más en la tarima | Porcentaje | 100 × (participaciones del Nacional − participaciones del Apertura) / participaciones del Apertura. Se redondea a un decimal. |
| Kilos en total | kg | Se suman los totales positivos de cada participación, sin agregar otros intentos. |
| Doble peso | Participaciones | Se cuentan los totales iguales o superiores al doble del peso corporal. Ambos valores deben ser positivos. |
| Total más alto femenino | kg | Mayor total positivo de la rama femenina. |
| Total más alto masculino | kg | Mayor total positivo de la rama masculina. |
| Fuerza relativa | Múltiplo | Se divide el total por el peso corporal, ambos positivos. Se elige el mayor cociente entre ambas ramas y se redondea a dos decimales. Es independiente del puntaje oficial. |
| Aciertos | Porcentaje | 100 × intentos válidos / intentos con resultado conocido. Se redondea a un decimal. |
| Seis de seis | Participaciones | Se exigen tres aciertos en arranque y tres en envión. |
| A la tercera | Levantamientos | Se cuentan dos fallos seguidos de un acierto, por separado en arranque y envión. Cada participación puede aportar dos casos. |

## Progresión y cierre

La presentación incluye la portada «halterodb wrapped: Uruguay 2026», una introducción a las mejoras, 20 estadísticas y un agradecimiento final. El recorrido termina ahí y «Volver al inicio» lleva a la portada. Cada una de las 23 tarjetas se puede descargar como PNG sin botones. La tarjeta «¿A quiénes comparamos?» muestra cuántos atletas registraron un total válido en los dos torneos nacionales que se comparan. Ese grupo se usa para las dos tarjetas siguientes. Concordia tiene su propio grupo.

Las tarjetas avanzan desde la participación y los mejores totales hasta los intentos, la fuerza relativa, las mejoras individuales y las comparaciones de peso.

- **Mayor suba en kilos y mayor salto en porcentaje** (`domesticComparison`). Se comparan los 24 deportistas con total positivo tanto en el Apertura (28 de febrero) como en el Nacional (7 de noviembre). Se vinculan por identificador de deportista y se toma el mayor total de cada torneo. Santiago Diaz ganó 33 kg (221 − 188). Tatiana Bonilla lideró en porcentaje, con 100 × (66 − 45) / 45 = 46,7 % tras redondear.
- **Cierre en Concordia**. El 24 de noviembre fue la última fecha registrada, en Argentina. De los tres deportistas con totales positivos en el Apertura y en Concordia, Magali Gatti tuvo el mayor aumento (156 − 135 = 21 kg). No se incluyen resultados intermedios.
- **Kilos en total**. Los 26.884 kg de los tres torneos nacionales corresponden a los mejores levantamientos que forman cada total válido. Equivalen a 1.344 barras de 20 kg más 4 kg.
- **¿Un avión entero?** Se suman todos los intentos positivos registrados, incluso los que no integran el total. El Apertura aportó 9.578 kg en 121 aciertos y el Nacional 24.859 kg en 311. El Federal carece de intentos individuales. Los 34.437 kg equivalen a 1.377 discos de 25 kg más 12 kg, o 1,047 veces el peso operativo en vacío de una configuración del [Boeing 737-300, sección 2.1.6](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737CL_REVD.pdf). La referencia de 32.904 kg varía según la configuración.

## Podios Sinclair

Después de Fuerza relativa aparecen los podios femenino y masculino. Se toma la mejor marca por atleta en el Apertura, el Federal y el Nacional, con total y peso corporal positivos. Se ordenan los puntajes sin redondear y se muestran los tres primeros con dos decimales. El puntaje permite comparar totales entre atletas de distinto peso corporal.

Se usaron los [coeficientes Sinclair 2025–2028](https://www.strengthacademy.app/tools/sinclair-calculator) para estas dos tarjetas. La referencia general del proyecto sigue usando la edición 2021–2024. La fórmula es total × 10^(A × log10(mínimo(1, peso corporal / b))²), con ambos pesos en kg.

| Rama | A | b (kg) |
| --- | --- | --- |
| Femenina | 0,674107991 | 163,918 |
| Masculina | 0,700767819 | 201,159 |

En ambas tarjetas, el valor principal corresponde al primer puesto. El contexto incluye la edición y una lista ordenada de tres atletas con nombre, peso corporal, total, puntaje y torneo. La descarga en español incluye los tres puestos de cada rama.

