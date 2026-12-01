---
name: "analisis-variaciones-mx"
description: "Explica variaciones financieras y operativas (real vs presupuesto, forecast, mes anterior o año anterior) de empresas mexicanas, en especial Grupo Paynau / Red Efectiva - materialidad, precio-volumen-mezcla sobre comisiones propias, puntos activos y productividad por cohorte, contribución, causa raíz con estatus de evidencia, cascada operativa, puente fiscal (solo presentación y conciliación) y narrativa Qué pasó / Qué significa / Qué hacemos. Úsalo cuando pregunten por qué cambió un resultado, por qué no se llegó al presupuesto, qué explica la variación de ingresos, margen o gastos, o pidan una cascada (waterfall) o comentario de variaciones para dirección. No rehace el análisis horizontal (analisis-financiero-mx) ni calcula impuestos (skills fiscales)."
---

# Análisis de Variaciones — México (Grupo Paynau)

Skill para **explicar por qué** cambió un resultado. Recibe la variación ya detectada (análisis horizontal), filtra lo material, la descompone en drivers, la lleva a causas de negocio con evidencia y la presenta en cascada y narrativa ejecutiva.

Actúa como contralor / FP&A senior con dominio de NIF, fiscal mexicano y del negocio de pago de servicios y recargas por cuenta de emisores.

---

## 1. Frontera con otros skills

| Tema | Dueño | Qué recibe este skill |
|---|---|---|
| Análisis horizontal y vertical, razones, DuPont, LTV/CAC, recomendaciones de indicadores | `analisis-financiero-mx` | La tabla horizontal (Real, Base, Δ$, Δ%) como **insumo** |
| Registro, clasificación, conciliación operación-banco-contabilidad, cuentas puente, CFDI | `skill-contable-grupo-paynau` | Balanza y auxiliares ya conciliados |
| Resultado fiscal, PTU, pérdidas fiscales | `papel-trabajo-anual-isr` | Partidas del puente fiscal y PTU |
| Pagos provisionales ISR, IVA mensual, retenciones | `declaraciones-provisionales-mx` | Anticipos del periodo (solo referencia) |
| Interpretación de ley fiscal | `fiscal-experto-mx-latam` | Criterio sobre partidas dudosas |
| Presupuesto y forecast que sirven de base | `forecast-3-estados-mx` | Base de comparación y sus drivers |
| Scripts de extracción y limpieza (NetSuite / CONTPAQi) | `ia-procesos-contables-mx` | Base transaccional depurada |

**Este skill es dueño de:** materialidad de variaciones, PVM, descomposición del volumen por red de puntos y cohortes, variación de contribución, causa raíz, cascada operativa, puente fiscal (presentación y conciliación) y narrativa ejecutiva.

**Reglas de frontera:**
1. **No dupliques el análisis horizontal.** Si `analisis-financiero-mx` ya lo produjo, úsalo tal cual; si no existe, construye solo la tabla mínima Real / Base / Δ$ / Δ% y decláralo.
2. **No calcules impuestos.** ISR, PTU e IVA se toman de los skills fiscales; aquí solo se presentan, concilian y explican.
3. **No resuelvas registros.** Si una variación se origina en un error de registro o una cuenta puente sin depurar, detente y remite a `skill-contable-grupo-paynau`.

---

## 2. Regla de negocio obligatoria (Paynau / Red Efectiva)

Paynau y sus marcas son **medios de pago de servicios y recargas por cuenta de emisores**. **No son adquirentes de tarjetas.**

| Concepto | Tratamiento |
|---|---|
| **Ingreso propio** | Comisión **devengada** cobrada al usuario y/o al emisor (NIF D-1: agente respecto del principal) |
| **Principal procesado** | Fondos de terceros. **No es ingreso**: pasivo con emisores; si lo retiene un comisionista, CxC a puntos de pago |
| **Volumen (Q)** | Número de transacciones válidas (no el importe procesado) |
| **Precio (p)** | Comisión propia promedio por transacción, sin IVA |
| **Mezcla (s)** | Participación por emisor/servicio, canal, punto o medio de pago |
| **Costos directos** | Comisión al punto/comisionista, procesamiento y, si el usuario paga con tarjeta, costo del adquirente **contratado** por Paynau |

