# HalteroDB Wrapped 2026

Resumen general del sitio. Página: `/halterodb`. Datos: `data/halterodb-wrapped-2026.json`.

Se genera desde PostgreSQL, en una transacción de solo lectura, con `DATABASE_URL` en el entorno:

```powershell
python scripts/generate_halterodb.py
python -m unittest discover -s scripts
```

## Métricas

Cada tarjeta lleva una frase breve que presenta la cifra. Cómo se obtuvo cada número se explica solo aquí.

Seis tarjetas tienen un selector «2026 / Histórico», que empieza en 2026 y cambia todas a la vez. «Histórico» incluye 2026.

| Tarjeta | 2026 | Histórico | Definición |
| --- | --- | --- | --- |
| Atletas en HalteroDB | 1.074 | 2.364 | Personas distintas: filas de `athletes` menos los perfiles repetidos (ver «Perfiles repetidos»). La API cuenta todas las filas. En 2026, quienes tienen al menos un resultado del año. Muestra las dos cifras, sin selector. |
| Atletas por país | 4 países | 4 países | Las mismas personas, por país. |
| Mujeres y hombres | 502 y 572 | 1.005 y 1.359 | Las mismas personas, por sexo. Hoy todos tienen el dato. |
| Atletas por edad | 1.073 | — | Ver «Grupos de edad». |
| Clubes en 2026 | 167 | — | Clubes y asociaciones con al menos un resultado en 2026, por país. Los nombres antiguos no permiten un conteo histórico confiable. |
| Competencias | 18 | 133 | Competencias con al menos un resultado. No incluye eventos que solo están en el calendario. |
| Resultados | 1.368 | 5.950 | Filas de `results`, el mismo conteo que usa la API. |
| Intentos registrados | 7.204 | 24.249 | Intentos de arranque y envión con peso registrado, válidos o fallidos. |
| Kilos levantados | 377.473 kg | 1.164.240 kg | Ver «Kilos y elefantes». |
| ¿Dónde estarías tú? | Interactiva | — | Ver «¿Dónde estarías tú?». |

## ¿Dónde estarías tú?

- Quien visita elige mujeres u hombres y escribe su arranque y su envión. La página suma ambos y calcula qué parte de ese grupo tiene un total menor en 2026. Los empates no cuentan como superados y el porcentaje se redondea hacia abajo.
- Se usa el mejor total válido de cada persona en 2026, en cualquier categoría y peso corporal. Quienes no lograron un total válido en el año no entran en la comparación.
- La base son 466 mujeres y 532 hombres. No hay una opción que los junte. Al abrir la página viene elegida «Mujeres».
- El cálculo se hace en la página. Lo que se escribe no se envía ni se guarda, y desaparece al recargar. Solo aparece en la imagen si la persona la descarga.
- El JSON publica cuántas personas tienen cada total, por sexo y sin nombres.

## Grupos de edad

- La edad es 2026 menos el año de nacimiento. Cada persona está en un solo grupo: Sub-15 (hasta 15), Sub-17 (16 y 17), Juvenil (18 a 20), Adulto (21 a 34) y Máster (35 o más).
- Los límites son los de las categorías que publican las fuentes: S15, S17 y JR/S20 llegan hasta 15, 17 y 20 años, y las categorías máster de Chile empiezan en M35 y W35. Los demás países no publican categorías máster en 2026, así que ahí el grupo indica la edad y no que hayan competido como máster.
- Falta el año de nacimiento de una persona, de Chile. Por eso los grupos suman 1.073 y no 1.074.
- Si los perfiles de una persona tienen años distintos, se usa el del perfil principal; si no lo tiene, el de otro perfil. Hay 26 casos en 2026, y en 11 la elección cambia el grupo.
- No hay versión histórica: una misma persona pasa por varios grupos a lo largo de los años.

## Kilos y elefantes

- Suma de los intentos válidos con peso registrado. Cada actuación cuenta una vez, aunque esté guardada en varios campeonatos o perfiles. Sin ese descuento, 2026 sumaría 407.819 kg.
- No se agregan los mejores levantamientos cuando faltan los intentos, para usar los mismos levantamientos que «Intentos registrados». En 2026 eso deja fuera el Federal de Uruguay (9.359 kg) y tres torneos internacionales (761 kg). El histórico real es bastante mayor: 1.545 de los 5.950 resultados no tienen intentos.
- Un elefante africano de sabana macho adulto pesa 6 toneladas en promedio, según [Wikipedia](https://en.wikipedia.org/wiki/African_bush_elephant) (la mayoría, entre 5,2 y 6,9). [National Geographic](https://www.nationalgeographic.com/animals/mammals/facts/african-elephant) da de 2,5 a 7 toneladas para los elefantes africanos en general.
- 377.473 kg equivalen a 62,9 elefantes y 1.164.240 kg, a 194. La frase redondea hacia abajo a la decena, y el generador falla si dejara de ser cierta.

## Perfiles repetidos

`data/halterodb-same-athletes.json` agrupa los perfiles que son de una misma persona, con el principal primero, que define país y sexo. No cambia la base: solo evita contar dos veces a alguien en las tarjetas de atletas, mujeres y hombres, activos y países.

- Se revisaron uno por uno los 401 pares de nombres parecidos de los cuatro países, el 23 de diciembre de 2026.
- **Seguros:** coinciden al menos tres partes del nombre y el año de nacimiento, con una diferencia máxima de un año.
- **Probables:** coinciden nombre y un apellido, y el resto encaja (año, club o región, totales). También entran nombres completos iguales con un año de nacimiento distinto.
- **Dudosos:** no se unen.
- Ningún grupo tiene dos perfiles con resultados distintos en el mismo torneo.
- Es una estimación: puede quedar algún perfil repetido sin detectar o alguna unión equivocada. Los perfiles que se importen después no están revisados.

El Wrapped de Chile usa el mismo archivo.

## Advertencias

- **Concordia 2026** está guardada dos veces, una para Argentina y otra para Uruguay. Aquí cuenta como una sola competencia; por eso la tarjeta muestra una menos que la base.
- Las competencias internacionales se agrupan aparte. En la base figuran bajo el país de los atletas, no bajo la sede, y a veces están guardadas una vez por país: las que coinciden en fecha y nombre cuentan una sola vez. Por eso, y por Concordia, el histórico muestra 133 competencias y no 153.
- Una misma actuación internacional puede estar guardada en varios campeonatos simultáneos. «Resultados» cuenta esas filas, igual que el sitio. «Intentos registrados» y «Kilos levantados» las cuentan una sola vez.
- Muchos resultados antiguos o internacionales no tienen el detalle de los intentos, así que ese número es menor que el real.
- **Clubes:** se usa 2026 porque el historial de Chile guarda 526 nombres que incluyen colegios, regiones, nombres cortados y varias escrituras del mismo club. La API cuenta todas esas filas, 640 en total, por lo que su número es mucho mayor.
- Los nombres se unifican con las mismas reglas que el Wrapped de Chile, sin contar «N/A» ni «Independiente». Los equipos «- B» cuentan con su club. Un club pertenece al país bajo el que está guardado; si apareciera en dos países, contaría una vez en cada uno.
- La lista incluye asociaciones, federaciones provinciales, municipios y gimnasios, además de clubes. «Tucumán», en Argentina, podría ser una provincia y no un club.
- El histórico no es continuo: hay años sin resultados entre 1986 y 2026.
- Colombia tiene eventos en el calendario, pero ningún atleta ni resultado, y no se cuenta como país.
- La base no guarda visitas ni uso del sitio.
