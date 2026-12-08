# -*- coding: utf-8 -*-
"""
GENERADOR DE DATOS SIMULADOS - DISTRIBUIDORA DE PERNERIA (Lima, Peru)

Genera 24 meses de datos (dic-2024 a nov-2026) para un proyecto de portafolio
con SQL Server + Power BI. Los datos son SIMULADOS (aclaralo en tu portafolio),
pero reproducen patrones reales del rubro:

  * Segmentos: Industrial, Revendedor, Ferreteria, Cliente final
  * Revendedores: venden mucho pero con margen bajo (piso ~10 %)
  * Ferreterias y cliente final: buen margen, poco volumen
  * Clavos de cemento: dejan de rotar -> sobrestock -> remate
  * Arandelas galvanizadas: reposicion lenta (~14 dias) -> quiebres de stock
  * Varillas B7: cae la demanda -> sobrestock
  * Pedidos despues de las 3 pm se atienden al dia siguiente
  * Demora de atencion creciente (rotacion/falta de personal de almacen)
  * Clientes que se van por PRECIO, por DEMORA o por BAJA DEMANDA

Uso:     python generar_datos_distribuidora.py
Requiere: pip install pandas numpy
Salida:  carpeta "datos_distribuidora/" con 6 archivos CSV
"""
import os
from collections import defaultdict
from datetime import date, timedelta

import numpy as np
import pandas as pd

# =====================================================================
# PARAMETROS (puedes cambiarlos)
# =====================================================================
SEED = 42
FECHA_INI = date(2024, 12, 1)
FECHA_FIN = date(2026, 11, 30)
N_MESES = 24
CARPETA_SALIDA = "datos_distribuidora"
FECHA_REMATE = date(2026, 3, 14)       # remate de clavos de cemento
PISO_MARGEN_REVENDEDOR = 0.10          # el revendedor casi nunca baja de 10 %
ESTACIONALIDAD = {1: .85, 2: .85, 3: .95, 4: 1.0, 5: 1.0, 6: 1.0,
                  7: .95, 8: 1.0, 9: 1.05, 10: 1.05, 11: 1.1, 12: .95}

rng = np.random.default_rng(SEED)


def mes_info(idx):
    """idx 0 = mes de FECHA_INI. Devuelve (anio, mes)."""
    y = FECHA_INI.year + (FECHA_INI.month - 1 + idx) // 12
    m = (FECHA_INI.month - 1 + idx) % 12 + 1
    return y, m


def idx_mes(d):
    return (d.year - FECHA_INI.year) * 12 + d.month - FECHA_INI.month


# =====================================================================
# 1. PRODUCTOS (100)
# =====================================================================
M_PERNO = ["1/4 x 1", "5/16 x 1-1/2", "3/8 x 2", "1/2 x 2", "1/2 x 3", "5/8 x 3", "3/4 x 4"]
M_DIAM = ["1/4", "5/16", "3/8", "1/2", "5/8", "3/4", "1"]
M_VARILLA = ["1/4 x 1m", "3/8 x 1m", "1/2 x 1m", "5/8 x 1m", "3/4 x 1m"]
M_ANCLAJE = ["1/4 x 2-1/4", "3/8 x 3", "1/2 x 3-3/4", "5/8 x 4-1/2", "3/4 x 5-1/2"]
M_AUTOPERF = ["#8 x 1/2", "#8 x 3/4", "#10 x 1", "#12 x 1", "#12 x 1-1/2", "#14 x 2"]
M_DRYWALL = ["6 x 1", "6 x 1-1/4", "6 x 1-5/8", "6 x 2", "8 x 2-1/2"]
M_CLAVO_C = ["1", "1-1/2", "2", "2-1/2", "3"]
M_CLAVO_A = ["1-1/2", "2", "2-1/2", "3"]
M_TARUGO = ["6mm", "8mm", "10mm", "12mm"]

