/* =====================================================================
   VISTAS DE ANALISIS - Distribuidora de perneria (datos simulados)
   Ejecutar despues de cargar_sql_server.sql
   Cada vista responde una pregunta de negocio y alimenta una pagina de Power BI.
   ===================================================================== */
USE DistribuidoraPerneria;
GO

/* ---------------------------------------------------------------------
   P1. Quienes generan el 80 % del margen y quienes venden mucho pero
       dejan poca ganancia?  (Pareto / clasificacion ABC con ventanas)
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_pareto_clientes AS
WITH base AS (
    SELECT c.cliente_id, c.nombre_cliente, c.segmento,
           SUM(v.venta_neta) AS venta,
           SUM(v.margen)     AS margen
    FROM fact_ventas v
    JOIN dim_cliente c ON c.cliente_id = v.cliente_id
    WHERE v.es_remate = 0                      -- el remate distorsiona el analisis normal
    GROUP BY c.cliente_id, c.nombre_cliente, c.segmento
),
calc AS (
    SELECT *,
           100.0 * margen / NULLIF(venta, 0)                          AS margen_pct,
           SUM(margen) OVER (ORDER BY margen DESC
                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS margen_acum,
           SUM(margen) OVER ()                                        AS margen_total,
           RANK() OVER (ORDER BY margen DESC)                         AS ranking_margen,
           RANK() OVER (ORDER BY venta  DESC)                         AS ranking_venta
    FROM base
)
SELECT cliente_id, nombre_cliente, segmento,
       ROUND(venta, 2)  AS venta,
       ROUND(margen, 2) AS margen,
       ROUND(margen_pct, 1) AS margen_pct,
       ranking_venta, ranking_margen,
       ROUND(100.0 * margen_acum / margen_total, 1) AS pct_margen_acumulado,
       CASE WHEN margen_acum - margen < 0.80 * margen_total THEN 'A'   -- primeros clientes hasta 80 %
            WHEN margen_acum - margen < 0.95 * margen_total THEN 'B'
            ELSE 'C' END AS clase_abc,
       CASE WHEN ranking_venta <= 15 AND margen_pct < 20
            THEN 'Vende mucho, gana poco' ELSE '' END AS alerta
FROM calc;
GO

/* ---------------------------------------------------------------------
   P2. Que productos estan parados / en sobrestock y cuales en riesgo de quiebre?
       Una fila por producto y mes (para ver la evolucion en Power BI).
       Venta diaria = promedio de los ultimos 3 meses (en los 2 primeros meses
       usa los meses disponibles, ver nota).
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_cobertura_inventario AS
WITH mov AS (
    SELECT i.*,
           SUM(i.ventas_unidades) OVER (PARTITION BY i.producto_id ORDER BY i.fecha_cierre
                                        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) / 90.0 AS venta_diaria_3m
    FROM fact_inventario_mensual i
),
cob AS (
    SELECT m.*, p.nombre, p.familia, p.lead_time_dias,
           m.stock_final / NULLIF(m.venta_diaria_3m, 0) AS dias_cobertura
    FROM mov m
    JOIN dim_producto p ON p.producto_id = m.producto_id
)
SELECT fecha_cierre, anio, mes, producto_id, nombre, familia, lead_time_dias,
       stock_final, valor_stock, dias_quiebre, unidades_no_atendidas,
       ROUND(venta_diaria_3m, 2) AS venta_diaria_3m,
       ROUND(dias_cobertura, 0)  AS dias_cobertura,
       CASE WHEN venta_diaria_3m = 0 AND stock_final > 0 THEN 'Stock parado'
            WHEN dias_cobertura > 120                    THEN 'Sobrestock'
            WHEN dias_cobertura < lead_time_dias         THEN 'Riesgo de quiebre'
            ELSE 'Normal' END AS estado
FROM cob;
GO

/* ---------------------------------------------------------------------
   P3. Que clientes dejaron de comprar?
       Compara los dias sin comprar contra el ritmo normal de cada cliente
       (un cliente que compra cada 7 dias y lleva 40 sin comprar es una alerta;
        uno que compra cada 90 dias, no).
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_clientes_inactivos AS
WITH dias_compra AS (
    SELECT DISTINCT cliente_id, fecha_pedido
    FROM fact_ventas
    WHERE es_remate = 0
),
huecos AS (
    SELECT cliente_id, fecha_pedido,
           DATEDIFF(DAY, LAG(fecha_pedido) OVER (PARTITION BY cliente_id ORDER BY fecha_pedido),
                    fecha_pedido) AS dias_entre_compras
    FROM dias_compra
),
resumen AS (
    SELECT cliente_id,
           MAX(fecha_pedido)               AS ultima_compra,
           COUNT(*)                        AS dias_con_compra,
           AVG(dias_entre_compras * 1.0)   AS intervalo_medio
    FROM huecos
    GROUP BY cliente_id
),
atencion AS (
    SELECT cliente_id, AVG(da * 1.0) AS dias_atencion_prom
    FROM (SELECT cliente_id, pedido_id, MAX(dias_atencion) AS da
          FROM fact_ventas WHERE es_remate = 0 GROUP BY cliente_id, pedido_id) x
    GROUP BY cliente_id
),
margen AS (
    SELECT cliente_id, SUM(margen) AS margen_total
    FROM fact_ventas WHERE es_remate = 0 GROUP BY cliente_id
),
ref AS (SELECT MAX(fecha_pedido) AS fecha_corte FROM fact_ventas)
SELECT c.cliente_id, c.nombre_cliente, c.segmento, c.frecuencia,
       r.ultima_compra,
       DATEDIFF(DAY, r.ultima_compra, ref.fecha_corte) AS dias_sin_comprar,
       ROUND(r.intervalo_medio, 1)                     AS intervalo_medio_dias,
       ROUND(a.dias_atencion_prom, 1)                  AS dias_atencion_prom,
       ROUND(m.margen_total, 2)                        AS margen_historico,
       CASE WHEN DATEDIFF(DAY, r.ultima_compra, ref.fecha_corte) > 3 * ISNULL(r.intervalo_medio, 60)
            THEN 1 ELSE 0 END                          AS inactivo,
       c.fecha_baja, c.motivo_baja_registrado          -- para validar tu criterio contra la "realidad" simulada
FROM dim_cliente c
JOIN resumen r  ON r.cliente_id = c.cliente_id
LEFT JOIN atencion a ON a.cliente_id = c.cliente_id
LEFT JOIN margen m   ON m.cliente_id = c.cliente_id
CROSS JOIN ref;
GO

/* ---------------------------------------------------------------------
   P4. Atencion por segmento y mes: dias de atencion, % de pedidos despues
       de las 3 pm y % de pedidos afectados por quiebre de stock.
       (se mide por PEDIDO, no por linea)
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_atencion_segmento AS
WITH ped AS (
    SELECT pedido_id, cliente_id, MIN(fecha_pedido) AS fecha_pedido,
           MAX(dias_atencion)                 AS dias_atencion,
           MAX(CAST(pedido_post_3pm AS INT))  AS post_3pm,
           MAX(CAST(quiebre_stock  AS INT))   AS con_quiebre
    FROM fact_ventas
    WHERE es_remate = 0
    GROUP BY pedido_id, cliente_id
)
SELECT c.segmento, YEAR(p.fecha_pedido) AS anio, MONTH(p.fecha_pedido) AS mes,
       COUNT(*)                                  AS pedidos,
       ROUND(AVG(p.dias_atencion * 1.0), 1)      AS dias_atencion_prom,
       ROUND(100.0 * AVG(p.post_3pm * 1.0), 1)   AS pct_post_3pm,
       ROUND(100.0 * AVG(p.con_quiebre * 1.0), 1) AS pct_con_quiebre
FROM ped p
JOIN dim_cliente c ON c.cliente_id = p.cliente_id
GROUP BY c.segmento, YEAR(p.fecha_pedido), MONTH(p.fecha_pedido);
GO

/* Prueba rapida */
SELECT clase_abc, COUNT(*) AS clientes, ROUND(SUM(margen),0) AS margen
FROM vw_pareto_clientes GROUP BY clase_abc ORDER BY clase_abc;
