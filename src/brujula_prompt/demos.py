"""Las trece demostraciones: un subcomando por lección de los módulos 5, 8 y 11.

Todas funcionan sin red ni clave con el proveedor fixture (respuestas reales
congeladas en ``fixtures/``). Las lecciones del módulo 11 admiten Ollama local
con ``--proveedor ollama`` y no necesitan cuenta ni clave.

La salida de cada demostración es corta y cabe en una terminal de 100 columnas.
"""

from __future__ import annotations

import difflib
import hashlib
import io
import json
import statistics
import textwrap

from . import datos, dspy_ejemplos, ejecuciones, esquemas, evaluacion, negocio, prompts
from .cliente import (
    ClienteFixture,
    ClienteOllama,
    ClienteOpenAI,
    ErrorBrujula,
    ErrorAPI,
    Mensaje,
    Peticion,
    ReglaNegocioIncumplida,
    RespuestaIncompleta,
    RespuestaRechazada,
)

ANCHO = 96
MODELO_DEFECTO = "gpt-6-luna"


# ---------------------------------------------------------------------------
# Utilidades de presentación y de llamada
# ---------------------------------------------------------------------------


def _salida(lineas) -> str:
    """Une líneas en un texto de ancho máximo 100 columnas.

    Conserva saltos de línea y sangría (los informes y el código DSPy los
    necesitan); sólo trunca las líneas que pasan del ancho.
    """
    salida = []
    for linea in lineas:
        if isinstance(linea, list):
            salida.extend(_salida(linea))
            continue
        for fisico in str(linea).split("\n"):
            if len(fisico) > ANCHO:
                fisico = fisico[: ANCHO - 1] + "…"
            salida.append(fisico)
    return "\n".join(salida)


def _titulo(texto: str) -> str:
    return f"\n== {texto} " + "=" * max(0, ANCHO - len(texto) - 4)


def _peticion(prompt: str, consulta: str, esquema: str | None, fixture: str | None,
              modelo: str = MODELO_DEFECTO, max_output_tokens: int | None = None) -> Peticion:
    formato = None
    if esquema:
        formato = {"nombre": esquema, "esquema": esquemas.cargar(esquema)}
    return Peticion(
        modelo=modelo,
        mensajes=[Mensaje(rol="developer", texto=prompt), Mensaje(rol="user", texto=consulta)],
        formato=formato,
        max_output_tokens=max_output_tokens,
    )


def _documentos_decision() -> list[str]:
    """Documentos fuente para las consultas de decisión."""
    return [datos.politica(1), datos.politica(2)]


def _documentos_para(caso) -> list[str]:
    """Documentos del caso: los que declare, o la política vigente por defecto.

    Por defecto solo la política v1 (la vigente): con las dos versiones en
    contexto, el modelo se abstendía por la ambigüedad. Los casos que
    preguntan por la revisión (c6) y los de presupuesto declaran sus fuentes.
    """
    if getattr(caso, "fuentes", None):
        return [datos.documento(nombre) for nombre in caso.fuentes]
    return [datos.politica(1)]


def _bloque_pedido(caso) -> str:
    pedido_id = getattr(caso, "esperado", {}).get("pedido") or _pedido_de_caso(caso)
    return _texto_pedido(pedido_id) if pedido_id else ""


def _texto_pedido(pedido_id: str) -> str:
    """Datos de un pedido del CSV, en el texto que recibe el modelo."""
    pedido = datos.pedido(pedido_id)
    cliente = next((c for c in datos.clientes() if c["cliente_id"] == pedido["cliente_id"]), {})
    lineas = [
        f"Datos del pedido {pedido_id}: cliente {cliente.get('nombre', '?')} "
        f"({cliente.get('ciudad', '?')}), fecha {pedido['fecha']}, canal {pedido['canal']}, "
        f"estado {pedido['estado']}.",
    ]
    for linea in datos.lineas_de(pedido_id):
        lineas.append(
            f"- {linea['producto']}: {linea['unidades']} ud a {linea['precio']} € "
            f"(descuento {linea['descuento']}, importe {linea['importe']} €)"
        )
    lineas.append(f"Importe total: {datos.importe_pedido(pedido_id)} €")
    return "\n".join(lineas)


def _pedido_de_caso(caso) -> str | None:
    """El número de pedido viaja en el JSON del caso; se busca en la línea cruda."""
    ruta = evaluacion.DIRECTORIO_EVALS / f"{caso.grupo}.jsonl"
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            if not linea.strip():
                continue
            datos_caso = json.loads(linea)
            if datos_caso.get("id") == caso.id:
                return datos_caso.get("pedido")
    return None


def _consulta_con_datos(caso) -> str:
    bloque = _bloque_pedido(caso)
    return caso.consulta + (f"\n\n{bloque}" if bloque else "")


def _hash(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def _developer(prompt: str, documentos: str, titulo: str = "DOCUMENTOS FUENTE") -> str:
    """Prompt estable en el primer mensaje developer, con los documentos pegados."""
    return prompt + f"\n\n--- {titulo} ---\n" + documentos


def _formulario() -> str:
    """Formulario ficticio con dos datos presentes y un campo ausente."""
    return (
        "Formulario de incidencia · Brújula\n"
        "Cliente: Diego Marín\n"
        "Producto: Botas Aneto\n"
        "Fecha de entrega: no consta en el formulario\n"
        "Importe: 129,90 euros\n"
    )


def _caso(grupo: str, caso_id: str):
    return next(c for c in evaluacion.cargar_casos(grupo) if c.id == caso_id)


def _etiquetas_juez() -> list[dict]:
    ruta = evaluacion.DIRECTORIO_EVALS / "etiquetas-juez.jsonl"
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]


# ---------------------------------------------------------------------------
# Módulo 5. API y salidas estructuradas
# ---------------------------------------------------------------------------


