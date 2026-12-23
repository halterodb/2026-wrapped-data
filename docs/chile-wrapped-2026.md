# Chile en cifras 2026 · Levantamiento de pesas

[Datos originales](../data/chile-wrapped-2026.json) · [Récords](../data/chile-records-2026.json) · [Presentación interactiva](../chile/index.html)

## Formato

El JSON usa UTF-8 y la misma estructura que el de Uruguay: `stats` contiene las estadísticas en el orden de las tarjetas, `scopes` los torneos de cada alcance y `meets` el nombre que se muestra de cada torneo. La página tiene 22 tarjetas: portada, 20 estadísticas y agradecimiento.

`scripts/generate_chile.py` calcula todas las cifras a partir de PostgreSQL. Los récords son el único dato ingresado a mano: están en `data/chile-records-2026.json`, transcritos de las planillas de FECHIPE.

## Torneos incluidos

Son los ocho torneos de 2026 con resultados chilenos en la base (`results.country_id = 'CL'`), todos realizados en Chile.

| Fecha de inicio | Torneo | Ciudad | Participaciones | Con total | Con pesaje |
| --- | --- | --- | --- | --- | --- |
| 20 de marzo | Open Zona Centro | Santiago | 157 | 139 | 0 |
| 2 de mayo | Open Puerto Montt | Puerto Montt | 41 | 39 | 41 |
| 28 de mayo | Open Zona Sur | Temuco | 66 | 57 | 0 |
| 12 de junio | Open Zona Norte | Iquique | 97 | 91 | 0 |
| 4 de septiembre | Nacional Sub-17 | Vicuña | 58 | 57 | 58 |
| 22 de octubre | Nacional de Clubes | La Serena | 40 | 38 | 40 |
| 22 de octubre | Nacional Máster | La Serena | 92 | 86 | 92 |
| 14 de noviembre | Guerreros Sakura | Santiago | 103 | 94 | 103 |

- **Temporada, todos los torneos e intentos** (`season`, `allMeets`, `attempts`): los ocho torneos. Las 654 participaciones tienen planilla de intentos.
- **Con pesaje** (`weighed`): los cinco torneos que publican peso corporal. Los tres open zonales quedan fuera de Sinclair, Doble peso y Fuerza relativa.
- **Récords** (`records`): no se vinculan con torneos de la base.

El generador se detiene si aparece un torneo de 2026 que no está en la lista revisada.

### Actuaciones publicadas dos veces

El Nacional de Clubes y el Nacional Máster se disputaron en las mismas fechas y sede. Cinco atletas figuran en ambos con los mismos intentos y pesaje: Valeria Silva, Aquiles Guerrero, Javiera Bustamante Marín, Javiera Mc-Farlan y Augusto Benavides. Cada actuación cuenta una sola vez en kilos, intentos, totales y comparaciones de peso, lo que deja 649 actuaciones.

## Cálculo de las tarjetas

| Tarjeta | Cálculo |
| --- | --- |
| Atletas en 2026 | Identificadores de atleta distintos, incluso sin total válido. |
| En la tarima en 2026 | Los mismos atletas, por sexo según los resultados. |
| Clubes en la tarima | Clubes distintos después de unir variantes del nombre. La tarjeta muestra los 10 con más atletas y la descarga, los 85. |
| La nueva generación | Atletas cuyo primer año registrado es 2026, menos los perfiles que parecen corresponder a alguien ya registrado (ver abajo). |
| De generación en generación | Mayor año de nacimiento menos el menor. Un atleta no tiene año publicado. |
| Total más alto | Mayor total de cada rama en los ocho torneos. |
| Aciertos | 100 × intentos válidos / intentos con resultado conocido. Las 71 casillas sin intento no cuentan. |
| A la tercera | Dos fallos y un acierto, por separado en arranque y envión. |
| Seis de seis | Seis intentos válidos en una misma actuación. |
| Doble peso | Totales iguales o superiores al doble del peso corporal. |
| Fuerza relativa | Mayor cociente entre total y peso corporal. |
| Sinclair | Mejor puntaje por atleta con los coeficientes 2025–2028, importados de `generate_progress.py`. |
| Kilos en total | Suma de los totales válidos. |
| ¿Un moái gigante? | Suma de los 2.343 intentos válidos: 185.227 kg. |