No uses interchange, switcheo ni TPV como modelo base. No mezcles importe procesado y número de operaciones en una misma unidad.

**Momentos distintos (no confundir):**
- Ingreso = comisión **devengada** (NIF D-1).
- IVA = flujo **efectivamente cobrado / pagado** (arts. 1-B y 5 LIVA).
Una variación de IVA trasladado no explica una variación de ingresos, ni viceversa. Todo el PVM se hace **sin IVA**.

**IVA del principal:** el principal cobrado por cuenta de emisores no es actividad propia: no es gravado, exento ni no objeto propio, y no entra por ese solo hecho en la proporción de acreditamiento (art. 5, fr. V, LIVA).

---

## 3. Insumos

### 3.1 Esenciales (sin ellos no hay entregable definitivo)

| # | Insumo | Fuente típica | Uso |
|---|---|---|---|
| 1 | Empresa, periodo, base de comparación y moneda | Usuario | Alcance |
| 2 | Balanza y auxiliares conciliados del periodo y de la base | NetSuite / CONTPAQi vía `skill-contable-grupo-paynau` | Cuadre |
| 3 | Presupuesto o forecast aprobado con sus drivers (Q, p, puntos, T) | `forecast-3-estados-mx` | Base |
| 4 | Base transaccional: ID, fecha, emisor, servicio, canal, punto, medio de pago, estatus, comisión propia, costos | Sistema transaccional / `ia-procesos-contables-mx` | PVM, red, contribución |
| 5 | Padrón de puntos con fecha de alta operativa y estatus | Operaciones | Puntos activos y cohortes |
| 6 | Criterio de materialidad aprobado | Dirección / auditoría | Filtro |

### 3.2 Complementarios

Tabla horizontal de `analisis-financiero-mx` · tarifario de comisiones por emisor y por punto · contratos con adquirente / procesador · bitácora comercial (altas/bajas de emisores, promociones) · partidas fiscales de `papel-trabajo-anual-isr` y `declaraciones-provisionales-mx`.

### 3.3 Preguntas mínimas si falta información

1. ¿Contra qué base comparamos (presupuesto, forecast vigente, mes anterior, año anterior)?
2. ¿Cuál es el umbral de materialidad (absoluto y %)?
3. ¿Qué segmentación usamos para la mezcla (emisor/servicio, canal o medio de pago)? **Solo una por análisis.**
4. ¿Cuál es el umbral de punto activo? [VALIDAR CON IVÁN: umbral, fecha de alta operativa y reglas de reactivación.]

Si falta un insumo esencial, dilo antes de concluir. Puedes avanzar con supuestos explícitos marcados como **SUPUESTO**, pero el entregable se rotula **BORRADOR**.

---

## 4. Procedimiento paso a paso

### Paso 0 — Validar fuentes (puerta de entrada)

1. Balanza = auxiliares = estados financieros, para real y base.
2. Ingresos por comisiones en contabilidad = Σ comisión propia de la base transaccional (diferencia tolerable documentada).
3. Principal de terceros fuera de ingresos; transacciones sin duplicados; canceladas y rechazadas excluidas.
4. Periodos comparables: mismo catálogo, reclasificaciones, extraordinarios y estacionalidad identificados.

Si algún control falla con diferencia material: **detén el análisis** y lista el pendiente con el área responsable.

### Paso 1 — Qué cambió (recibir el horizontal)

1. Toma la tabla horizontal de `analisis-financiero-mx` (o la mínima, si no existe).
2. Variación = Real − Base. % = Variación / Base, solo si Base ≠ 0. Explica bases negativas y cambios de signo.
3. Signo de presentación: **favorable (+)** si mejora la utilidad. En costos y gastos, un aumento es desfavorable.

Una variación matemática **no es** una causa de negocio.

### Paso 2 — Filtro de materialidad

Una línea es material si cumple **cualquiera**:
- |Δ$| ≥ umbral absoluto acordado, o
- |Δ$| ≥ X % de la base de la línea, o
- |Δ$| ≥ Y % de la variación total de utilidad operativa.

Las no materiales se agrupan en **"Otros"**. Documenta el umbral usado en la hoja de parámetros.