# (familia, categoria, medidas, costo_base_S/, galvanizado, pesos por segmento)
# pesos = (Revendedor, Industrial, Ferreteria, Cliente final) -> que tanto compra cada segmento
FAMILIAS = [
    ("Perno hex G5 negro", "Pernos", M_PERNO, 0.40, False, (3, 1, 2, 1)),
    ("Perno hex G8 negro", "Pernos", M_PERNO, 0.80, False, (1, 3, 1, .3)),
    ("Perno hex galvanizado", "Pernos", M_PERNO, 0.65, True, (1.5, 2, 1.5, .7)),
    ("Perno coche", "Pernos", M_PERNO[:5], 0.55, False, (1, .5, 1, .5)),
    ("Tuerca hex", "Tuercas", M_DIAM, 0.12, False, (3, 1, 2, 1)),
    ("Tuerca hex galvanizada", "Tuercas", M_DIAM[:5], 0.18, True, (1.5, 1.5, 1.5, .5)),
    ("Arandela plana negra", "Arandelas", M_DIAM[:6], 0.05, False, (3, 1, 2, 1)),
    ("Arandela de presion", "Arandelas", M_DIAM[:6], 0.06, False, (2, 1, 1.5, .7)),
    ("Arandela plana galvanizada", "Arandelas", M_DIAM[:6], 0.08, True, (2, 2, 1.5, .4)),
    ("Varilla roscada A307", "Varillas", M_VARILLA, 4.0, False, (1.5, 3, 1, .2)),
    ("Varilla roscada B7", "Varillas", M_VARILLA, 9.0, False, (1, 4, .6, .1)),
    ("Anclaje expansivo", "Anclajes", M_ANCLAJE, 1.2, False, (1, 3, 1.5, .7)),
    ("Tornillo autoperforante", "Tornillos", M_AUTOPERF, 0.04, False, (1, 1, 2, 3)),
    ("Tornillo drywall", "Tornillos", M_DRYWALL, 0.02, False, (.5, .5, 2, 3)),
    ("Clavo de cemento", "Clavos", M_CLAVO_C, 3.2, False, (1, .5, 2, 2)),
    ("Clavo de acero", "Clavos", M_CLAVO_A, 3.0, False, (.5, .3, 1.5, 2)),
    ("Perno hex inox 304", "Pernos", M_PERNO[:5], 2.0, False, (.3, 2, .5, .3)),
    ("Tarugo", "Fijaciones", M_TARUGO, 0.03, False, (.5, .5, 2, 3)),
]
IMPORTADOS = ("G8", "inox", "B7", "Anclaje")

productos = []
n = 0
for fam, cat, medidas, costo_base, galv, pesos in FAMILIAS:
    for j, med in enumerate(medidas):
        n += 1
        costo = round(costo_base * (1 + 0.55 * j), 3)
        margen_lista = rng.uniform(0.35, 0.60)
        lead = int(rng.integers(7, 11)) if any(k in fam for k in IMPORTADOS) else int(rng.integers(3, 8))
        es_arandela_galv = (fam == "Arandela plana galvanizada")
        if es_arandela_galv:
            lead = 14   # hay que armar de 1 en 1 y mandar a galvanizar
        productos.append(dict(
            producto_id=n, sku=f"PRN-{n:03d}", nombre=f"{fam} {med}", familia=fam,
            categoria=cat, medida=med,
            unidad="kg" if cat == "Clavos" else "unidad",
            costo_unitario=costo, precio_lista=round(costo * (1 + margen_lista), 3),
            lead_time_dias=lead, es_galvanizado=int(galv),
            _pesos=pesos, _popularidad=float(rng.lognormal(0, 0.6)),
            _clavo_cemento=(fam == "Clavo de cemento"), _b7=(fam == "Varilla roscada B7"),
            _arandela_galv=es_arandela_galv,
        ))
prod = pd.DataFrame(productos)
N_PROD = len(prod)
assert N_PROD == 100

SEGS = ["Revendedor", "Industrial", "Ferretería", "Cliente final"]
SEG_I = {s: i for i, s in enumerate(SEGS)}
base_w = {s: np.array([p["_pesos"][SEG_I[s]] * p["_popularidad"] for p in productos]) for s in SEGS}
IDX_CLAVO_C = np.where(prod["_clavo_cemento"])[0]
IDX_B7 = np.where(prod["_b7"])[0]


def prob_productos(seg, idx):
    w = base_w[seg].copy()
    if idx >= 6:
        w[IDX_CLAVO_C] *= 0.04    # clavos de cemento casi dejan de venderse
    if idx >= 12:
        w[IDX_B7] *= 0.5          # algunos clientes dejan de comprar varilla B7
    return w / w.sum()


PROBS = {(s, i): prob_productos(s, i) for s in SEGS for i in range(N_MESES)}

# =====================================================================
# 2. VENDEDORES Y CLIENTES (80 = 50 activos + 30 regulares)
# =====================================================================
vendedores = pd.DataFrame({"vendedor_id": [1, 2, 3, 4, 5],
                           "nombre_vendedor": [f"Vendedor {c}" for c in "ABCDE"]})

