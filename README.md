# Semáforo de rutas para distribución de combustible (Paraguay)

Mapa y tabla filtrable de rutas cortadas, puentes dañados y piquetes en Paraguay, con las rutas PY01, PY02 y PY03 resaltadas.

Sitio: https://pytgmm.github.io/rutas-paraguay-semaforo/

## Archivos

- index.html: mapa, tabla, filtros y tarjetas de los tres corredores. No contiene datos de situación.
- data.json: todos los datos que cambian (puntos afectados, fuentes, notas por corredor, aviso de desvíos y texto de corte de información).

## Actualización automática

El flujo de GitHub Actions .github/workflows/update-data.yml corre dos veces al día (07:41 y 13:41, hora de Paraguay, poco después de los partes del MOPC de las 07:00 y las 13:00). Ejecuta scripts/update_data.py, que consulta la API de Anthropic con búsqueda web, valida el resultado y actualiza data.json. Si hay cambios, los sube con un commit en main y GitHub Pages republica el sitio.

Requisitos: Actions habilitado y el secreto ANTHROPIC_API_KEY en Settings, Secrets and variables, Actions. También se puede lanzar a mano desde la pestaña Actions con Run workflow.

El script no modifica data.json si la respuesta no pasa la validación (estructura, estados y fuentes que aparezcan en la búsqueda); en ese caso el flujo falla y GitHub lo avisa.

## Formato de data.json

Cada punto de la lista D tiene: n (número correlativo), d (departamento), t (tramo), e (estado: C cerrado, P cerrado a pesados, R precaución, M piquetes), o (observación), x e y (posición en el mapa) y f (clave de la fuente en S).

## Avisos

La situación cambia con rapidez: confirmar con el MOPC y la Patrulla Caminera antes de cada despacho. Los puntos y trazados del mapa son aproximados y no sirven para navegar. Fuente de la red vial: Mapa Vial del Paraguay del MOPC.
