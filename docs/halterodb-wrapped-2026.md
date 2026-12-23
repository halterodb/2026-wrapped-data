# HalteroDB Wrapped 2026

Resumen general del sitio. Página: `/halterodb`. Datos: `data/halterodb-wrapped-2026.json`.

Se genera desde PostgreSQL, en una transacción de solo lectura, con `DATABASE_URL` en el entorno:

```powershell
python scripts/generate_halterodb.py
python -m unittest discover -s scripts
```

## Métricas

| Tarjeta | Alcance | Definición |
| --- | --- | --- |
| Atletas en HalteroDB | Todo el historial | Personas distintas con resultados: filas de `athletes` menos los perfiles repetidos (ver «Perfiles repetidos»). La API cuenta todas las filas. |
| Mujeres y hombres | Todo el historial | Las mismas personas, por sexo. Si alguno no tiene el dato, la tarjeta lo dice. |
| Competencias en 2026 | Solo 2026 | Competencias de 2026 con al menos un resultado. No incluye eventos que solo están en el calendario. |
| En la tarima en 2026 | Solo 2026 | Atletas distintos con al menos un resultado en 2026. |
| Países | Todo el historial | Países con atletas en la base y cantidad de personas en cada uno. |
| Clubes en 2026 | Solo 2026 | Clubes y asociaciones con al menos un resultado en 2026, por país. |
| Resultados | Todo el historial | Filas de `results`, el mismo conteo que usa la API. |
| Intento por intento | Todo el historial | Intentos de arranque y envión con peso registrado, válidos o fallidos. |
| Años de historia | Todo el historial | Diferencia entre 2026 y el año del resultado más antiguo. |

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
- Las competencias internacionales se agrupan aparte. En la base figuran bajo el país de los atletas, no bajo la sede.
- Una misma actuación internacional puede estar guardada en varios campeonatos simultáneos. «Resultados» cuenta esas filas, igual que el sitio. «Intento por intento» las cuenta una sola vez.
- Muchos resultados antiguos o internacionales no tienen el detalle de los intentos, así que ese número es menor que el real.
- **Clubes:** se usa 2026 porque el historial de Chile guarda 526 nombres que incluyen colegios, regiones, nombres cortados y varias escrituras del mismo club. La API cuenta todas esas filas, 640 en total, por lo que su número es mucho mayor.
- Los nombres se unifican con las mismas reglas que el Wrapped de Chile, sin contar «N/A» ni «Independiente». Los equipos «- B» cuentan con su club. Un club pertenece al país bajo el que está guardado; si apareciera en dos países, contaría una vez en cada uno.
- La lista incluye asociaciones, federaciones provinciales, municipios y gimnasios, además de clubes. «Tucumán», en Argentina, podría ser una provincia y no un club.
- La historia no es continua: hay años sin resultados entre 1986 y 2026.
- Colombia tiene eventos en el calendario, pero ningún atleta ni resultado, y no se cuenta como país.
- La base no guarda visitas ni uso del sitio.