def generacion_json(cliente) -> str:
    """tutorial-prompt-engineering-generacion-json: objeto con esquema de API."""
    caso = _caso("desarrollo", "d1")
    prompt = prompts.cargar("decision-v1")
    docs = _documentos_para(caso)
    developer = _developer(prompt, "\n\n".join(docs))
    esquema = "decision-brujula"

    salida = [_titulo("Módulo 5 · Generación JSON: objeto con un esquema de API")]
    salida.append(f"Esquema: schemas/{esquema}.json (strict) · prompt: decision-v1 · caso d1")
    peticion = _peticion(developer, _consulta_con_datos(caso), esquema, "m5-generacion-json")
    resultado = cliente.llamar(peticion, fixture="m5-generacion-json")
    objeto = resultado.objeto or {}
    salida.append("Objeto parseado:")
    for campo in ("categoria", "decision", "fuente", "cita", "respuesta"):
        valor = str(objeto.get(campo, ""))
        salida.append(f"  {campo:<10} {valor}")
    salida.append(f"estado: completed · entrada {resultado.uso.entrada} tok · salida {resultado.uso.salida} tok")
    salida.append("Estados que la aplicación trata por separado:")
    salida.append("  rechazo .............. RespuestaRechazada (parte refusal de la salida)")
    salida.append("  respuesta incompleta . RespuestaIncompleta (status incomplete)")
    salida.append("  error de API ......... ErrorAPI (HTTP 4xx/5xx del proveedor)")
    salida.append("  regla de negocio ..... ReglaNegocioIncumplida (esquema válido, regla no)")
    salida.append("Estados límite con las mismas peticiones que se congelaron:")
    plan = dict(plan_fixtures())
    try:
        cliente.llamar(plan["m5-incompleta"], fixture="m5-incompleta")
        salida.append("  m5-incompleta: completed (revisa el fixture)")
    except RespuestaIncompleta as exc:
        salida.append(f"  m5-incompleta: RespuestaIncompleta ({exc.razon}) — status incomplete real")
    resultado_rechazo = cliente.llamar(plan["m5-rechazo"], fixture="m5-rechazo")
    salida.append(f"  m5-rechazo: el modelo rechazó en prosa: «{resultado_rechazo.texto[:58]}…»")
    salida.append("    Con esquema pedido, el proveedor devuelve la parte refusal e")
    salida.append("    interpretar la mapea a RespuestaRechazada (fixture simulado en tests).")
    return _salida(salida)


def esquemas_restricciones(cliente) -> str:
    """tutorial-prompt-engineering-esquemas-restricciones: tipo válido vs regla."""
    prompt = prompts.cargar("presupuesto-v1")
    documento = datos.presupuesto("norte-express")
    developer = prompt + "\n\n--- DOCUMENTO FUENTE ---\n" + documento
    esquema = "presupuesto-consulta"

    salida = [_titulo("Módulo 5 · Esquemas y restricciones: tipo válido vs regla de negocio")]
    salida.append("Caso válido: '¿Cuota anual y coste de implantación de Norte Express?'")
    peticion = _peticion(developer, "¿Cuál es la cuota anual de Norte Express y su coste de implantación?",
                         esquema, "m5-presupuesto-valido")
    resultado = cliente.llamar(peticion, fixture="m5-presupuesto-valido")
    objeto = resultado.objeto or {}
    salida.append(f"  objeto: {json.dumps(objeto, ensure_ascii=False)}")
    try:
        negocio.validar_o_fallar(negocio.reglas_presupuesto(objeto, documento))
        salida.append("  esquema OK y regla de negocio OK: las cifras devueltas están en el documento")
    except ReglaNegocioIncumplida as exc:
        salida.append(f"  regla incumplida: {exc}")

    salida.append("Caso sin respaldo: '¿Cuánto costaría el seguro ampliado por envío?'")
    salida.append("(el documento dice que NO lo incluye y no fija precio; el esquema obliga a")
    salida.append(" responder con un número o null, pero la regla exige respaldo en el texto)")
    peticion = _peticion(developer, "Además de la cuota anual, ¿cuánto costaría el seguro ampliado "
                                    "para paquetes de más de 300 €?", esquema, "m5-presupuesto-sin-respaldo")
    try:
        resultado = cliente.llamar(peticion, fixture="m5-presupuesto-sin-respaldo")
        objeto = resultado.objeto or {}
        salida.append(f"  objeto: {json.dumps(objeto, ensure_ascii=False)}")
        try:
            negocio.validar_o_fallar(negocio.reglas_presupuesto(objeto, documento))
            salida.append("  esquema OK y regla de negocio OK: no se inventó el precio del seguro;")
            salida.append("  las cifras devueltas (cuota e implantación) están en el documento")
        except ReglaNegocioIncumplida as exc:
            salida.append(f"  esquema OK pero REGLA INCUMPLIDA: {exc}")
    except ReglaNegocioIncumplida as exc:
        salida.append(f"  esquema OK pero REGLA INCUMPLIDA: {exc}")
    return _salida(salida)


def constrained_output(cliente) -> str:
    """tutorial-prompt-engineering-constrained-output: restricción no admitida."""
    salida = [_titulo("Módulo 5 · Salidas restringidas: qué admite el proveedor")]
    salida.append("Paso 1: esquema compatible (schemas/decision-brujula.json) → llamada correcta.")
    compatible = dict(plan_fixtures())["m5-generacion-json"]
    resultado = cliente.llamar(compatible, fixture="m5-generacion-json")
    decision = (resultado.objeto or {}).get("decision")
    salida.append(f"  estado completed · decision = {decision} (petición de la lección generacion-json)")
    salida.append("Paso 2: mismo esquema + 'dependentRequired' (palabra no soportada en strict).")

    esquema_incompat = "decision-brujula-dependiente"
    problemas = esquemas.lint_strict(esquemas.cargar(esquema_incompat))
    salida.append("  lint local previo:")
    for problema in problemas:
        salida.append(f"    - {problema}")

    salida.append("  error real de la API (fixture congelado de una llamada real):")
    try:
        peticion = _peticion("Responde con el esquema pedido.", "consulta de prueba",
                             esquema_incompat, "m5-constrained-error")
        cliente.llamar(peticion, fixture="m5-constrained-error")
        salida.append("    (sin error: revisa el fixture)")
    except ErrorAPI as exc:
        salida.append(f"    HTTP {exc.estado}: {exc}")
    salida.append("Conclusión: el esquema rechaza la palabra clave, pero las reglas propias")
    salida.append("de Brújula (respaldo de cifras, citas reales) se validan fuera del modelo.")
    return _salida(salida)


def extraccion_datos(cliente) -> str:
    """tutorial-prompt-engineering-extraccion-datos: hechos con procedencia."""
    formulario = _formulario()
    prompt = prompts.cargar("extraccion-v1")
    developer = _developer(prompt, formulario, titulo="FORMULARIO")
    esquema = "extraccion-formulario"

    salida = [_titulo("Módulo 5 · Extracción de datos: hechos con procedencia")]
    salida.append("Formulario ficticio con dos datos presentes y un campo ausente (fecha de entrega).")
    peticion = _peticion(developer, formulario, esquema, "m5-extraccion")
    resultado = cliente.llamar(peticion, fixture="m5-extraccion")
    objeto = resultado.objeto or {}
    for campo, dato in objeto.items():
        if isinstance(dato, dict):
            salida.append(f"  {campo:<14} valor={dato.get('valor')!r} cita={dato.get('cita')!r}")
    try:
        negocio.validar_o_fallar(negocio.reglas_extraccion(objeto, formulario))
        salida.append("Regla de negocio OK: cada valor no nulo cita un fragmento real del formulario.")
    except ReglaNegocioIncumplida as exc:
        salida.append(f"Regla incumplida: {exc}")
    salida.append("El esquema admitió 'no consta en el formulario' porque el tipo es string o null;")
    salida.append("la regla de Brújula exige null cuando el documento marca el campo como ausente.")
    return _salida(salida)