PLAN = [("Industrial", "Activo", 3), ("Industrial", "Regular", 7),
        ("Revendedor", "Activo", 12),
        ("Ferretería", "Activo", 28), ("Ferretería", "Regular", 8),
        ("Cliente final", "Activo", 7), ("Cliente final", "Regular", 15)]
DISTRITOS = ["Lima Cercado", "Ate", "San Juan de Lurigancho", "Callao", "Los Olivos", "Comas",
             "Villa El Salvador", "Independencia", "San Martin de Porres", "Surquillo"]

clientes, contador = [], defaultdict(int)
for seg, frec, cant in PLAN:
    for _ in range(cant):
        contador[seg] += 1
        cid = len(clientes) + 1
        c = dict(cliente_id=f"C{cid:03d}", nombre_cliente=f"{seg} {contador[seg]:02d}",
                 segmento=seg, canal="B2C" if seg == "Cliente final" else "B2B",
                 frecuencia=frec, distrito=str(rng.choice(DISTRITOS)),
                 vendedor_id=int(rng.integers(1, 6)),
                 fecha_alta=FECHA_INI, fecha_baja=None, motivo_baja_registrado=None,
                 _factor=float(rng.lognormal(0, 0.6 if seg == "Industrial" else 0.4)),
                 _desc_base=0.0, _pide_extra=False, _baja_idx=None, _motivo=None)
        if seg == "Revendedor":
            c["_desc_base"] = float(rng.uniform(0.17, 0.25))
            c["_pide_extra"] = bool(rng.random() < 0.5)
        elif seg == "Ferretería" and rng.random() < 0.20:       # la mayoria tiene precio fijo
            c["_desc_base"] = float(rng.uniform(0.03, 0.06))
        clientes.append(c)

# Clientes que se van (algunos en los ultimos 3 meses: idx 21, 22, 23)
BAJAS = [("Revendedor", "Precio", [9, 14, 19, 22]),
         ("Ferretería", "Demora de atención", [11, 16, 21, 23, 20]),
         ("Industrial", "Baja demanda / falta de proyectos", [18, 22]),
         ("Cliente final", "Demora de atención", [13])]
con_baja = []
for seg, motivo, meses in BAJAS:
    pool = [c for c in clientes if c["segmento"] == seg and c["frecuencia"] == "Activo"]
    elegidos = rng.choice(len(pool), size=len(meses), replace=False)
    for k, m in zip(elegidos, meses):
        c = pool[k]
        c["_baja_idx"], c["_motivo"] = m, motivo
        y, mm = mes_info(m)
        c["fecha_baja"] = date(y, mm, 20)
        con_baja.append(c)
for k in rng.choice(len(con_baja), size=3, replace=False):     # 3 bajas sin motivo registrado
    con_baja[k]["motivo_baja_registrado"] = "Sin registrar"
for c in con_baja:
    if c["motivo_baja_registrado"] is None:
        c["motivo_baja_registrado"] = c["_motivo"]

# Clientes nuevos a mitad de periodo
sin_baja = [c for c in clientes if c["_baja_idx"] is None and c["segmento"] != "Cliente final"]
for k in rng.choice(len(sin_baja), size=8, replace=False):
    y, mm = mes_info(int(rng.integers(3, 19)))
    sin_baja[k]["fecha_alta"] = date(y, mm, 1)

# =====================================================================
# 3. PEDIDOS Y LINEAS DE VENTA
# =====================================================================
LAMBDA = {("Industrial", "Activo"): 1.2, ("Industrial", "Regular"): 0.3,
          ("Revendedor", "Activo"): 4.0, ("Ferretería", "Activo"): 2.5,
          ("Ferretería", "Regular"): 0.6, ("Cliente final", "Activo"): 1.5,
          ("Cliente final", "Regular"): 0.4}
LINEAS_PROM = {"Industrial": 5, "Revendedor": 4, "Ferretería": 4, "Cliente final": 2.5}
MONTO_LINEA = {"Industrial": (np.log(2500), 0.9), "Revendedor": (np.log(1500), 0.8),
               "Ferretería": (np.log(320), 0.8), "Cliente final": (np.log(60), 0.7)}