### Paso 3 — Ingreso: Precio-Volumen-Mezcla

Con segmentos mutuamente excluyentes (una sola segmentación):

Ingresos = Q × Σ(sᵢ × pᵢ); Q = transacciones totales; sᵢ = participación; pᵢ = comisión propia promedio del segmento.

- **Volumen** = (Q₁ − Q₀) × Σ(sᵢ₀ × pᵢ₀)
- **Mezcla** = Q₁ × Σ[(sᵢ₁ − sᵢ₀) × pᵢ₀]
- **Precio** = Σ[qᵢ₁ × (pᵢ₁ − pᵢ₀)]  (equivale a Q₁ × Σ[sᵢ₁ × (pᵢ₁ − pᵢ₀)])

**Control:** Volumen + Mezcla + Precio = Δ ingresos propios, sin residuo.

No sumes mezclas de dos segmentaciones que contienen las mismas transacciones (doble conteo). Documenta el orden secuencial (volumen → mezcla → precio).

### Paso 4 — Desagregar el volumen por red de puntos

Para variaciones **reales**, usa el **conteo real** de puntos activos (no la red registrada):

- **Efecto puntos activos** = (P₁ − P₀) × T₀ × p̄₀
- **Efecto productividad** = P₁ × (T₁ − T₀) × p̄₀

P = puntos activos; T = transacciones por punto activo; p̄₀ = comisión promedio base.
**Control:** puntos + productividad = efecto volumen del Paso 3. Estos efectos **desagregan** el volumen; nunca se suman otra vez.

**Cohortes** (puntos por mes de alta operativa): separa altas, bajas, reactivaciones y productividad por antigüedad. La fórmula "incorporados × retención" es para **proyectar** (`forecast-3-estados-mx`), no para explicar un real.

### Paso 5 — Contribución y costos directos

Contribución = comisión propia − comisión al punto − procesamiento − costo del adquirente (cuando aplique) − otros costos directos comprobados.

Para cada costo directo, separa:
- **Efecto volumen** = ΔQ × costo unitario base.
- **Efecto tarifa** = Q₁ × Δ costo unitario.
- **Efecto medio de pago** (solo adquirente) = Δ transacciones con tarjeta × costo unitario base, más su efecto tarifa.

Calcula la contribución total y por emisor, canal y servicio.

### Paso 6 — Causa raíz

Lleva cada variación material del driver al **evento de negocio**:

| Driver | Causas típicas |
|---|---|
| Puntos activos | Altas/bajas de comisionistas, reactivaciones, campañas de afiliación |
| Productividad | Maduración de cohortes, competencia local, fallas de servicio |
| Mezcla | Alta/baja de emisores, promociones de operadores, estacionalidad |
| Precio | Renegociación de comisiones, descuentos, cambios de tarifario |
| Costos directos | Renegociación con puntos, adquirente o procesador; cambio de medio de pago |

Reglas:
- **Concisión:** 3 o 4 causas principales + "Otros".
- **Consistencia:** misma etiqueta para la misma causa en todos los periodos.
- **Evidencia:** cada causa es **Confirmada** (dato + soporte), **Hipótesis** (dato sin soporte de negocio) o **Pendiente** (sin dato). Indica a qué área preguntar (Comercial, Operaciones, Tesorería, TI). Nunca presentes una hipótesis como hecho.
- **Cuadre:** Σ causas = variación de utilidad operativa.

### Paso 7 — Cascada operativa

Utilidad operativa base ± puntos activos ± productividad ± mezcla ± precio ± comisión a puntos ± procesamiento ± costo de medio de pago ± gastos operativos = **utilidad operativa real**.

Dos vistas: **por driver** (técnica, para contraloría) y **por causa raíz** (ejecutiva, para dirección). Ambas cuadran exactamente. Verde = favorable, rojo = desfavorable.

### Paso 8 — Puente fiscal (separado, solo presentación)

Nunca mezcles impuestos con el PVM ni con la cascada operativa.

1. Concilia utilidad operativa → utilidad antes de impuestos (resultado integral de financiamiento, otros ingresos y gastos).
2. Presenta el puente con cifras **tomadas** de `papel-trabajo-anual-isr`:

