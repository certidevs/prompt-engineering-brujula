# Registro local de prompts

Cada versión de instrucción vive en su propio fichero. Esta tabla anota qué
cambió, cuándo y en qué commit, para poder recuperar la instrucción que
produjo cada respuesta (lección `Versionar un prompt y recuperar la versión usada`, del
módulo 11; LangSmith queda como opción externa, el registro de Git no depende de nadie).

| Versión | Fichero | Fecha | Cambio | Commit |
|---|---|---|---|---|
| `decision-v1` | `decision-v1.md` | 2026-12-23 | Versión inicial: categoría, decisión con criterio explícito, fuente, cita y respuesta | (pendiente) |
| `decision-v2` | `decision-v2.md` | 2026-12-23 | Cita literal, política aplicable (v1) y criterio de abstención explícito | (pendiente) |
| `decision-v1-cita` | `decision-v1-cita.md` | 2026-12-23 | v1 con un solo cambio: la cita literal de v2 | (pendiente) |
| `decision-v1-politica` | `decision-v1-politica.md` | 2026-12-23 | v1 con un solo cambio: la política aplicable de v2 | (pendiente) |
| `decision-v1-abstencion` | `decision-v1-abstencion.md` | 2026-12-23 | v1 con un solo cambio: el criterio de abstención de v2 | (pendiente) |
| `extraccion-v1` | `extraccion-v1.md` | 2026-12-23 | Extracción con cita por campo y nulidad para campos ausentes | (pendiente) |
| `presupuesto-v1` | `presupuesto-v1.md` | 2026-12-23 | Cifras del documento o null; prohibido inventar cifras (errata final corregida) | (pendiente) |
| `juez-v1` | `juez-v1.md` | 2026-12-23 | Rúbrica corta de tres criterios con motivo basado en evidencia | (pendiente) |

Para recuperar la versión usada en una ejecución: cada fixture de `fixtures/`
guarda el hash del prompt y del esquema con los que se llamó.