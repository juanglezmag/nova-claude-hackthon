# Encuesta de networking profesional · Kit de datos del hackathon

## Qué es

200 respuestas a una encuesta sobre networking profesional en España: situación laboral, con quién se han conectado, comunidades, retos, qué conexiones buscan, qué les frustra, cómo usan la IA y en qué pueden ayudar a otras personas.

Las personas parten de trayectorias reales de profesionales en España, anonimizadas: los nombres y las empresas son inventados, no aparecen universidades y se han movido fechas. Sus respuestas están simuladas a partir de esa trayectoria y de los problemas de networking que vemos en Nova.

Es un punto de partida para descubrir problemas, no una validación: antes de dar una cifra en el pitch, contrastadla con personas de verdad.


## Pestañas

- Respuestas: una fila por persona, una columna por pregunta. Usad el id como clave, no el nombre.
- Historial laboral: las etapas de trabajo de cada persona, con su empresa y sus fechas.
- Empresas: las empresas que aparecen en el historial y en P26.
- Relaciones: quién conoce a quién entre estas 200 personas, de qué, desde cuándo, cuándo hablaron por última vez y si se atreverían a pedirse ayuda.
- Cuestionario: el texto de cada pregunta y el significado de cada columna.

## Para los equipos

- Las preguntas abiertas (P2, P4, P7-P9, P11-P13, P17, P20-P22 y P25) son las más ricas: ahí está el porqué de cada problema.
- Los dos lados del mercado: P22 dice en qué puede ayudar cada persona (todas pueden mentorizar en algo), P23 si contrata, y P24 y P25 cuántos mensajes recibe y qué le hace contestar. Hay 8 recruiters (columna rol_actual).
- Antiguos compañeros: dos personas coinciden si tienen la misma empresa_id en el historial y sus fechas se solapan. La pestaña Relaciones ya trae esos cruces y otros (estudios, eventos del sector, clientes, recruiters). La red solo incluye relaciones entre estas 200 personas.
- «Años de experiencia total» cuenta toda la carrera, también lo que se hizo antes de cambiar de sector. Por eso hay personas junior con muchos años.
- Algunas respuestas están en inglés o en catalán, y hay respuestas cortas o vacías, como en cualquier encuesta.
- Cifras: decid siempre de cuántas personas sale cada una («80 de 200», no solo «40%»). Con menos de 20 personas, mejor contar casos que dar porcentajes.
- Entrevistas: 80 personas aceptan una entrevista de 20 minutos (P19 = Sí). Podéis «entrevistarlas» pidiéndole a Claude que haga de esa persona con su fila como contexto. La frase está abajo y en prompt_entrevista.txt. Tratad lo que diga como una hipótesis, no como una prueba.
- Formatos: el Excel, un CSV por pestaña y un JSON por pestaña, con los mismos datos.

## Frase para entrevistar a una persona

```text
Vas a hacer de una persona que respondió a una encuesta sobre networking profesional. Te voy a entrevistar durante unos 20 minutos.

Abajo tienes su fila de la encuesta: es todo lo que sabes de ella.

- Habla en primera persona, con su tono, su situación y su forma de expresarse.
- No contradigas nada de la fila. Si te pregunto algo que no está, responde como lo haría esta persona y di cuándo te lo estás imaginando.
- No me des la razón por educación ni me vendas nada: si una idea no te sirve, dilo y explica por qué.
- Respuestas cortas, como en una conversación. Si una pregunta es vaga, pide que te la concrete.

Su fila:
[pega aquí la fila completa, con los nombres de las columnas]
```
