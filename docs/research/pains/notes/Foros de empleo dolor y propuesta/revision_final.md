# Revisión final: encaje con lo construido y valor real (12 dic 2026, noche)

Fuentes: `auditoria_encaje_codigo.md` (código de main a0c4223), `critica_valor_final.md` (valor por actor) y comprobaciones propias sobre main y el kit, anotadas abajo.

## Qué cambia respecto a `propuesta_final.md` y por qué

| Punto | propuesta_final | Revisión | Motivo comprobado |
|---|---|---|---|
| Persona | Sénior 45+ con la salida en el aire (R141, Tarragona) | Profesional de Madrid, empleado y buscando cambio sin que su empresa se entere | La siembra solo mete asistentes de Madrid de 25 a 44 años (`backend/app/people/seed.py`: `AGE_RANGES = ("25-34", "35-44")`). R141 no está en el producto. De los 30 asistentes sembrados, 16 son "Empleado/a y buscando cambio" (recuento propio con la misma regla de la siembra) |
| Pareja de la demo | R141 x R198 | R153 x R151 | R141 quiere farma o hidrógeno en Tarragona y R198 recluta para pymes de Madrid: la reunión no sirve a ninguna (critica_valor_final, FATAL, comprobado en el kit). R151 (consultor de una boutique de headhunting de perfiles comerciales) x R153 (account executive que quiere "un SaaS más tech con un ticket más alto") es pareja gold `mutual`, `strong` en `eval/gold_pairs.json` y los dos son asistentes sembrados |
| Dolor | Activar la red tras una salida | Cambiar de trabajo sin que mi empresa se entere, y que solo me vean quienes de verdad contratan lo mío | Es una frase literal del reto ("Changing jobs without my company finding out"). El producto ya excluye a los colegas a partir de "quién no debe enterarse" (auditoria, sección 3) |
| Por qué agentes | La ablación medirá cuánto añade | Hay una medición en contra que hay que contar | En la ejecución #154 (Sonnet 5.5, n = 30, prompt del puntuador v2), `full` encontró 0 de 9 positivos y `mediator_vault` 3 (`docs/part3/README.md`). Se cambió al prompt v3 para corregirlo y su resultado está pendiente. No se puede decir en escena que la conversación gana hasta que v3 se mida |
| Mecanismo | `solo_si`, `comprobar_sellado`, guarda de edad | Fuera para el domingo: no existen y `comprobar_sellado` cuesta de 5 a 8 h con riesgo alto | auditoria, sección 2 |
| Nova | Fuera de la demo | Dentro: la búsqueda de Nova para quien no está en la sala | Ya existe (auditoria, sección 7) y es lo que vende Nova Recruiter |
| Precio | 100 € por reunión, 1.500 € por evento | Hipótesis sin validar y con un dato en contra | 29 de 32 contratadores del kit pagarían 0 o hasta 30 €/mes por una herramienta de networking (P18; critica_valor_final G3). P18 pregunta por networking, no por selección |

## Lo que se mantiene

Gratis para el candidato; paga el lado que contrata o el organizador; la conversación entre agentes como mecanismo central; doble sí que crea la reunión; "tu agente fija el mandato, el nuestro negocia dentro de él".

## Lista para antes de las 15:30 del domingo (auditoria, sección 4)

1. Elegir una sola historia con el equipo: la PR #195 (guion de demo) cuenta otra, centrada en el organizador, Nova y 80 eventos.
2. Fusionar #206 (QR) y #189 (presentaciones desde el chat); quitar el perfil de prueba de la lista pública.
3. Fusionar #181 y #205 resolviendo el conflicto en `intros-view.tsx` y `api.ts`, y crear la reunión al doble sí con `suggest_meeting` (unas 2,25 h, parte 4).
4. Juez visible, con motivo cuando dice que no (1 h).
5. Asegurar que R151 sale en la lista corta de R153 en la demo (horas por confirmar).
6. Medir el puntuador v3 con `eval/run_eval.py` (necesita clave) y contar el resultado sea cual sea.
7. Vídeo de respaldo y dos ensayos (2,5 h).

## Pendiente de comprobar

- Que R151 x R153 salga de verdad en una ejecución en vivo: no se ha ejecutado ningún modelo en esta revisión.
- Las horas son estimaciones de la auditoría.

## Añadido: la voz del dolor y la demo en dos tiempos

Entre los 16 asistentes sembrados que buscan cambio, el que dice el dolor con sus palabras es R031 (abogado senior associate de litigación, Madrid, 35-44):
- P12: "La discreción. No puedo ir diciendo por ahí que busco cambio porque mi despacho se entera en dos días, Madrid es muy pequeño para esto."
- P17: "Algo confidencial, que me conecte con personas que ya han hecho el cambio sin que mi nombre circule. Pagaría por eso."
- P09: "no quiero que el cliente piense que me voy."
Voces más débiles en la misma línea: R029 ("sin que parezca que huyo del despacho"), R026 y R038 ("sin que suene a pedir trabajo").

R031 no tiene pareja en el kit: busca abogados in-house de fondos o servicers (P11) y no hay ninguno entre los 200 (búsqueda por rol y trayectoria). Confirma la crítica G1: quien cambia busca a alguien de dentro, no a un recruiter.

Demo propuesta:
1. R031: su agente excluye a sus colegas del despacho ("quién no debe enterarse"), no encuentra a nadie útil en la sala y lo dice con su motivo, y busca en Nova (solo lectura) abogados in-house de fondos y servicers sin que su nombre salga.
2. R153 x R151: el caso en que sí hay pareja; conversación, doble sí y reunión.

Riesgo: la búsqueda de Nova en staging es lenta (falló por pasar de 30 s en pruebas anteriores). Precalentarla y tenerla en el vídeo de respaldo. Sin comprobar: que devuelva perfiles útiles para esta consulta.
