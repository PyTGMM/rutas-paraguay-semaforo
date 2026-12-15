# Semáforo de rutas para distribución de combustible (Paraguay)

Mapa y tabla filtrable de rutas cortadas, puentes dañados y piquetes en Paraguay, con las rutas PY01, PY02 y PY03 resaltadas.

Sitio: https://pytgmm.github.io/rutas-paraguay-semaforo/

## Archivos

- index.html: mapa, tabla, filtros y tarjetas de los tres corredores. No contiene datos de situación.
- data.json: todos los datos que cambian (puntos afectados, fuentes, notas por corredor, aviso de desvíos y texto de corte de información).

## Actualización automática

Una tarea programada de Claude revisa el estado de las rutas dos veces al día (a las 07:41 y 13:41, hora de Paraguay, poco después de los partes del MOPC de las 07:00 y las 13:00), actualiza data.json y hace commit en main. GitHub Pages republica el sitio con cada commit.

Para que la tarea pueda hacer push, la cuenta de GitHub debe estar conectada a Claude y la app de Claude debe tener acceso a este repositorio.

## Formato de data.json

Cada punto de la lista D tiene: n (número correlativo), d (departamento), t (tramo), e (estado: C cerrado, P cerrado a pesados, R precaución, M piquetes), o (observación), x e y (posición en el mapa) y f (clave de la fuente en S).

## Avisos

La situación cambia con rapidez: confirmar con el MOPC y la Patrulla Caminera antes de cada despacho. Los puntos y trazados del mapa son aproximados y no sirven para navegar. Fuente de la red vial: Mapa Vial del Paraguay del MOPC.