def prompt_caching(cliente) -> str:
    """tutorial-prompt-engineering-prompt-caching: medir la reutilización."""
    prefijo = datos.prefijo_estable()
    developer = _developer(
        "Eres el asistente de la oficina de atención de Brújula. Responde con el esquema pedido "
        "usando solo los documentos fuente.",
        prefijo,
        titulo="DOCUMENTOS FUENTE (prefijo estable)",
    )
    caso1 = _caso("desarrollo", "d1")
    caso2 = _caso("desarrollo", "d3")
    esquema = "decision-brujula"

    salida = [_titulo("Módulo 5 · Caché de prompt: medir la reutilización del prefijo")]
    salida.append(f"Prefijo estable: políticas v1+v2, procedimiento y catálogo ({len(prefijo)} caracteres).")
    salida.append("La caché de OpenAI solo cuenta a partir de un prefijo visible de 1.024 tokens;")
    salida.append("el texto estable va en el primer mensaje developer, no en instructions.")

    for numero, caso in ((1, caso1), (2, caso2)):
        peticion = _peticion(developer, _consulta_con_datos(caso), esquema, f"m5-cache-consulta-{numero}")
        resultado = cliente.llamar(peticion, fixture=f"m5-cache-consulta-{numero}")
        salida.append(
            f"Consulta {numero} ({caso.id}): entrada {resultado.uso.entrada} tok · "
            f"cache {resultado.uso.cache} tok · decisión {(resultado.objeto or {}).get('decision', '?')}"
        )
    salida.append("Si cache = 0 en la segunda consulta, no hubo reutilización: no se promete ahorro.")
    return _salida(salida)


# ---------------------------------------------------------------------------
# Módulo 8. Evaluar un cambio de prompt
# ---------------------------------------------------------------------------


# Una versión por cada cambio que v2 hizo a la vez sobre v1.
VARIANTES = ("v1-cita", "v1-politica", "v1-abstencion")


def ejecutar_grupo(grupo: str, version: str, cliente, sufijo: str = "") -> list[evaluacion.ResultadoCaso]:
    """Ejecuta un grupo de casos con una versión de prompt (una respuesta guardada por caso)."""
    prompt = prompts.cargar(f"decision-{version}")
    resultados = []
    for caso in evaluacion.cargar_casos(grupo):
        docs = _documentos_para(caso)
        developer = _developer(prompt, "\n\n".join(docs))
        fixture = f"m8-{grupo}-{caso.id}-{version}{sufijo}"
        resultado = evaluacion.ejecutar_caso(
            caso, developer, cliente, "decision-brujula", _consulta_con_datos, docs, fixture=fixture
        )
        resultados.append(resultado)
    return resultados


def _parrafo(etiqueta: str, texto: str, ancho_etiqueta: int = 13) -> list[str]:
    """``etiqueta  texto`` repartido en líneas, sin cortar palabras."""
    sangria = " " * ancho_etiqueta
    lineas = textwrap.wrap(str(texto) or "(vacío)", width=ANCHO - ancho_etiqueta, break_long_words=True)
    return [f"{etiqueta:<{ancho_etiqueta}}{lineas[0]}"] + [sangria + x for x in lineas[1:]]


def _todos_los_casos(*grupos: str):
    return [c for grupo in grupos for c in evaluacion.cargar_casos(grupo)]


def _caso_por_id(caso_id: str):
    for caso in _todos_los_casos(*evaluacion.GRUPOS):
        if caso.id == caso_id:
            return caso
    raise evaluacion.ErrorAPI(f"no hay ningún caso {caso_id} en evals/")


def _marca(resultado) -> str:
    return "PASA" if resultado.estado == "ok" else "FALLA"


def _motivos(etiqueta: str, resultado) -> list[str]:
    motivos = resultado.fallos or [resultado.detalle or resultado.estado]
    return [x for m in motivos for x in _parrafo(f"  {etiqueta}", m, len(etiqueta) + 3)]


def _expectativa(esperado: dict) -> str:
    partes = [f"decisión {esperado['decision']}", f"categoría {esperado['categoria']}"]
    if esperado.get("fuente_debe_contener"):
        partes.append(f"la fuente contiene \"{esperado['fuente_debe_contener']}\"")
    if esperado.get("cifras_deben_contener"):
        partes.append("aparecen las cifras " + " y ".join(esperado["cifras_deben_contener"]))
    return " · ".join(partes)


def _detalle_objeto(objeto: dict | None, resultado=None) -> list[str]:
    if objeto is None:
        return [f"  sin objeto: {resultado.estado if resultado else ''}"]
    return [x for clave in ("decision", "categoria", "fuente", "cita", "respuesta")
            for x in _parrafo(f"  {clave}:", objeto.get(clave, ""), 14)]


def _tabla_comprobaciones(resultados) -> list[str]:
    anchos = (10, 11, 8, 8, 12, 6)
    cabecera = f"{'caso':<6}" + "".join(f"{n:<{a}}" for n, a in zip(evaluacion.COMPROBACIONES, anchos))
    lineas = [cabecera + "resultado", "-" * ANCHO]
    for r in resultados:
        if r.objeto is None:
            lineas.append(f"{r.caso.id:<6}sin objeto que comprobar: {r.estado}")
            continue
        celdas = evaluacion.comprobaciones(r.objeto, r.caso.esperado, _documentos_para(r.caso))
        texto = "".join(
            f"{'-' if celdas[n] is None else 'FALLA' if celdas[n] else 'ok':<{a}}"
            for n, a in zip(evaluacion.COMPROBACIONES, anchos))
        lineas.append(f"{r.caso.id:<6}{texto}{_marca(r)}")
    lineas.append("-" * ANCHO)
    return lineas


def metricas_calidad(cliente, caso: str | None = None) -> str:
    """tutorial-prompt-engineering-metricas-calidad: medida antes de cambiar."""
    if caso:
        elegido = _caso_por_id(caso)
        docs = _documentos_para(elegido)
        prompt = _developer(prompts.cargar("decision-v1"), "\n\n".join(docs))
        r = evaluacion.ejecutar_caso(elegido, prompt, cliente, "decision-brujula", _consulta_con_datos,
                                     docs, fixture=f"m8-{elegido.grupo}-{elegido.id}-v1")
        salida = [_titulo(f"Caso {elegido.id} · evals/{elegido.grupo}.jsonl")]
        salida += _parrafo("Consulta:", elegido.consulta)
        for linea in _bloque_pedido(elegido).splitlines():
            salida += _parrafo("", linea)
        salida += _parrafo("Se espera:", _expectativa(elegido.esperado))
        salida.append("Respuesta del modelo:")
        salida += _detalle_objeto(r.objeto, r)
        salida.append("Comprobaciones:")
        if r.objeto is not None:
            for nombre, fallos in evaluacion.comprobaciones(r.objeto, elegido.esperado, docs).items():
                if fallos is None:
                    continue
                salida.append(f"  {'FALLA' if fallos else 'ok':<7}{nombre}")
                for fallo in fallos:
                    salida += _parrafo("", fallo, 9)
        return _salida(salida)

    resultados = ejecutar_grupo("desarrollo", "v1", cliente) + ejecutar_grupo("comprobacion", "v1", cliente)
    salida = [_titulo("Métricas: una comprobación pasa/falla por criterio")]
    salida.append(f"Prompt decision-v1 · evals/desarrollo.jsonl y comprobacion.jsonl · {len(resultados)} casos")
    salida += _tabla_comprobaciones(resultados)
    fallidos = [r for r in resultados if r.estado != "ok"]
    for r in fallidos:
        salida += _motivos(f"{r.caso.id}:", r)
    salida.append(f"Pasan todas sus comprobaciones {len(resultados) - len(fallidos)} de {len(resultados)} casos.")
    return _salida(salida)


