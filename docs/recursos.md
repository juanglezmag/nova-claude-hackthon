# Recursos para participantes

## Créditos de la API de Claude

Fuente: `Claude API Credits - Claude Community x Nova Hackathon.pdf` (solo para participantes acreditados).

Cada participante recibe **100 $ en créditos de la API de Claude**. Se reclaman una sola vez, con el Org ID de la Console.

> El enlace de reclamación es personal y la organización pide no compartirlo ("Keep the link to yourself"). **No está en este repo a propósito.** Está en el PDF que os dieron al hacer check-in.

Pasos:

1. Entrar en [console.anthropic.com](https://console.anthropic.com) (o crear cuenta).
2. Copiar el **Organization ID** desde los ajustes de la organización. Es el Org ID de la Console, **no** el UUID de Claude.ai: con el de Claude.ai la solicitud se rechaza.
3. Abrir el enlace de reclamación del PDF (o escanear el QR) y enviar el Org ID.
4. Los créditos llegan en un par de minutos.

A tener en cuenta:

- Una reclamación por participante, desde un único perfil. Enviarla desde varios bloquea automáticamente.
- Los envíos erróneos no se pueden corregir: revisad el Org ID antes.
- Solo sirven para la API de Claude, no para Claude.ai.
- La caducidad del enlace aparece en la página de reclamación.

### Uso en el proyecto

La clave de la API va siempre en una variable de entorno (`ANTHROPIC_API_KEY`), nunca en el código ni en ficheros versionados. Añadid `.env` al `.gitignore`.

## Nova Recruiter (MCP)

Fuente: diapositiva 05 de `Nova_Hackathon_The_Challenge.pdf`.

Nova Recruiter es la plataforma de sourcing con IA de Nova. Su buscador cubre más de 800 M de perfiles públicos y su MCP permite a Claude buscar candidatos y crear listas desde una conversación.

La cuenta funciona en **staging** y el pago usa el **modo de prueba de Stripe**: no hay cargo real.

Cómo conseguir acceso:

1. Crear cuenta en `recruiter-staging.novatalent.com/login`.
2. Ir a Settings › MCP.
3. Suscribirse al plan Growth.
4. En el checkout de Stripe, usar la tarjeta de prueba `4242 4242 4242 4242`, cualquier fecha de caducidad futura y cualquier CVC.
5. Copiar la MCP Server URL, añadirla a Claude como conector personalizado, iniciar sesión y pulsar "Allow".

## Kit de datos

Ver [`kit_hackathon_networking/LEEME.md`](../kit_hackathon_networking/LEEME.md). Origen: BuilderBase › Resources.
