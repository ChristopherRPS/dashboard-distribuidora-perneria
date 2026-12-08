/* =====================================================================
   DISTRIBUIDORA DE PERNERIA (datos simulados) - Carga en SQL Server
   1) Ejecuta primero generar_datos_distribuidora.py (crea la carpeta datos_distribuidora/)
   2) Copia esa carpeta a C:\datos_distribuidora\  (o cambia @ruta abajo)
   3) Ejecuta este script completo en SSMS
   ===================================================================== */
CREATE DATABASE DistribuidoraPerneria;
GO
USE DistribuidoraPerneria;
GO

CREATE TABLE dim_vendedor (
    vendedor_id INT PRIMARY KEY, nombre_vendedor NVARCHAR(50));

CREATE TABLE dim_cliente (
    cliente_id CHAR(4) PRIMARY KEY, nombre_cliente NVARCHAR(60), segmento NVARCHAR(30),
    canal CHAR(3), frecuencia NVARCHAR(10), distrito NVARCHAR(60), vendedor_id INT,
    fecha_alta DATE, fecha_baja DATE NULL, motivo_baja_registrado NVARCHAR(60) NULL);

CREATE TABLE dim_producto (
    producto_id INT PRIMARY KEY, sku VARCHAR(12), nombre NVARCHAR(100), familia NVARCHAR(60),
    categoria NVARCHAR(30), medida NVARCHAR(30), unidad NVARCHAR(10),
    costo_unitario DECIMAL(12,3), precio_lista DECIMAL(12,3), lead_time_dias INT,
    es_galvanizado BIT, stock_minimo_ref INT);

CREATE TABLE dim_fecha (
    fecha DATE PRIMARY KEY, anio INT, mes INT, nombre_mes NVARCHAR(15), trimestre INT,
    dia_semana NVARCHAR(15), es_laborable BIT);

CREATE TABLE fact_ventas (
    id_linea INT PRIMARY KEY, pedido_id CHAR(9), fecha_pedido DATE, hora_pedido INT,
    fecha_despacho DATE, dias_atencion INT, pedido_post_3pm BIT, cliente_id CHAR(4),
    producto_id INT, vendedor_id INT, cantidad INT, precio_lista DECIMAL(12,3),
    precio_venta_unit DECIMAL(12,3), descuento_pct DECIMAL(7,4), costo_unit DECIMAL(12,3),
    venta_neta DECIMAL(14,2), costo_total DECIMAL(14,2), margen DECIMAL(14,2),
    es_remate BIT, quiebre_stock BIT);

CREATE TABLE fact_inventario_mensual (
    anio INT, mes INT, fecha_cierre DATE, producto_id INT, stock_final INT,
    compras_unidades INT, ventas_unidades INT, unidades_no_atendidas INT,
    dias_quiebre INT, valor_stock DECIMAL(14,2),
    PRIMARY KEY (fecha_cierre, producto_id));
GO

/* ---- Carga (cambia la ruta si copiaste la carpeta a otro lugar) ---- */
BULK INSERT dim_vendedor FROM 'C:\datos_distribuidora\dim_vendedor.csv'
    WITH (FORMAT='CSV', FIRSTROW=2, CODEPAGE='65001', KEEPNULLS, TABLOCK);
BULK INSERT dim_cliente FROM 'C:\datos_distribuidora\dim_cliente.csv'
    WITH (FORMAT='CSV', FIRSTROW=2, CODEPAGE='65001', KEEPNULLS, TABLOCK);
BULK INSERT dim_producto FROM 'C:\datos_distribuidora\dim_producto.csv'
    WITH (FORMAT='CSV', FIRSTROW=2, CODEPAGE='65001', KEEPNULLS, TABLOCK);
BULK INSERT dim_fecha FROM 'C:\datos_distribuidora\dim_fecha.csv'
    WITH (FORMAT='CSV', FIRSTROW=2, CODEPAGE='65001', KEEPNULLS, TABLOCK);
BULK INSERT fact_ventas FROM 'C:\datos_distribuidora\fact_ventas.csv'
    WITH (FORMAT='CSV', FIRSTROW=2, CODEPAGE='65001', KEEPNULLS, TABLOCK);
BULK INSERT fact_inventario_mensual FROM 'C:\datos_distribuidora\fact_inventario_mensual.csv'
    WITH (FORMAT='CSV', FIRSTROW=2, CODEPAGE='65001', KEEPNULLS, TABLOCK);
GO

/* ---- Verificacion rapida ---- */
SELECT 'dim_cliente' t, COUNT(*) filas FROM dim_cliente UNION ALL
SELECT 'dim_producto', COUNT(*) FROM dim_producto UNION ALL
SELECT 'fact_ventas', COUNT(*) FROM fact_ventas UNION ALL
SELECT 'fact_inventario_mensual', COUNT(*) FROM fact_inventario_mensual;

/* ---- Punto de partida: venta y margen por segmento (sin remate) ---- */
SELECT c.segmento,
       SUM(v.venta_neta)                              AS venta,
       SUM(v.margen)                                  AS margen,
       ROUND(100.0 * SUM(v.margen) / SUM(v.venta_neta), 1) AS margen_pct
FROM fact_ventas v
JOIN dim_cliente c ON c.cliente_id = v.cliente_id
WHERE v.es_remate = 0
GROUP BY c.segmento
ORDER BY venta DESC;