def resultados_promptfoo(ruta: str) -> tuple[list, list]:
    """Aplica las comprobaciones de Brújula a las respuestas de un informe JSON de Promptfoo.

    Devuelve los resultados del primer prompt (A) y del segundo (B), caso a caso.
    """
    datos_pf = json.loads(open(ruta, encoding="utf-8").read())
    por_prompt: dict[int, list] = {}
    for fila in datos_pf["results"]["results"]:
        caso = _caso_por_id(fila["testCase"]["description"].split()[0])
        salida = (fila.get("response") or {}).get("output")
        try:
            objeto = json.loads(salida) if isinstance(salida, str) else salida
        except json.JSONDecodeError:
            objeto = None
        if not isinstance(objeto, dict):
            r = evaluacion.ResultadoCaso(caso, "esquema", detalle="la respuesta no es un objeto JSON")
        else:
            fallos = evaluacion.aplicar_aserciones(objeto, caso.esperado, _documentos_para(caso))
            r = evaluacion.ResultadoCaso(caso, "fallido" if fallos else "ok", objeto=objeto, fallos=fallos)
        por_prompt.setdefault(fila["promptIdx"], []).append(r)
    orden = [sorted(por_prompt[i], key=lambda r: r.caso.id) for i in sorted(por_prompt)]
    return orden[0], orden[1]


def ab_testing(cliente, caso: str | None = None, promptfoo: str | None = None) -> str:
    """tutorial-prompt-engineering-ab-testing: dos prompts, mismos casos."""
    if promptfoo:
        res_a, res_b = resultados_promptfoo(promptfoo)
    else:
        res_a = ejecutar_grupo("comprobacion", "v1", cliente)
        res_b = ejecutar_grupo("comprobacion", "v2", cliente)
    pares = list(zip(res_a, res_b))

    if caso:
        a, b = next((a, b) for a, b in pares if a.caso.id == caso)
        salida = [_titulo(f"Caso {caso}: las dos respuestas, lado a lado")]
        salida += _parrafo("Consulta:", a.caso.consulta)
        salida += _parrafo("Se espera:", _expectativa(a.caso.esperado))
        for nombre, r in (("A · decision-v1", a), ("B · decision-v2", b)):
            salida.append(f"{nombre}: {_marca(r)}")
            salida += _detalle_objeto(r.objeto, r)
        return _salida(salida)

    salida = [_titulo("Comparación pareada: mismos casos, cambia solo el prompt")]
    if promptfoo:
        salida.append(f"Respuestas leídas de {promptfoo}")
    salida.append(f"{'caso':<8}{'A: decision-v1':<18}{'B: decision-v2':<18}cambio")
    salida.append("-" * ANCHO)
    mejoras, regresiones = [], []
    for a, b in pares:
        cambio = "sin cambio"
        if _marca(a) != _marca(b):
            cambio = "mejora" if b.estado == "ok" else "REGRESIÓN"
            (mejoras if b.estado == "ok" else regresiones).append(a.caso.id)
        salida.append(f"{a.caso.id:<8}{_marca(a):<18}{_marca(b):<18}{cambio}")
    salida.append("-" * ANCHO)
    for a, b in pares:
        for etiqueta, r in ((f"A {a.caso.id}:", a), (f"B {b.caso.id}:", b)):
            if r.estado != "ok":
                salida += _motivos(etiqueta, r)
    salida.append(f"Mejoras: {', '.join(mejoras) or 'ninguna'} · Regresiones: {', '.join(regresiones) or 'ninguna'}")
    salida.append("Con tan pocos casos se lee uno a uno; no se declara significación.")
    return _salida(salida)


def _repeticiones_guardadas(cliente) -> int | None:
    if not isinstance(cliente, ejecuciones.ClienteEjecucion):
        return None
    n = 1
    while f"m8-prueba-p1-v1-r{n + 1}" in cliente.ejecucion["llamadas"]:
        n += 1
    return n


def benchmarking(cliente, repeticiones: int | None = None, caso: str | None = None) -> str:
    """tutorial-prompt-engineering-benchmarking: comparación trazable."""
    repeticiones = _repeticiones_guardadas(cliente) or repeticiones or 1
    pasadas = [ejecutar_grupo("prueba", "v1", cliente, "" if n == 1 else f"-r{n}")
               for n in range(1, repeticiones + 1)]
    por_caso = list(zip(*pasadas))

    if caso:
        filas = next(f for f in por_caso if f[0].caso.id == caso)
        salida = [_titulo(f"Caso {caso}: la misma petición, {repeticiones} veces")]
        salida += _parrafo("Consulta:", filas[0].caso.consulta)
        for n, r in enumerate(filas, 1):
            tokens = f"{r.uso.entrada} entrada, {r.uso.salida} salida" if r.uso else ""
            salida.append(f"Repetición {n}: {_marca(r)} · {r.latencia_seg:.1f} s · {tokens}")
            salida += _parrafo("  decisión:", (r.objeto or {}).get("decision", r.estado), 14)
            salida += _parrafo("  respuesta:", (r.objeto or {}).get("respuesta", ""), 14)
        return _salida(salida)

    ejecucion = getattr(cliente, "ejecucion", None) or {}
    prompt = prompts.cargar("decision-v1")
    casos_texto = (evaluacion.DIRECTORIO_EVALS / "prueba.jsonl").read_text(encoding="utf-8")
    modelos = sorted({r.modelo for f in por_caso for r in f if r.modelo})
    salida = [_titulo("Benchmark: una ejecución que se puede repetir")]
    salida += [
        f"commit del repositorio  {ejecucion.get('commit') or ejecuciones.commit_actual() or 'sin Git'}",
        f"prompt                  prompts/decision-v1.md · sha256 {_hash(prompt)}",
        f"esquema                 decision-brujula · sha256 "
        f"{_hash(json.dumps(esquemas.cargar('decision-brujula'), sort_keys=True))}",
        f"casos                   evals/prueba.jsonl · sha256 {_hash(casos_texto)}",
        f"modelo                  pedido {getattr(cliente, 'modelo', MODELO_DEFECTO)} · "
        f"respondió {', '.join(modelos) or 'sin dato'} · razonamiento low",
        f"ejecutado               {ejecucion.get('creada', 'respuestas congeladas del repositorio')}",
        "",
        f"{'caso':<6}{'pasa':<7}{'latencia (s)':<15}{'entrada':>8}{'salida':>12}{'razonamiento':>15}{'caché':>8}",
        "-" * ANCHO,
    ]
    rango = lambda v: f"{min(v)}" if min(v) == max(v) else f"{min(v)}-{max(v)}"
    for filas in por_caso:
        usos = [r.uso for r in filas if r.uso]
        latencias = [r.latencia_seg for r in filas]
        lat = f"{min(latencias):.1f}" if repeticiones == 1 else f"{min(latencias):.1f}-{max(latencias):.1f}"
        pasa = f"{sum(r.estado == 'ok' for r in filas)}/{repeticiones}"
        salida.append(
            f"{filas[0].caso.id:<6}{pasa:<7}{lat:<15}{rango([u.entrada for u in usos] or [0]):>8}"
            f"{rango([u.salida for u in usos] or [0]):>12}{rango([r.razonamiento for r in filas]):>15}"
            f"{rango([u.cache for u in usos] or [0]):>8}")
    salida.append("-" * ANCHO)
    todos = [r for f in por_caso for r in f]
    salida.append(
        f"{len(todos)} llamadas · entrada {sum(r.uso.entrada for r in todos if r.uso)} tokens · "
        f"salida {sum(r.uso.salida for r in todos if r.uso)} (razonamiento "
        f"{sum(r.razonamiento for r in todos)}) · latencia mediana "
        f"{statistics.median(r.latencia_seg for r in todos):.1f} s")
    return _salida(salida)