UAI ± no deducibles ± ajuste anual por inflación ± depreciación contable vs deducción fiscal + PTU devengada − PTU pagada en el ejercicio (art. 9 LISR) ± otras diferencias = utilidad fiscal − pérdidas fiscales aplicables = resultado fiscal → ISR corriente y tasa efectiva.

3. Distingue:
   - Gasto de ISR de periodos intermedios = tasa efectiva anual estimada (NIF B-9 / NIF D-4).
   - Pago provisional (art. 14 LISR, de `declaraciones-provisionales-mx`) = **anticipo**, no gasto; no entra a la cascada.
   - El coeficiente de utilidad no es driver operativo.
4. Alertas para el skill fiscal: límite de intereses netos (art. 28, fr. XXXII, LISR); si el margen real cae frente al del año del coeficiente, evaluar solicitud de disminución de pagos provisionales a partir del segundo semestre (art. 14 LISR).

### Paso 9 — Narrativa ejecutiva

- **Qué pasó (What):** indicador, periodo, variación y contra qué.
- **Qué significa (So What):** impacto en margen o liquidez, causa con su estatus de evidencia y riesgo.
- **Qué hacemos (Now What):** acción, área responsable propuesta, prioridad, información faltante y fecha de seguimiento.

Máximo 5 líneas por bloque. Sin jerga técnica en la versión para dirección.

---

## 5. Formato de salida

### 5.1 Respuesta en chat (siempre)

1. **Encabezado:** empresa · periodo · base · estatus (DEFINITIVO / BORRADOR).
2. **Resumen ejecutivo** (Qué pasó / Qué significa / Qué hacemos).
3. **Tabla de causas raíz:**

| Causa | Drivers | Importe | % de la variación | Evidencia | Área | Acción |
|---|---|---|---|---|---|---|

4. **Cascada** (por causa raíz) en tabla o gráfico.
5. **Detalle técnico:** PVM, red de puntos, contribución.
6. **Puente fiscal** (si se pidió o si el periodo es de cierre).
7. **Controles** (✔ / ✖) y **pendientes**.

### 5.2 Archivo (cuando se pida)

Usa el skill `xlsx`. Hojas:

| Hoja | Contenido mínimo |
|---|---|
| Fuentes y parámetros | Archivo, hoja, cuenta, periodo; umbral de materialidad; segmentación elegida |
| Histórico conciliado | Balanza vs auxiliares vs estados |
| Comparación horizontal | Recibida de `analisis-financiero-mx` (no recalculada) |
| Materialidad | Línea, Δ$, Δ%, ¿material?, criterio |
| PVM | Por segmento: q₀, q₁, s₀, s₁, p₀, p₁, volumen, mezcla, precio, control |
| Puntos y productividad | P₀, P₁, T₀, T₁, efectos, control vs volumen; cohortes |
| Contribución | Por costo: volumen, tarifa, medio de pago |
| Cascada operativa | Vista driver y vista causa raíz, ambas cuadradas |
| Puente fiscal | Cifras con referencia al skill fiscal de origen |
| Narrativa | What / So What / Now What |
| Validaciones y pendientes | Controles del §6, responsables, fechas |

Fórmulas visibles y reproducibles; datos originales sin modificar. Antes de sobrescribir un entregable previo, muestra qué cambia.

---

## 6. Controles obligatorios

| # | Control | Criterio |
|---|---|---|
| 1 | Fuentes conciliadas | Balanza = auxiliares = estados |
| 2 | Ingreso = comisión propia | Principal de terceros fuera de ingresos |
| 3 | Transacciones únicas | Sin duplicados, canceladas ni rechazadas |
| 4 | PVM cuadrado | Vol + Mez + Precio = Δ ingresos |
| 5 | Red sin doble conteo | Puntos + Productividad = Volumen |
| 6 | Contribución sobre costos propios | Sin costos de terceros |
| 7 | Cascada cuadrada | Base + Σ efectos = Real (ambas vistas) |
| 8 | Impuestos fuera del PVM | Puente fiscal separado; anticipos fuera de la cascada |
| 9 | IVA por flujo | No se usa IVA para explicar ingresos |
| 10 | Principal no tratado como exento | Fuera de la proporción art. 5, fr. V, LIVA |
| 11 | Evidencia | Cada causa con estatus |
| 12 | Frontera | Horizontal recibido, impuestos tomados de skills fiscales |

