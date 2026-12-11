# El reto · Claude Community × Nova Hackathon (Edition 02)

Fuente: `Nova_Hackathon_The_Challenge.pdf` (presentación del reto, 10 diapositivas).

- **Título:** Reinventing Networking in the AI Era
- **Formato:** hackathon de 48 h
- **Cuándo:** 11-13 de diciembre de 2026
- **Dónde:** Nova House, Madrid
- **Organizan:** Claude Community × Nova, con Karumi y Prosper

## El reto

> Build AI solutions that help people connect professionally.

Construir soluciones con IA que ayuden a las personas a conectar profesionalmente.

## Empezar por el problema

Problemas reales que presenta la organización:

| Cita | Perfil |
|---|---|
| "In architecture there are no job postings, there's 'knowing someone.'" | Arquitecto/a, Sevilla |
| "I write thoughtful LinkedIn messages and nobody replies." | Product manager, Barcelona |
| "Back home I had a 15-year network. Here nobody knows who I am." | Diseñador/a UX/UI, Málaga |
| "I don't know what to say or who to write to without being a pest." | Ingeniero/a de procesos, Vigo |
| "At meetups it's always the same people, talking to each other." | Account executive, Madrid |
| "Changing jobs without my company finding out." | Ingeniero/a de energía solar, Zaragoza |

## Los datos

El kit está en [`kit_hackathon_networking/`](../kit_hackathon_networking/LEEME.md). Combina trayectorias reales de profesionales en España (anonimizadas) con los problemas de networking que Nova ve entre sus miembros.

| Cifra | Qué es |
|---|---|
| 200 | personas que responden 26 preguntas |
| 788 | etapas de historial laboral |
| 655 | empresas, todas ficticias |
| 415 | relaciones: quién conoce a quién |

Cómo usarlo, según la organización:

1. El kit viene de BuilderBase › Resources: un Excel para leer a mano y un CSV y un JSON por tabla para los agentes.
2. Se cruzan las tablas por id: el id de persona (`R001`…) une `respuestas`, `historial_laboral` y `relaciones`. Las empresas se cruzan por `empresa_id`.
3. Se trabaja con Claude Code sobre el repo. Se puede "entrevistar" a las 80 personas con `P19 = "Sí"` usando `prompt_entrevista.txt`.

Ejemplos de prompts que proponen:

```text
> Read json/respuestas.json and group the P12 frustrations into 5 problems, with how many people mention each
> Who in R007's network knows someone inside the target companies in their P26?
> Play R129 using prompt_entrevista.txt: I'm going to interview you
```

Las 5 tablas: `respuestas` (una fila por persona), `historial_laboral`, `empresas` (ficticias), `relaciones` (quién conoce a quién) y `cuestionario` (qué significa cada columna).

## Áreas sugeridas

Quieren variedad de proyectos:

1. LinkedIn está roto: redes sociales con IA
2. Nuevos tipos de eventos con IA
3. Nuevos tipos de comunidades
4. Agentes que conectan, aconsejan o gestionan
5. Mentoría
6. Redes dentro de las empresas
7. Otras formas de encontrar trabajo (becarios, blue collar)
8. Idea propia ("We also value creativity")

## Qué se entrega (domingo 13, 15:30)

1. Un producto que funcione, con enlace al repo.
2. Hasta 5 diapositivas: problema, usuario, producto, negocio y siguientes pasos.
3. Un vídeo de 1 minuto, por si falla la demo en directo.

## Cómo se evalúa

| Peso | Criterio | Qué miran |
|---|---|---|
| 50 % | MVP | Funciona en directo, profundidad técnica, buen uso de Claude y uso real de los datos |
| 25 % | Negocio | Problema y usuario claros, quién paga y por qué, y por qué ahora |
| 25 % | Pitch | Historia clara, demo en directo (no vídeo) y en tiempo |

Demo: 5 min + 3 min de preguntas.

Jurado: Javier Vadillo (Karumi), Ramón (Nova), Eduardo (Claude Community Madrid) y Cristian (Nova).

## Agenda

| Día | Hora | Qué |
|---|---|---|
| Vie 11 | 18:00 | Apertura de puertas |
| | 18:30 | Bienvenida |
| | 19:00 | Brief de Claude y créditos |
| | 19:15 | Presentación del reto |
| | **19:45** | **Formación de equipos, empieza el desarrollo** |
| | 21:00 | Cena: pizza |
| | 23:00 | Cierra la oficina |
| Sáb 12 | 09:00 | Apertura, desayuno |
| | 12:00 | Charla de Karumi |
| | 13:30 | Comida: paella |
| | 15:30 | Charla de Cristian |
| | 20:00 | Cena: hamburguesas |
| | 22:00 | Cierra la oficina |
| Dom 13 | 09:00 | Apertura |
| | 12:00 | Charla de Eduardo |
| | 13:00 | Comida: wraps |
| | **15:30** | **Fin del desarrollo y entrega** |
| | 15:30 | Demos: 5 min + 3 min de preguntas |
| | 18:00 | Deliberación del jurado |
| | **18:30** | **Premios y copas** |
