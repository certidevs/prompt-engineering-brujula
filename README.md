# prompt-engineering-brujula

Código, datos y prácticas del curso **Prompt Engineering** de
[CertiDevs](https://campus.certidevs.com/careers/carrera-ia-profesionales), el
repositorio de trabajo que acompaña a las lecciones del curso.

El material gira sobre **Brújula**, la tienda ficticia de material de montaña
que ya usan las lecciones: CSV de la tienda, políticas de devoluciones,
presupuestos de transporte, prompts versionados, JSON Schema, un cliente de
proveedor con dos modos (fixture y API real), evaluación pareada de casos y
pruebas que funcionan sin red. No contiene conversaciones, claves ni datos
personales: todo es sintético.

**No sustituye al curso**: las explicaciones, las capturas y los retos
evaluables están en el campus, dentro del itinerario de
[IA para profesionales](https://campus.certidevs.com/careers/carrera-ia-profesionales).

## Cómo empezar sin clave

Requisitos: [uv](https://docs.astral.sh/uv/) y Python 3.11 o superior.

```bash
uv sync --locked
uv run --locked python -m brujula_prompt demo --fixture
uv run --locked pytest
```

La demostración y las pruebas usan el **proveedor fixture**: respuestas reales
congeladas en `fixtures/` (grabadas con la API de OpenAI y con la fecha, el
modelo y los hashes del prompt y del esquema en cada fichero). No hacen falta
red ni clave.

## Usar una clave propia

Copia `.env.example` a `.env` y pon tu clave solo si vas a hacer llamadas
reales. `.env` está en `.gitignore`; el repositorio no contiene claves.

```bash
cp .env.example .env
# edita .env y pon tu OPENAI_API_KEY
uv run --locked --env-file .env python -m brujula_prompt generacion-json --proveedor openai
```

La clave se lee del entorno; nunca se imprime ni se copia en fixtures.

## Qué hay dentro

| Carpeta | Qué contiene |
|---|---|
| `src/brujula_prompt/` | cliente de proveedor, prompts, esquemas, negocio, evaluación y demostraciones |
| `lecciones/modulo05/` | un script completo por lección del módulo 5, con sus dependencias en la cabecera |
| `mensajes/` | los mensajes para copiar en un chat, lección por lección, de los módulos que se hacen en un chat |
| `practicas/` | cinco prácticas nuevas en Python, sin red ni clave, con sus soluciones en `practicas/soluciones/` |
| `prompts/` | instrucciones versionadas y su registro local en `REGISTRO.md` |
| `schemas/` | JSON Schema por tarea |
| `evals/` | casos de desarrollo, comprobación y prueba, separados |
| `fixtures/` | respuestas reales congeladas para ejecutar sin red |
| `datos/` | CSV, políticas y presupuestos ficticios de Brújula |
| `tests/` | pruebas de salida, abstención, citas, negocio y errores |
| `promptfoo.yaml` | comparación A/B con Promptfoo (opcional, requiere clave) |
| `scripts/` | congelación de fixtures y de una ejecución de DSPy (requieren clave) |

## Subcomandos: un subcomando por lección

Módulo 5 (API y salidas estructuradas):

| Subcomando | Lección |
|---|---|
| `generacion-json` | Generación de JSON con LLMs |
| `esquemas-restricciones` | Esquemas y restricciones en salidas de LLMs |
| `constrained-output` | Constrained output: técnicas para limitar respuestas de LLMs |
| `extraccion-datos` | Extracción de datos con LLMs |
| `prompt-caching` | Prompt caching: medir la reutilización de un prefijo |

Módulo 8 (evaluar un cambio de prompt):

| Subcomando | Lección |
|---|---|
| `metricas-calidad` | Métricas de calidad para evaluar prompts y respuestas LLM |
| `ab-testing` | A/B testing de prompts |
| `benchmarking` | Benchmarking de prompts y sistemas LLM |
| `evaluacion-automatizada` | Evaluación automatizada con LLM-as-a-judge |
| `optimizacion-iterativa` | Optimización iterativa de prompts |

Módulo 11 (programar, optimizar y versionar prompts):

| Subcomando | Lección |
|---|---|
| `dspy-introduccion` | Definir y ejecutar una tarea con DSPy |
| `dspy-optimizadores` | Medir un optimizador DSPy sin mezclar datos |
| `prompt-registry` | Versionar un prompt y recuperar la versión usada |

`demo` las ejecuta todas en orden; `demo --leccion <nombre>` ejecuta una;
`demo --lista` las lista. Cada subcomando admite `--proveedor openai` para
hacer llamadas reales (necesita `OPENAI_API_KEY` en el entorno; el modo por
defecto es `fixture`).

## Scripts de las lecciones del módulo 5

`lecciones/modulo05/` tiene un script completo por lección, sin más
dependencias que las de su cabecera (PEP 723). Se ejecutan con la clave fuera
del repositorio:

```bash
uv run --env-file /ruta/al/.env lecciones/modulo05/generacion_json.py
uv run --env-file /ruta/al/.env lecciones/modulo05/prompt_caching.py lecciones/modulo05/documentacion/politicas
```

La segunda lleva la carpeta de políticas de Brújula, que este repositorio
incluye en `lecciones/modulo05/documentacion/politicas`.
`tests/test_lecciones_m5.py` los prueba sin red.

Sin clave, los cuatro scripts de salidas estructuradas funcionan con
[Ollama](https://ollama.com/download), gratis y en tu ordenador. Descarga el
modelo (`ollama pull gemma3:4b`, unos 3,4 GB) y guarda estas tres líneas en el
`.env`:

```ini
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama
BRUJULA_MODELO=gemma3:4b
```

`prompt_caching.py` mide la caché de la API de OpenAI y sí necesita una clave.

## Mensajes para copiar en un chat

`mensajes/NN-<módulo>/NN-<lección>.md` reúne los mensajes que las lecciones de
los módulos 1 a 4, 6, 7, 9, 10 y 12 piden pegar en un chat (ChatGPT, Claude,
Gemini o Copilot). Cada fichero lleva el título de la lección, una línea que
dice para qué es cada mensaje y el mensaje literal, en el orden de la lección.

## Prácticas

`practicas/` tiene cinco prácticas nuevas, en Python y sin red ni clave: dos
del módulo 5, dos del 8 y una del 11. Cada fichero lleva su enunciado corto y
unos comprobadores que fallan con un mensaje claro hasta que resuelves la
parte marcada con TODO. Cuando todo pasa, el programa sale con código 0.

```bash
python practicas/modulo05/practica_01_cuatro_estados.py      # falla hasta resolverla
python practicas/soluciones/modulo05/practica_01_cuatro_estados.py  # la solución, pasa
```

## Guardar una ejecución y releerla (módulo 8)

Cada llamada devuelve otro texto y otros tokens. Para que todas las vistas de
una comparación hablen de las mismas respuestas, los cinco subcomandos del
módulo 8 admiten `--guardar FICHERO` (hace las llamadas y las guarda) y
`--desde FICHERO` (las relee sin llamar a la API):

```bash
export OPENAI_API_KEY="tu-clave"
uv run python -m brujula_prompt metricas-calidad --proveedor openai --guardar ejecuciones/metricas.json
uv run python -m brujula_prompt metricas-calidad --desde ejecuciones/metricas.json --caso c1
uv run python -m brujula_prompt benchmarking --proveedor openai --repeticiones 3 --guardar ejecuciones/bench.json
uv run python -m brujula_prompt optimizacion-iterativa --proveedor openai --guardar ejecuciones/opt.json
uv run python -m brujula_prompt optimizacion-iterativa --desde ejecuciones/opt.json --ablacion
```

La comparación A/B con Promptfoo necesita Node; las comprobaciones de Brújula
se aplican después a sus respuestas:

```bash
npx promptfoo@0.128.0 eval -c promptfoo.yaml --no-cache --no-table -o ejecuciones/ab.json
uv run python -m brujula_prompt ab-testing --promptfoo ejecuciones/ab.json --caso c3
```

`ejecuciones/` queda fuera de Git.

## Los cuatro estados que se tratan por separado

Según la guía oficial de Structured Outputs, una aplicación debe gestionar por
separado el rechazo, la respuesta incompleta, el error de API y las reglas de
negocio que el esquema no expresa. El repositorio los modela así:

| Situación | Excepción | Dónde se practica |
|---|---|---|
| El modelo se niega (parte `refusal`) | `RespuestaRechazada` | `generacion-json`, pruebas |
| `status: incomplete` (p. ej. `max_output_tokens`) | `RespuestaIncompleta` | `generacion-json`, pruebas |
| Error HTTP del proveedor (400, 401, 429, 5xx) | `ErrorAPI` / `ErrorAutenticacion` / `ErrorLimite` | `constrained-output`, pruebas |
| Esquema válido pero regla de Brújula incumplida | `ReglaNegocioIncumplida` | `esquemas-restricciones`, `extraccion-datos` |

## Dos avisos confirmados contra la documentación oficial

1. **Caché de prompt**: la API solo cuenta tokens cacheados a partir de un
   prefijo visible de 1.024 tokens (mínimo para los modelos recientes; varía
   según los ajustes en modelos anteriores). La lección `prompt-caching`
   construye un prefijo por encima de ese mínimo y lee
   `usage.input_tokens_details.cached_tokens` en las respuestas reales; si no
   aparece, no se promete ahorro.
2. **Texto estable**: en los modelos recientes la guía recomienda poner la
   instrucción estable en el **primer mensaje `developer`** de `input`, no en
   el parámetro `instructions`, para que quede al inicio del prefijo y pueda
   reutilizarse entre llamadas. Todo el repo construye las peticiones así.

## Ejemplos que gastan saldo y cuánto

Solo el modo `--proveedor openai` (y `scripts/congelar_fixtures.py`) gastan
saldo. El modelo por defecto es `gpt-6-luna`, el más barato que sirve para
estas tareas; consulta los precios vigentes en
[developers.openai.com/api/docs/pricing](https://developers.openai.com/api/docs/pricing)
antes de ejecutar nada.

- `demo --proveedor openai`: unas 60 llamadas cortas (los 13 subcomandos con
  los grupos de casos). Con la tarifa estándar de contexto corto al consultar
  la página, el total se mueve en céntimos de dólar, muy por debajo de 0,50
  USD. La lección `prompt-caching` es la que más tokens de entrada mueve
  (unos 2.000 tokens por llamada por el prefijo largo).
- `scripts/congelar_fixtures.py`: regenera todos los fixtures; coste
  comparable al de `demo --proveedor openai`.
- Promptfoo (`npx promptfoo@0.128.0 eval -c promptfoo.yaml`): reejecuta los
  casos de comparación A/B con la API real; mismo orden de magnitud.
- El extra DSPy con optimizador (`scripts/congelar_dspy.py`) hizo 74 llamadas
  en la ejecución congelada (unos 0,012 USD); el registro con llamadas,
  tokens y métricas antes y después está en
  `fixtures/m11-optimizador-registro.json`.

Las lecciones y las pruebas en modo `fixture` no gastan nada: leen respuestas
ya congeladas.

## DSPy y Promptfoo (extras opcionales)

- **DSPy** pesa demasiado para un repositorio pequeño, así que vive en un
  extra; incluye `optuna`, que MIPROv2 necesita:

```bash
uv sync --locked --extra dspy
uv run --locked --extra dspy python scripts/congelar_dspy.py
```

  Las lecciones `dspy-introduccion` y `dspy-optimizadores` muestran el código
  y ejecutan la tarea; el registro de una ejecución real (74 llamadas, unos
  58.800 tokens de entrada y unos 11.400 de salida, en el orden de 0,012 USD
  a la tarifa estándar) está en `fixtures/m11-optimizador-registro.json` y el
  programa optimizado en `fixtures/m11-programa-optimizado.json`. En esa
  ejecución el optimizador no mejoró sobre la línea base ni en comprobación ni
  en prueba; se conserva la medida, no una mejora afirmada.
- **Promptfoo** es una herramienta Node; no es dependencia Python.
  `promptfoo.yaml` fija la comparación A/B de los prompts `decision-v1` y
  `decision-v2` sobre los casos de `evals/comprobacion.jsonl`. Requiere
  `OPENAI_API_KEY` en el entorno:

```bash
npx promptfoo@0.128.0 eval -c promptfoo.yaml
```

## Datos

`datos/` trae lo que necesitan las prácticas: el CSV de la tienda, las dos
políticas de devoluciones y los dos presupuestos de transporte. Los pedidos y
clientes son sintéticos y coherentes entre sí. Fechas y cifras salen de esos
ficheros; nada se inventa fuera de ellos.

## Licencia

MIT; ver [LICENSE](LICENSE). Titular: CertiDevs.