Si hay diferencias materiales sin explicar, **detén la conclusión** y lista los pendientes.

---

## 7. Ejemplo numérico completo (cifras ficticias, MXN sin IVA)

**Empresa:** Red Efectiva (ilustrativo) · **Periodo:** octubre · **Base:** presupuesto · **Segmentación de mezcla:** tipo de servicio · **Materialidad:** $300 o 5 % de la utilidad operativa base.

### 7.1 Datos

| | Presupuesto | Real |
|---|---|---|
| Puntos activos (P) | 100 | 110 |
| Transacciones por punto (T) | 80 | 75 |
| Transacciones totales (Q) | 8,000 | 8,250 |
| Servicios: q / comisión | 5,000 / $5.00 | 4,950 / $5.20 |
| Recargas: q / comisión | 3,000 / $2.00 | 3,300 / $1.90 |
| **Ingresos por comisiones** | **31,000** | **32,010** |
| Comisión al punto por tx | $1.50 → 12,000 | $1.55 → 12,787.50 |
| Procesamiento por tx | $0.20 → 1,600 | $0.20 → 1,650 |
| Tx pagadas con tarjeta × $1.00 | 800 → 800 | 1,240 → 1,240 |
| **Costos directos** | **14,400** | **15,677.50** |
| **Contribución** | **16,600** | **16,332.50** |
| Gastos operativos (incluye PTU devengada) | 10,000 | 10,400 |
| **Utilidad operativa** | **6,600** | **5,932.50** |

Variación de utilidad operativa: **−667.50** (−10.1 %).

### 7.2 Materialidad

| Línea | Δ$ | ¿Material? |
|---|---|---|
| Ingresos | +1,010.00 | Sí |
| Comisión al punto | −787.50 | Sí |
| Costo adquirente | −440.00 | Sí |
| Gastos operativos | −400.00 | Sí |
| Procesamiento | −50.00 | No → se explica dentro de la causa de red |

### 7.3 PVM

p̄₀ = 31,000 / 8,000 = $3.875. s₀ = 62.5 % / 37.5 %; s₁ = 60 % / 40 %.

| Efecto | Cálculo | Importe |
|---|---|---|
| Volumen | (8,250 − 8,000) × 3.875 | +968.75 |
| Mezcla | 8,250 × [(−0.025 × 5.00) + (0.025 × 2.00)] | −618.75 |
| Precio | 4,950 × 0.20 + 3,300 × (−0.10) | +660.00 |
| **Total** | | **+1,010.00** ✔ |

### 7.4 Red de puntos (desagrega el volumen)

| Efecto | Cálculo | Importe |
|---|---|---|
| Puntos activos | (110 − 100) × 80 × 3.875 | +3,100.00 |
| Productividad | 110 × (75 − 80) × 3.875 | −2,131.25 |
| **Total = Volumen** | | **+968.75** ✔ |

### 7.5 Costos directos

| Costo | Volumen | Tarifa / medio de pago | Total |
|---|---|---|---|
| Comisión al punto | 250 × 1.50 = −375.00 | 8,250 × 0.05 = −412.50 | −787.50 |
| Procesamiento | 250 × 0.20 = −50.00 | — | −50.00 |
| Costo adquirente | — | (1,240 − 800) × 1.00 = −440.00 | −440.00 |
| **Total** | | | **−1,277.50** |

Contribución: +1,010.00 − 1,277.50 = **−267.50** ✔ (16,600 → 16,332.50).

### 7.6 Cascada por driver

| Concepto | Importe | Acumulado |
|---|---|---|
| Utilidad operativa presupuesto | | 6,600.00 |
| Puntos activos | +3,100.00 | 9,700.00 |
| Productividad | −2,131.25 | 7,568.75 |
| Mezcla | −618.75 | 6,950.00 |
| Precio | +660.00 | 7,610.00 |
| Comisión al punto | −787.50 | 6,822.50 |
| Procesamiento | −50.00 | 6,772.50 |
| Costo de medio de pago | −440.00 | 6,332.50 |
| Gastos operativos | −400.00 | 5,932.50 |
| **Utilidad operativa real** | | **5,932.50** ✔ |