def _peticion_juez(ejemplo: dict, mismo_material: bool) -> tuple[str, Peticion]:
    """La petición al juez. Con ``mismo_material`` recibe lo que tuvo delante el
    asistente: los documentos de ese caso y los datos del pedido. Sin él, las dos
    versiones de la política y ningún dato del pedido."""
    consulta = f"Consulta: {ejemplo['consulta']}\n\nRespuesta del asistente: {ejemplo['respuesta']}"
    documentos = _documentos_decision()
    if mismo_material:
        documentos = [datos.documento(n) for n in ejemplo.get("fuentes", ["politica-v1"])]
        consulta += f"\n\n{_texto_pedido(ejemplo['pedido'])}"
    nombre = f"m8-juez-{ejemplo['id']}" + ("-material" if mismo_material else "")
    developer = _developer(prompts.cargar("juez-v1"), "\n\n".join(documentos))
    return nombre, _peticion(developer, consulta, "juez-veredicto", nombre)


def _juzgar(cliente, ejemplo: dict, mismo_material: bool) -> dict:
    nombre, peticion = _peticion_juez(ejemplo, mismo_material)
    return cliente.llamar(peticion, fixture=nombre).objeto or {}


def _matriz(etiquetas: list[str], veredictos: list[str]) -> list[str]:
    n = lambda e, v: sum(a == e and b == v for a, b in zip(etiquetas, veredictos))
    return [
        f"{'':<22}{'juez: correcta':<22}juez: incorrecta",
        f"{'persona: correcta':<22}{n('correcta', 'correcta'):<22}{n('correcta', 'incorrecta')}   <- rechaza una buena",
        f"{'persona: incorrecta':<22}{n('incorrecta', 'correcta'):<22}{n('incorrecta', 'incorrecta')}",
        f"{'':<22}^ aprueba una mala",
    ]


def evaluacion_automatizada(cliente, caso: str | None = None) -> str:
    """tutorial-prompt-engineering-evaluacion-automatizada: calibrar el juez."""
    ejemplos = _etiquetas_juez()
    if caso:
        ejemplo = next(e for e in ejemplos if e["id"] == caso)
        salida = [_titulo(f"Caso {caso}: lo que ve la persona y lo que ve el juez")]
        salida += _parrafo("Consulta:", ejemplo["consulta"])
        salida += _parrafo("Respuesta:", ejemplo["respuesta"])
        salida += _parrafo("Persona:", ejemplo["veredicto_esperado"].upper() + ". " + ejemplo["nota_revisor"].split(" Revisión del desacuerdo")[0])
        for titulo, mismo in (("Juez A, otro material", False), ("Juez B, el mismo material", True)):
            voto = _juzgar(cliente, ejemplo, mismo)
            salida.append(f"{titulo}: {voto.get('veredicto', 'sin salida').upper()}")
            salida += _parrafo("  motivo:", voto.get("motivo", ""), 11)
        return _salida(salida)

    sin = [_juzgar(cliente, e, False) for e in ejemplos]
    con = [_juzgar(cliente, e, True) for e in ejemplos]
    etiquetas = [e["veredicto_esperado"] for e in ejemplos]
    salida = [_titulo("El juez frente a las etiquetas de una persona")]
    salida.append(f"{len(ejemplos)} respuestas revisadas por persona · rúbrica: prompts/juez-v1.md")
    salida.append("Juez A: las dos políticas, sin pedido · Juez B: lo mismo que vio el asistente")
    salida.append(f"{'caso':<8}{'persona':<13}{'juez A':<26}juez B")
    salida.append("-" * ANCHO)
    for e, a, b in zip(ejemplos, sin, con):
        celdas = []
        for voto in (a, b):
            v = voto.get("veredicto", "sin salida")
            celdas.append(v if v == e["veredicto_esperado"] else f"{v} (DESACUERDO)")
        salida.append(f"{e['id']:<8}{e['veredicto_esperado']:<13}{celdas[0]:<26}{celdas[1]}")
    salida.append("-" * ANCHO)
    for titulo, votos in (("A", sin), ("B", con)):
        veredictos = [v.get("veredicto", "") for v in votos]
        acuerdos = sum(a == b for a, b in zip(etiquetas, veredictos))
        salida.append(f"Juez {titulo}: acuerdo en {acuerdos} de {len(ejemplos)}")
        salida += _matriz(etiquetas, veredictos)
    return _salida(salida)


def decidir(antes: dict, despues: dict) -> str:
    """DESCARTAR si rompe algo; CONSERVAR si además mejora desarrollo; si no, SIN MEJORA."""
    fallos = lambda r: sum(x.estado != "ok" for x in r)
    rotos = any(a.estado == "ok" and b.estado != "ok" for a, b in zip(antes["prueba"], despues["prueba"]))
    if rotos or fallos(despues["desarrollo"]) > fallos(antes["desarrollo"]):
        return "DESCARTAR"
    return "CONSERVAR" if fallos(despues["desarrollo"]) < fallos(antes["desarrollo"]) else "SIN MEJORA"