# Baja de demanda de los ultimos meses (falta de proyectos, fenomeno de El Nino)
OBJ_TENDENCIA = {"Industrial": 0.55, "Revendedor": 0.90, "Ferretería": 0.88, "Cliente final": 1.0}
MULT_PREBAJA = {"Precio": 0.6, "Baja demanda / falta de proyectos": 0.6, "Demora de atención": 0.85}


def tendencia(seg, idx):
    ramp = min(1.0, max(0.0, (idx - 14) / 4))
    return 1 - ramp * (1 - OBJ_TENDENCIA[seg])


def redondea_cantidad(q):
    q = max(1, int(round(q)))
    if q >= 1000:
        return int(round(q, -2))
    if q >= 100:
        return int(round(q, -1))
    return q


def dias_laborables(y, m):
    d, out = date(y, m, 1), []
    while d.month == m:
        if d.weekday() != 6:          # lunes a sabado
            out.append(d)
        d += timedelta(days=1)
    return out


def precio_venta(seg, c, p, cantidad, pre_precio):
    lista, costo = p["precio_lista"], p["costo_unitario"]
    if seg == "Cliente final":
        return lista
    if seg == "Ferretería":
        return round(lista * (1 - c["_desc_base"]), 3)
    if seg == "Industrial":
        monto = cantidad * lista
        desc = 0.12 if monto > 6000 else 0.08 if monto > 3000 else 0.05 if monto > 1500 else 0.0
        return round(lista * (1 - desc), 3)
    desc = c["_desc_base"]                                   # Revendedor
    if c["_pide_extra"]:
        desc += 0.045
    if pre_precio:
        desc += 0.05
    return round(max(lista * (1 - desc), costo * (1 + PISO_MARGEN_REVENDEDOR)), 3)


pedidos, lineas = {}, []
n_ped = 0
for idx in range(N_MESES):
    y, m = mes_info(idx)
    dias_mes = dias_laborables(y, m)
    for c in clientes:
        seg = c["segmento"]
        validos = [d for d in dias_mes if c["fecha_alta"] <= d and (c["fecha_baja"] is None or d < c["fecha_baja"])]
        if not validos:
            continue
        pre = c["_baja_idx"] is not None and c["_baja_idx"] - 4 <= idx < c["_baja_idx"]
        lam = LAMBDA[(seg, c["frecuencia"])] * c["_factor"] * ESTACIONALIDAD[m] * tendencia(seg, idx)
        if pre:
            lam *= MULT_PREBAJA[c["_motivo"]]
        for _ in range(int(rng.poisson(lam))):
            n_ped += 1
            pid = f"PED{n_ped:06d}"
            fecha = validos[int(rng.integers(0, len(validos)))]
            hora = int(rng.choice(range(8, 19), p=np.array([.08, .12, .13, .12, .10, .09, .09, .09, .07, .06, .05]) / 1.0))
            pedidos[pid] = dict(fecha=fecha, hora=hora, cliente_id=c["cliente_id"], seg=seg,
                                vendedor_id=c["vendedor_id"], pre_demora=bool(pre and c["_motivo"] == "Demora de atención"))
            n_lin = 1 + int(rng.poisson(LINEAS_PROM[seg] - 1))
            n_lin = min(n_lin, 12)
            elegidos = rng.choice(N_PROD, size=n_lin, replace=False, p=PROBS[(seg, idx)])
            for pi in elegidos:
                p = productos[pi]
                mu, sg = MONTO_LINEA[seg]
                cant = redondea_cantidad(rng.lognormal(mu, sg) / p["precio_lista"])
                pv = precio_venta(seg, c, p, cant, pre and c["_motivo"] == "Precio")
                lineas.append(dict(pedido_id=pid, fecha=fecha, pi=int(pi), cantidad=cant,
                                   precio_lista=p["precio_lista"], precio_venta=pv,
                                   es_remate=0, quiebre=0))

# =====================================================================
# 4. SIMULACION DIARIA DE INVENTARIO
#    (stock, reposicion con lead time, quiebres, remate de clavos)
# =====================================================================
dem = np.zeros(N_PROD)
for ln in lineas:
    if (ln["fecha"] - FECHA_INI).days < 180:
        dem[ln["pi"]] += ln["cantidad"]
dem = np.maximum(dem / 180.0, 0.3)                      # demanda diaria base

