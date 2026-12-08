# Dashboard comercial de una distribuidora de pernería

Proyecto de portafolio con **SQL Server + Power BI** sobre **datos simulados** de una distribuidora de pernería en Lima (100 productos, 80 clientes, 24 meses de ventas). Los datos son ficticios, pero reproducen patrones reales del rubro: revendedores de margen bajo, ferreterías de margen alto, stock parado y demoras de despacho.

## Preguntas de negocio

1. ¿Qué clientes generan el 80 % del margen y cuáles venden mucho pero ganan poco?
2. ¿Qué productos tienen stock parado, sobrestock o riesgo de quiebre?
3. ¿Qué segmentos esperan más por su pedido?
4. ¿Qué clientes dejaron de comprar y cuánto margen está en juego?

## Dashboard

![Rentabilidad por cliente](capturas/01-rentabilidad.jpeg)
![Inventario](capturas/02-inventario.jpeg)
![Atención y clientes perdidos](capturas/03-atencion.jpeg)

## Hallazgos

- 29 de 79 clientes generan el 81 % del margen.
- Los revendedores son el 58 % de la venta pero solo el 40 % del margen (14 % de margen sobre venta, frente a 31 % en ferreterías).
- Hay S/ 58 mil inmovilizados en sobrestock o stock parado. Los clavos de cemento terminaron en remate con pérdida.
- Las arandelas galvanizadas son la familia con más días de quiebre.
- Las ferreterías, el segmento más rentable, esperan ~10 días por su pedido, y su espera subió de ~7.5 a casi 12.
- 16 clientes compran por debajo de su ritmo normal: S/ 730 mil de margen histórico en juego.

## Recomendaciones

- Priorizar el despacho de las ferreterías.
- Poner un piso de descuento a los revendedores.
- Subir el punto de reposición de las arandelas galvanizadas.
- Contactar a los clientes con alerta de inactividad antes de perderlos.

## Cómo reproducirlo

1. `pip install pandas numpy` y ejecutar `python datos/generar_datos_distribuidora.py`. Crea la carpeta `datos_distribuidora/` con los CSV.
2. Copiar esa carpeta a `C:\datos_distribuidora\` y ejecutar `sql/cargar_sql_server.sql` en SSMS.
3. Ejecutar `sql/vistas_analisis.sql` para crear las vistas.
4. Abrir el `.pbix` de `dashboard/` y apuntarlo a tu servidor.

## Herramientas

Python (pandas, numpy) · SQL Server (T-SQL, funciones de ventana) · Power BI (DAX, modelo en estrella)