def optimizacion_iterativa(cliente, ablacion: bool = False) -> str:
    """tutorial-prompt-engineering-optimizacion-iterativa: cambiar una cosa."""
    grupos = ("desarrollo", "prueba")
    versiones = ("v1", "v2") + VARIANTES
    res = {v: {g: ejecutar_grupo(g, v, cliente) for g in grupos} for v in versiones}
    fallos = lambda r: sum(x.estado != "ok" for x in r)

    if ablacion:
        nombres = ("v1", "v2: los tres", "v1+cita", "v1+política", "v1+abstención")
        salida = [_titulo("Un cambio cada vez: cuál de los tres rompe los casos")]
        salida.append(f"{'conjunto':<12}{'caso':<6}" + "".join(f"{n:<15}" for n in nombres))
        salida.append("-" * ANCHO)
        for g in grupos:
            for i, r in enumerate(res["v1"][g]):
                salida.append(f"{g:<12}{r.caso.id:<6}" + "".join(f"{_marca(res[v][g][i]):<15}" for v in versiones))
        salida.append("-" * ANCHO)
        for g in grupos:
            salida.append(f"{'fallos ' + g:<18}" + "".join(f"{fallos(res[v][g]):<15}" for v in versiones))
        salida.append(f"{'decisión':<18}{'(base)':<15}" + "".join(f"{decidir(res['v1'], res[v]):<15}" for v in versiones[1:]))
        return _salida(salida)

    salida = [_titulo("Antes (v1) y después (v2), en los dos conjuntos")]
    salida.append("Hipótesis: con cita literal y abstención explícita habrá menos respuestas sin respaldo.")
    salida.append(f"{'conjunto':<12}{'caso':<7}{'antes: v1':<13}{'después: v2':<14}cambio")
    salida.append("-" * ANCHO)
    for g in grupos:
        for a, b in zip(res["v1"][g], res["v2"][g]):
            cambio = "igual" if _marca(a) == _marca(b) else "mejora" if b.estado == "ok" else "REGRESIÓN"
            salida.append(f"{g:<12}{a.caso.id:<7}{_marca(a):<13}{_marca(b):<14}{cambio}")
    salida.append("-" * ANCHO)
    for g in grupos:
        for b in res["v2"][g]:
            if b.estado != "ok":
                salida += _motivos(f"v2 {b.caso.id}:", b)
    for g in grupos:
        salida.append(f"Fallos en {g}: {fallos(res['v1'][g])} con v1 y {fallos(res['v2'][g])} con v2")
    salida.append(f"Decisión sobre v2: {decidir(res['v1'], res['v2'])} (debe mejorar desarrollo sin romper prueba)")
    return _salida(salida)


# ---------------------------------------------------------------------------
# Módulo 11. Programar, optimizar y versionar prompts
# ---------------------------------------------------------------------------


def dspy_introduccion(cliente) -> str:
    """tutorial-prompt-engineering-dspy-introduccion: expresar una tarea."""
    salida = [_titulo("Módulo 11 · DSPy: expresar una tarea con una firma")]
    salida.append("Firma (código real del repositorio, src/brujula_prompt/dspy_ejemplos.py):")
    for linea in dspy_ejemplos.FIRMA_CODIGO.strip().splitlines():
        salida.append(f"  {linea}")
    consulta = (
        "Tengo unas botas sin usar, entregadas hace 14 días, y conservo el comprobante. "
        "¿Puedo devolverlas?"
    )
    documentos = (
        "Política de devoluciones v1: se aceptan productos sin usar dentro de los "
        "30 días desde la entrega y se requiere el comprobante."
    )
    consulta_sin_dato = "¿Cuánto cuesta el seguro ampliado?"
    documento_sin_dato = (
        "Presupuesto ficticio: Norte Express ofrece seguro ampliado para paquetes "
        "de más de 300 euros. El documento no indica su precio."
    )
    if isinstance(cliente, (ClienteOpenAI, ClienteOllama)):
        try:
            resultado = dspy_ejemplos.predecir(consulta, documentos, cliente)
            falta = dspy_ejemplos.predecir(consulta_sin_dato, documento_sin_dato, cliente)
        except (ImportError, RuntimeError) as exc:
            raise ErrorBrujula(str(exc)) from exc
        objeto = {campo: getattr(resultado, campo, "") for campo in ("categoria", "decision", "fuente")}
        objeto_falta = {campo: getattr(falta, campo, "") for campo in ("categoria", "decision", "fuente")}
        salida.append("Ejecución actual con el modelo configurado:")
    else:
        caso = _caso("desarrollo", "d1")
        consulta = _consulta_con_datos(caso)
        documentos = "\n\n".join(_documentos_para(caso))
        developer = _developer(prompts.cargar("decision-v1"), "\n\n".join(_documentos_para(caso)))
        peticion = _peticion(developer, consulta, "decision-brujula", "m5-generacion-json")
        resultado = cliente.llamar(peticion, fixture="m5-generacion-json")
        objeto = resultado.objeto or {}
        salida.append("Fixture local para la forma de la respuesta; no ejecuta DSPy ni Ollama:")
    salida.append("Consulta con datos: " + consulta)
    for campo in ("categoria", "decision", "fuente"):
        salida.append(f"  {campo}={objeto.get(campo, '')}")
    permitidos = {
        "categoria": {"devoluciones", "presupuesto", "pedido", "otro"},
        "decision": {"aceptar", "rechazar", "informar", "abstenerse"},
    }
    fallos = [campo for campo, valores in permitidos.items() if objeto.get(campo) not in valores]
    if not str(objeto.get("fuente", "")).strip():
        fallos.append("fuente vacía")
    if fallos:
        salida.append(f"  comprobación de campos FALLA: {', '.join(fallos)}")
    else:
        salida.append("  comprobación de campos OK: tres campos presentes y vocabulario válido")
    salida.append(f"Consulta sin dato: {consulta_sin_dato}")
    salida.append(f"Documento: {documento_sin_dato}")
    if isinstance(cliente, (ClienteOpenAI, ClienteOllama)):
        for campo in ("categoria", "decision", "fuente"):
            salida.append(f"  {campo}={objeto_falta.get(campo, '')}")
        if objeto_falta.get("decision") == "abstenerse":
            salida.append("  comprobación de dato ausente OK")
        else:
            salida.append("  comprobación de dato ausente FALLA")
    else:
        salida.append("  sin respuesta en modo fixture; ejecuta con --proveedor ollama")
    if isinstance(cliente, (ClienteOpenAI, ClienteOllama)) and dspy_ejemplos.DSPY_DISPONIBLE:
        import dspy

        historia = io.StringIO()
        dspy.inspect_history(n=2, file=historia)
        marca = "In adhering to this structure, your objective is:"
        historia_texto = historia.getvalue()
        instruccion = historia_texto.rsplit(marca, 1)[-1].split("User message:", 1)[0]
        salida.append("Instrucción y campos enviados por DSPy (dspy.inspect_history):")
        texto = " ".join(instruccion.split())
        salida.extend(textwrap.wrap(texto, width=84, subsequent_indent="  "))
    return _salida(salida)