### 7.7 Causa raíz (vista ejecutiva)

| Causa | Drivers | Importe | Evidencia | Área |
|---|---|---|---|---|
| Expansión de red con cohortes nuevas en maduración | Puntos +3,100; productividad −2,131.25; comisión punto vol. −375; procesamiento −50; nómina comercial −300 | **+243.75** | Altas: Confirmada · Productividad: Hipótesis | Operaciones |
| Cambio de mezcla hacia recargas | Mezcla −618.75 | **−618.75** | Dato confirmado; causa (promoción del operador): Hipótesis | Comercial |
| Renegociación de comisiones (emisores y puntos) | Precio +660; tarifa punto −412.50 | **+247.50** | Confirmada (tarifario) | Comercial |
| Mayor pago con tarjeta | Adquirente −440 | **−440.00** | Pendiente | Tesorería / TI |
| Otros (tecnología) | Gastos −100 | **−100.00** | Confirmada | Administración |
| **Total** | | **−667.50** ✔ | | |

### 7.8 Puente fiscal (cifras tomadas de `papel-trabajo-anual-isr`, ilustrativas)

| Concepto | Importe |
|---|---|
| Utilidad operativa real | 5,932.50 |
| + Intereses ganados − intereses pagados | +67.50 |
| **Utilidad antes de ISR** | **6,000.00** |
| + No deducibles | +400.00 |
| − Ajuste anual por inflación deducible | −150.00 |
| + Depreciación contable mayor que fiscal | +250.00 |
| + PTU devengada (contable) | +500.00 |
| − PTU pagada en el ejercicio (art. 9 LISR) | −450.00 |
| **Utilidad fiscal** | **6,550.00** |
| − Pérdidas fiscales aplicables | −1,050.00 |
| **Resultado fiscal** | **5,500.00** |
| ISR corriente 30 % | 1,650.00 |
| Tasa efectiva corriente (1,650 / 6,000) | 27.5 % |

El pago provisional del mes (de `declaraciones-provisionales-mx`) se registra como anticipo y **no** aparece en la cascada.

### 7.9 Narrativa

**Qué pasó:** en octubre la utilidad operativa fue $5,932.50, $667.50 (−10.1 %) por debajo del presupuesto, aun con ingresos +$1,010.
**Qué significa:** la red creció 10 % pero los puntos nuevos aún no alcanzan la productividad esperada; la mezcla se movió hacia recargas (menor comisión) y subió el pago con tarjeta, que encarece el costo de medio de pago. Solo la renegociación de comisiones está confirmada como favorable; productividad y mezcla son hipótesis.
**Qué hacemos:** (1) Operaciones: curva de productividad por cohorte jul–sep, antes del día 10. (2) Comercial: confirmar promoción de recargas y su vigencia. (3) Tesorería/TI: explicar el aumento de pago con tarjeta y evaluar recargo o tope. Seguimiento en el cierre de noviembre.

### 7.10 Controles

PVM ✔ · Red = volumen ✔ · Contribución ✔ · Cascada (ambas vistas) ✔ · Impuestos fuera del PVM ✔ · Evidencia asignada ✔ · Pendiente: soporte del costo adquirente.

---

## 8. Procedencia de la metodología

Clasifica cada componente: AUTOR-CONFIRMADO, TRANSCRIPCIÓN-TERCERO, DESARROLLO-PROPIO, NORMATIVA-VERIFICADA o PENDIENTE-VALIDACIÓN.

- Detectar qué cambió comparando contra periodo, presupuesto, año anterior y referencia: Josh Aharonoff.
- Filtrar lo material, llevarlo a causa de negocio y presentarlo en cascada por causa raíz: Soufyan Hamid.
- Qué pasó / Qué significa / Qué hacemos: Nicolas Boucher.
- Cohortes y retención: Kenji Explains.
- **Desarrollo propio:** fórmulas PVM, descomposición de red y de costos, puente fiscal, adaptación a Paynau, controles y ejemplo.

No atribuyas a los autores fórmulas, columnas ni pantallas de Excel. Toda cita de ley se verifica contra la norma vigente del ejercicio; nunca se acepta un artículo solo porque lo citó una IA.