Los nombres de las tarjetas son los publicados en cada resultado, con las mayúsculas normalizadas. No se agregan tildes que la fuente no trae.

### Los mejores del año

Los totales y los podios Sinclair son los mejores **de los torneos incluidos**, no necesariamente los mejores de Chile en 2026. Los récords muestran marcas superiores en torneos que no están en la base, como los 377 kg de Alonso Bizama en Santa Fe frente a los 370 kg de la tarjeta.

### Clubes

La base tiene 108 nombres. Se unieron solo variantes evidentes, definidas en `CLUB_ALIASES`; `publishedNames` conserva los nombres originales. Los equipos A y B de Northern Wolves cuentan como un club. «Independiente», «INDEP.», «N/A» y «NO APLICA» no cuentan como club: nueve atletas quedan sin club. Se mantienen separados los casos dudosos, como LCM y LCM Iquique, Vicuña y Vicuña Centro, Metropolitana y Metropolitana J.G. Las asociaciones cuentan igual que los clubes, y 31 atletas representaron a más de uno.

### Moái

El Gigante, en la cantera de Rano Raraku, es el moái más grande de Rapa Nui. Su peso es una estimación: [NOVA (PBS)](https://www.pbs.org/wgbh/nova/easter/civilization/giants.html), en una página sobre las mediciones de Jo Anne Van Tilburg, indica «145-165 tons (160-182 metric tons)». Las dos escalas no coinciden entre sí y podrían estar invertidas. Se usa la cifra más alta, 182 toneladas, para que la comparación se cumpla en cualquier caso. El generador se detiene si los kilos no la superan.

## Récords nacionales

Fuente: FECHIPE, récords nacionales. No hay una dirección pública de las planillas. Se transcribieron las de Damas Adulto, Varones Adulto, Damas Juvenil y Varones Juvenil, por lo que otras categorías de edad no están representadas.

Se incluyen las 11 marcas de 7 atletas con fecha de 2026. Se excluyen los estándares y las marcas con fecha de 2025. Las fechas y lugares son los de las planillas, con el formato unificado. Los récords no se suman a los kilos, totales, Sinclair ni intentos.

Los dos totales logrados en Vicuña (217 kg de Giuliana Navarro y 279 kg de Álvaro Torres) coinciden con el Nacional Sub-17 de la base. En la planilla juvenil, el envión de 116 kg y el total de 204 kg de Giuliana Navarro figuran con fecha 25-4-2025 en Ciudad de Panamá; se excluyeron y conviene confirmar el año.

## Tarjetas que no se incluyen

- **Comparación con 2025, atletas que vuelven y aumento de asistencia.** La base tiene 19 torneos de 2025 y 8 de 2026. En 2026 faltan el Adulto, el Juvenil, el Sub-15, los escolares, Promesas Chile, Sub-10, Sub-12 y los internacionales.
- **El progreso del año.** Ningún torneo nacional de 2025 tiene pesaje, así que no se puede calcular el Sinclair de ese año.

## Limitaciones

- **Perfiles duplicados.** Hay cerca de 165 posibles grupos de atletas duplicados en toda la base chilena que no se han unificado. En 2026 se detectaron diez perfiles que probablemente repiten a otra persona del mismo año, por lo que los 534 atletas pueden ser unos 524.
- **La nueva generación.** De 245 perfiles nuevos se descartaron 28 por coincidir en sexo, año de nacimiento (con un año de margen) y nombre con un perfil anterior. La regla solo afecta esta tarjeta y no unifica perfiles. El historial comienza en 2017, pero casi todo es de 2022 en adelante. Una primera aparición no confirma un debut deportivo.
- **Revisión de los podios.** Se revisó el historial de quienes aparecen en los totales y podios. Giuliana Navarro tiene al menos cinco perfiles y Sebastián Torres, dos; ninguno cambia los tres primeros puestos. Arantzazu Pavez (258 kg) probablemente es también Arantzazu Pavez Miranda (231 kg en 2024).
- **Nacionalidad.** La base no la registra. Se cuentan todas las personas que compitieron en estos torneos, y no es posible excluir a extranjeros.

## Regenerar y probar

Con `DATABASE_URL` en el entorno, Python 3 y psql:

    python scripts/generate_chile.py
    python -B -m unittest discover -s scripts

Las consultas se ejecutan en una transacción de solo lectura.