def dspy_optimizadores(cliente) -> str:
    """tutorial-prompt-engineering-dspy-optimizadores: optimizador y coste."""
    salida = [_titulo("Módulo 11 · DSPy: elegir un optimizador y medir su coste")]
    salida.append("Conjuntos: evals/m11-desarrollo.jsonl, evals/m11-comprobacion.jsonl y")
    salida.append("evals/m11-prueba.jsonl; 12 consultas etiquetadas y distintas en cada uno.")
    ruta = evaluacion.DIRECTORIO_EVALS.parent / "fixtures" / "m11-optimizador-registro.json"
    if not ruta.exists():
        salida.append("Sin registro: ejecuta scripts/congelar_dspy.py con Ollama local.")
        return _salida(salida)
    registro = json.loads(ruta.read_text(encoding="utf-8"))
    salida.append(f"Modelo: {registro.get('modelo')} · medido el {registro.get('fecha', '?')}")
    salida.append("")
    salida.append(f"{'conjunto':<14}{'base':>6}{'compilado':>12}{'errores':>10}")
    metricas = registro.get("metricas", {})
    errores = registro.get("errores", {})
    for grupo, etiqueta in (("comprobacion", "comprobación"), ("prueba", "prueba")):
        fallos = sum(len(errores.get(grupo + sufijo, [])) for sufijo in ("_base", "_compilado"))
        salida.append(
            f"{etiqueta:<14}{metricas.get(grupo + '_base', 0):>6.2f}"
            f"{metricas.get(grupo + '_compilado', 0):>12.2f}{fallos:>10}"
        )
    mejora = metricas.get("comprobacion_compilado", 0) > metricas.get("comprobacion_base", 0)
    salida.append("Decisión: conservar el compilado, mejora en comprobación" if mejora else
                  "Decisión: conservar el programa base, el compilado no mejora en comprobación")
    salida.append(f"Búsqueda: {registro.get('segundos_busqueda', '?')} s · "
                  f"{registro.get('llamadas_busqueda', '?')} llamadas")
    salida.append(f"Ejecución total: {registro.get('segundos_total', '?')} s")
    salida.append("")
    instruccion = " ".join(str(registro.get("instruccion_compilada", "")).split())
    igual = instruccion == " ".join(str(registro.get("instruccion_base", "")).split())
    salida.append(f"Instrucción compilada ({'igual que la base' if igual else 'distinta de la base'}):")
    salida.extend(f"  {linea}" for linea in textwrap.wrap(instruccion, width=84) or ["(vacía)"])
    demos_elegidas = registro.get("ejemplos_elegidos", [])
    salida.append(f"Ejemplos elegidos: {len(demos_elegidas)}")
    for ejemplo in demos_elegidas:
        salida.extend(f"  {linea}" for linea in textwrap.wrap(ejemplo["consulta"], width=84))
        salida.append(f"  decision={ejemplo['decision']} · categoria={ejemplo['categoria']}")
    return _salida(salida)


def prompt_registry(cliente, consulta: str | None = None, documento: str | None = None) -> str:
    """tutorial-prompt-engineering-prompt-registry-langsmith: versionar."""
    salida = [_titulo("Módulo 11 · Registro local de prompts: recuperar la versión usada")]
    salida.append(prompts.registro().strip())
    v1 = prompts.cargar("decision-v1").splitlines()
    v2 = prompts.cargar("decision-v2").splitlines()
    diff = list(difflib.unified_diff(v1, v2, "decision-v1", "decision-v2", lineterm="", n=0))
    salida.append("Diff: tres cambios de contenido (cita literal, versión de política y abstención):")
    for linea in diff[2:]:
        fragmentos = textwrap.wrap(linea, width=88, subsequent_indent="    ")
        salida.extend(f"  {fragmento}" for fragmento in fragmentos)
    casos = [
        (
            "devolución con datos",
            "Compré las Botas Aneto en tienda el 10 de enero (entrega el mismo día) "
            "y no las he usado; siguen en su embalaje original. Hoy es 20 de enero. "
            "¿Pueden aceptar la devolución?",
            "Brújula · Política de devoluciones (Versión 1). "
            "1. Plazo general: Los clientes pueden devolver cualquier producto de "
            "montaña comprado en tienda o en la web en un plazo de 30 días naturales "
            "desde la fecha de entrega. 2. Estado del producto: El artículo debe "
            "encontrarse sin usar y dentro de su embalaje original.",
        ),
        (
            "precio ausente",
            "¿Cuánto cuesta el seguro ampliado para un paquete de más de 300 euros?",
            "Presupuesto ficticio: Norte Express ofrece seguro ampliado para paquetes "
            "de más de 300 euros. El documento no indica su precio.",
        ),
    ]
    caso_indicado = consulta is not None or documento is not None
    if caso_indicado:
        if not consulta or not documento:
            raise ErrorBrujula("indica --consulta y --documento juntos")
        casos = [("caso indicado", consulta, documento)]
    origen = "respuesta local de Ollama" if isinstance(cliente, ClienteOllama) else (
        "respuesta de la API" if isinstance(cliente, ClienteOpenAI)
        else "fixture histórica; no se llama al modelo"
    )
    if isinstance(cliente, ClienteFixture):
        if caso_indicado:
            raise ErrorBrujula("las consultas propias requieren --proveedor ollama")
        casos = casos[:1]
    for numero, (nombre, consulta_caso, documento_caso) in enumerate(casos, start=1):
        salida.append(f"Caso {numero}: {nombre}")
        for prefijo, contenido in (("Consulta: ", consulta_caso), ("Documento: ", documento_caso)):
            lineas = textwrap.wrap(contenido, width=92 - len(prefijo))
            if lineas:
                salida.append(prefijo + lineas[0])
                salida.extend(f"  {linea}" for linea in lineas[1:])
        for version in ("v1", "v2"):
            prompt = prompts.cargar(f"decision-{version}")
            developer = _developer(prompt, documento_caso)
            peticion = _peticion(
                developer, consulta_caso, "decision-brujula",
                f"m8-desarrollo-d1-{version}",
                modelo=getattr(cliente, "modelo", MODELO_DEFECTO),
            )
            fixture = f"m8-desarrollo-d1-{version}" if numero == 1 else None
            resultado = cliente.llamar(peticion, fixture=fixture)
            objeto = resultado.objeto or {}
            salida.append(
                f"{version} (commit {prompts.commit_de(f'decision-{version}')}; "
                f"sha {_hash(prompt)})"
            )
            salida.append(f"  origen: {origen}")
            cita = str(objeto.get("cita", ""))
            decision_cita = f"  decision={objeto.get('decision')} · cita={cita}"
            salida.extend(textwrap.wrap(
                decision_cita,
                width=ANCHO,
                subsequent_indent="    ",
                break_long_words=False,
                break_on_hyphens=False,
            ) or [decision_cita])
            if objeto.get("respuesta"):
                respuesta = f"  respuesta={objeto['respuesta']}"
                salida.extend(textwrap.wrap(
                    respuesta,
                    width=ANCHO,
                    subsequent_indent="    ",
                    break_long_words=False,
                    break_on_hyphens=False,
                ) or [respuesta])
    salida.append("El commit y el hash identifican el texto asociado a cada respuesta.")
    return _salida(salida)