lead = prod["lead_time_dias"].to_numpy()
arand = prod["_arandela_galv"].to_numpy()
rop = np.where(arand, dem * lead * 0.7, dem * (lead + 15))  # arandela galv: punto de pedido insuficiente
cant_pedido = np.maximum(np.where(arand, dem * 25, dem * 60), 10).round()
stock = (dem * 75).round()
stock[IDX_CLAVO_C] = (dem[IDX_CLAVO_C] * 320).round()      # clavos: se compro de mas
en_camino = np.zeros(N_PROD)
llegadas = defaultdict(list)

por_fecha = defaultdict(list)
for ln in lineas:
    por_fecha[ln["fecha"]].append(ln)

snap = []
compras_m = np.zeros(N_PROD); ventas_m = np.zeros(N_PROD)
falt_m = np.zeros(N_PROD); qdias_m = np.zeros(N_PROD)
d = FECHA_INI
while d <= FECHA_FIN:
    for pi, q in llegadas.pop(d, []):
        stock[pi] += q; en_camino[pi] -= q; compras_m[pi] += q

    if d == FECHA_REMATE:                                   # remate de clavos de cemento
        cand = [c for c in clientes if c["segmento"] in ("Revendedor", "Ferretería")
                and c["fecha_alta"] <= d and (c["fecha_baja"] is None or c["fecha_baja"] > d)]
        elegidos = [cand[k] for k in rng.choice(len(cand), size=4, replace=False)]
        for c in elegidos:
            n_ped += 1
            pid = f"PED{n_ped:06d}"
            pedidos[pid] = dict(fecha=d, hora=10, cliente_id=c["cliente_id"], seg=c["segmento"],
                                vendedor_id=c["vendedor_id"], pre_demora=False)
            for pi in IDX_CLAVO_C:
                q = int(stock[pi] // 4)
                if q > 0:
                    por_fecha[d].append(dict(pedido_id=pid, fecha=d, pi=int(pi), cantidad=q,
                                             precio_lista=productos[pi]["precio_lista"],
                                             precio_venta=round(productos[pi]["costo_unitario"] * 0.88, 3),
                                             es_remate=1, quiebre=0))
                    lineas.append(por_fecha[d][-1])

    for ln in por_fecha.get(d, []):
        pi, q = ln["pi"], ln["cantidad"]
        faltante = max(0.0, q - stock[pi])
        ln["quiebre"] = int(faltante > 0)
        stock[pi] = max(0.0, stock[pi] - q)
        ventas_m[pi] += q; falt_m[pi] += faltante

    for pi in range(N_PROD):                                # reposicion
        if pi in IDX_CLAVO_C and idx_mes(d) >= 6:
            continue                                        # clavos de cemento: ya no se reponen
        if stock[pi] + en_camino[pi] <= rop[pi]:
            llegada = d + timedelta(days=int(lead[pi]) + int(rng.integers(0, 4)))
            llegadas[llegada].append((pi, cant_pedido[pi]))
            en_camino[pi] += cant_pedido[pi]

    qdias_m += (stock == 0)
    if (d + timedelta(days=1)).day == 1:                    # fin de mes -> foto del inventario
        for pi in range(N_PROD):
            snap.append(dict(anio=d.year, mes=d.month, fecha_cierre=d, producto_id=pi + 1,
                             stock_final=int(stock[pi]), compras_unidades=int(compras_m[pi]),
                             ventas_unidades=int(ventas_m[pi]), unidades_no_atendidas=int(falt_m[pi]),
                             dias_quiebre=int(qdias_m[pi]),
                             valor_stock=round(stock[pi] * productos[pi]["costo_unitario"], 2)))
        compras_m[:] = 0; ventas_m[:] = 0; falt_m[:] = 0; qdias_m[:] = 0
    d += timedelta(days=1)

# =====================================================================
# 5. TIEMPOS DE ATENCION (por pedido)
# =====================================================================
quiebre_por_pedido = defaultdict(int)
for ln in lineas:
    if ln["quiebre"]:
        quiebre_por_pedido[ln["pedido_id"]] = max(quiebre_por_pedido[ln["pedido_id"]],
                                                   int(lead[ln["pi"]]))

atencion = {}
for pid, o in pedidos.items():
    seg = o["seg"]
    if seg == "Cliente final":
        dias = int(rng.choice([0, 0, 0, 1]))
    else:
        base = {"Industrial": int(rng.integers(2, 5)), "Revendedor": int(rng.integers(1, 4)),
                "Ferretería": int(rng.integers(4, 9))}[seg]
        dias = int(round(base * (1 + 0.02 * idx_mes(o["fecha"]))))   # almacen cada vez mas presionado
        if o["hora"] >= 15:
            dias += 1                                                # despues de las 3 pm -> dia siguiente
    if o["pre_demora"]:
        dias = int(round(dias * 1.8)) + int(rng.integers(0, 4))
    if quiebre_por_pedido[pid]:
        dias += quiebre_por_pedido[pid] // 2 + int(rng.integers(0, 4))   # espera reposicion
    desp = np.busday_offset(np.datetime64(o["fecha"].isoformat()), dias, roll="forward", weekmask="1111110")
    desp = pd.Timestamp(desp).date()
    atencion[pid] = (desp, (desp - o["fecha"]).days)

# =====================================================================
# 6. TABLAS FINALES
# =====================================================================
filas = []
for ln in sorted(lineas, key=lambda x: (x["fecha"], x["pedido_id"])):
    o, p = pedidos[ln["pedido_id"]], productos[ln["pi"]]
    venta = round(ln["cantidad"] * ln["precio_venta"], 2)
    costo = round(ln["cantidad"] * p["costo_unitario"], 2)
    filas.append(dict(
        pedido_id=ln["pedido_id"], fecha_pedido=ln["fecha"], hora_pedido=o["hora"],
        fecha_despacho=atencion[ln["pedido_id"]][0], dias_atencion=atencion[ln["pedido_id"]][1],
        pedido_post_3pm=int(o["hora"] >= 15), cliente_id=o["cliente_id"],
        producto_id=p["producto_id"], vendedor_id=o["vendedor_id"], cantidad=ln["cantidad"],
        precio_lista=ln["precio_lista"], precio_venta_unit=ln["precio_venta"],
        descuento_pct=round(1 - ln["precio_venta"] / ln["precio_lista"], 4),
        costo_unit=p["costo_unitario"], venta_neta=venta, costo_total=costo,
        margen=round(venta - costo, 2), es_remate=ln["es_remate"], quiebre_stock=ln["quiebre"]))
fact_ventas = pd.DataFrame(filas)
fact_ventas.insert(0, "id_linea", range(1, len(fact_ventas) + 1))

dim_cliente = pd.DataFrame([{k: v for k, v in c.items() if not k.startswith("_")} for c in clientes])
dim_producto = prod[["producto_id", "sku", "nombre", "familia", "categoria", "medida", "unidad",
                     "costo_unitario", "precio_lista", "lead_time_dias", "es_galvanizado"]].copy()
dim_producto["stock_minimo_ref"] = rop.round().astype(int)

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "setiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
fechas = pd.date_range(FECHA_INI, FECHA_FIN + timedelta(days=60), freq="D")
dim_fecha = pd.DataFrame({"fecha": fechas.date, "anio": fechas.year, "mes": fechas.month,
                          "nombre_mes": [MESES[m - 1] for m in fechas.month],
                          "trimestre": fechas.quarter, "dia_semana": [DIAS[w] for w in fechas.weekday],
                          "es_laborable": (fechas.weekday != 6).astype(int)})
fact_inv = pd.DataFrame(snap)

os.makedirs(CARPETA_SALIDA, exist_ok=True)
tablas = {"dim_vendedor": vendedores, "dim_cliente": dim_cliente, "dim_producto": dim_producto,
          "dim_fecha": dim_fecha, "fact_ventas": fact_ventas, "fact_inventario_mensual": fact_inv}
for nombre, df in tablas.items():
    df.to_csv(os.path.join(CARPETA_SALIDA, f"{nombre}.csv"), index=False,
              encoding="utf-8", lineterminator="\r\n")
    print(f"{nombre:26s} {len(df):>7,} filas")

# =====================================================================
# 7. RESUMEN RAPIDO PARA VERIFICAR QUE LA HISTORIA SE VE EN LOS DATOS
# =====================================================================
fv = fact_ventas.merge(dim_cliente[["cliente_id", "segmento"]], on="cliente_id")
fv = fv[fv["es_remate"] == 0]
r = fv.groupby("segmento").agg(venta=("venta_neta", "sum"), margen=("margen", "sum"),
                               dias_atencion=("dias_atencion", "mean"))
r["margen_pct"] = (r["margen"] / r["venta"] * 100).round(1)
r["pct_venta"] = (r["venta"] / r["venta"].sum() * 100).round(1)
r["pct_margen"] = (r["margen"] / r["margen"].sum() * 100).round(1)
print("\n--- Por segmento ---\n", r.round(1).to_string())