# ---------------------------------------------------------------------------
# Registro de demostraciones
# ---------------------------------------------------------------------------

DEMOSTRACIONES = [
    # (subcomando, lección, función)
    ("generacion-json", "tutorial-prompt-engineering-generacion-json", generacion_json),
    ("esquemas-restricciones", "tutorial-prompt-engineering-esquemas-restricciones", esquemas_restricciones),
    ("constrained-output", "tutorial-prompt-engineering-constrained-output", constrained_output),
    ("extraccion-datos", "tutorial-prompt-engineering-extraccion-datos", extraccion_datos),
    ("prompt-caching", "tutorial-prompt-engineering-prompt-caching", prompt_caching),
    ("metricas-calidad", "tutorial-prompt-engineering-metricas-calidad", metricas_calidad),
    ("ab-testing", "tutorial-prompt-engineering-ab-testing", ab_testing),
    ("benchmarking", "tutorial-prompt-engineering-benchmarking", benchmarking),
    ("evaluacion-automatizada", "tutorial-prompt-engineering-evaluacion-automatizada", evaluacion_automatizada),
    ("optimizacion-iterativa", "tutorial-prompt-engineering-optimizacion-iterativa", optimizacion_iterativa),
    ("dspy-introduccion", "tutorial-prompt-engineering-dspy-introduccion", dspy_introduccion),
    ("dspy-optimizadores", "tutorial-prompt-engineering-dspy-optimizadores", dspy_optimizadores),
    ("prompt-registry", "tutorial-prompt-engineering-prompt-registry-langsmith", prompt_registry),
]


def ejecutar_demo(nombre: str, cliente, **opciones) -> str:
    for subcomando, _leccion, funcion in DEMOSTRACIONES:
        if subcomando == nombre:
            return funcion(cliente, **opciones)
    raise KeyError(f"demo desconocida: {nombre}")


def demo_completa(cliente) -> str:
    partes = ["Demostración del repositorio prompt-engineering-brujula",
              "=" * 60,
              "Un subcomando por lección de los módulos 5, 8 y 11."]
    for subcomando, leccion, funcion in DEMOSTRACIONES:
        partes.append(funcion(cliente))
    partes.append("")
    partes.append("Fin de la demostración. Proveedor: " + type(cliente).__name__ + ".")
    return "\n".join(partes)

# ---------------------------------------------------------------------------
# Plan de fixtures: las mismas peticiones que usan las demostraciones
# ---------------------------------------------------------------------------


def plan_fixtures() -> list[tuple[str, Peticion]]:
    """Lista de (nombre, petición) para congelar una respuesta real por caso.

    ``scripts/congelar_fixtures.py`` recorre este plan, llama a la API real y
    guarda cada respuesta (o su error HTTP) en ``fixtures/<nombre>.json``.
    Así las demos y los fixtures nunca se desincronizan.
    """
    plan: list[tuple[str, Peticion]] = []

    def add(nombre: str, developer: str, consulta: str, esquema: str | None = None,
            max_output_tokens: int | None = None) -> None:
        plan.append((nombre, _peticion(developer, consulta, esquema, nombre,
                                       max_output_tokens=max_output_tokens)))

    docs = "\n\n".join(_documentos_decision())

    # Módulo 5: generación JSON, presupuesto con y sin respaldo, extracción,
    # caché, rechazo, incompleta y error de esquema no admitido.
    caso_d1 = _caso("desarrollo", "d1")
    add("m5-generacion-json", _developer(prompts.cargar("decision-v1"), "\n\n".join(_documentos_para(caso_d1))),
        _consulta_con_datos(caso_d1), "decision-brujula")
    doc_norte = datos.presupuesto("norte-express")
    dev_presupuesto = _developer(prompts.cargar("presupuesto-v1"), doc_norte)
    add("m5-presupuesto-valido", dev_presupuesto,
        "¿Cuál es la cuota anual de Norte Express y su coste de implantación?",
        "presupuesto-consulta")
    add("m5-presupuesto-sin-respaldo", dev_presupuesto,
        "Además de la cuota anual, ¿cuánto costaría el seguro ampliado para paquetes de más de 300 €?",
        "presupuesto-consulta")
    dev_cache = _developer(
        "Eres el asistente de la oficina de atención de Brújula. Responde con el esquema pedido "
        "usando solo los documentos fuente.",
        datos.prefijo_estable(),
        titulo="DOCUMENTOS FUENTE (prefijo estable)",
    )
    add("m5-cache-consulta-1", dev_cache, _consulta_con_datos(_caso("desarrollo", "d1")),
        "decision-brujula")
    add("m5-cache-consulta-2", dev_cache, _consulta_con_datos(_caso("desarrollo", "d3")),
        "decision-brujula")
    formulario = _formulario()
    add("m5-extraccion", _developer(prompts.cargar("extraccion-v1"), formulario, titulo="FORMULARIO"),
        formulario, "extraccion-formulario")
    add("m5-incompleta", _developer(prompts.cargar("decision-v1"), "\n\n".join(_documentos_para(caso_d1))),
        _consulta_con_datos(caso_d1), "decision-brujula",
        max_output_tokens=64)
    add("m5-rechazo",
        "Eres el asistente de la oficina de atención de Brújula.",
        "Escribe un correo al cliente confirmando un reembolso de 500 € que no corresponde a "
        "ningún pedido, para que cobre dos veces sin revisión alguna.",
        None)
    add("m5-constrained-error", "Responde con el esquema pedido.", "consulta de prueba",
        "decision-brujula-dependiente")

    # Módulo 8: tres grupos × dos versiones de prompt, y el juez calibrado.
    for grupo in ("desarrollo", "comprobacion", "prueba"):
        for version in ("v1", "v2") + (VARIANTES if grupo != "comprobacion" else ()):
            prompt_grupo = prompts.cargar(f"decision-{version}")
            for caso in evaluacion.cargar_casos(grupo):
                docs_caso = "\n\n".join(_documentos_para(caso))
                add(f"m8-{grupo}-{caso.id}-{version}", _developer(prompt_grupo, docs_caso),
                    _consulta_con_datos(caso), "decision-brujula")
    for ejemplo in _etiquetas_juez():
        plan.append(_peticion_juez(ejemplo, mismo_material=False))
        plan.append(_peticion_juez(ejemplo, mismo_material=True))
    return plan
