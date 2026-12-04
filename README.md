# Sabor Andino

Sabor Andino es una empresa simulada dedicada al acopio, secado, molienda, fraccionamiento y comercialización de especias, condimentos y hierbas aromáticas. El proyecto nació para reemplazar el uso de cuadernos, planillas separadas y mensajes informales por un sistema único que permita seguir el recorrido de la materia prima y de los productos terminados.

El sistema está pensado para el personal de la empresa. No es una aplicación online ni una tienda: se ejecuta de forma local con Django y SQLite, y cada usuario accede según su rol.

## Cómo funciona

El proceso comienza en Acopio. Allí se registra el proveedor y la materia prima, y luego se carga el pesaje con kilos brutos, tara, humedad y precio. El sistema calcula los kilos netos y genera el comprobante de recepción. Cada ingreso queda con su propio estado de calidad y con los kilos disponibles de ese ingreso.

Calidad evalúa cada ingreso de materia prima. El Auxiliar de Laboratorio registra humedad, granulometría y materia extraña, y deja el dictamen correspondiente. Un ingreso puede quedar aprobado, rechazado o pendiente, sin afectar el estado de los ingresos anteriores.

Producción trabaja únicamente con ingresos aprobados. La Jefa de Planta crea el lote, registra el consumo de materia prima, avanza las etapas del proceso y asigna el producto terminado. Cuando el lote finaliza, queda pendiente de la evaluación de Calidad.

El Responsable de Calidad libera o rechaza el lote terminado. Si se libera, el stock del producto se actualiza y queda disponible para Inventario y Catálogo. Si se rechaza, el lote no se habilita para la venta.

Inventario permite consultar el stock de materias primas y productos terminados, registrar ajustes manuales y administrar productos desactivados. Catálogo permite consultar los productos y actualizar sus precios.

## Roles del sistema

- **Socio Gerente:** accede al panel general, gestiona usuarios, catálogo, precios y todos los módulos.
- **Acopiador (Cachi):** registra proveedores, materia prima y pesajes.
- **Auxiliar de Laboratorio:** controla la calidad de la materia prima. No libera lotes.
- **Responsable de Calidad:** controla materia prima y libera o rechaza lotes terminados.
- **Encargado de Depósito:** consulta inventario, registra ajustes y gestiona productos desactivados.
- **Jefa de Planta:** crea lotes, consume materia prima, avanza etapas y asigna productos terminados.

La autenticación se realiza con email y contraseña. Cada rol ve únicamente los módulos que le corresponden.

## Integrantes del Grupo 5

**Organización:** Sabor Andino S.R.L. — Cachi, Cerrillos, Salta Capital.

| Rol Scrum | Integrante |
|---|---|
| Product Owner | Profesor - Lic. Adrián Aguirre |
| Scrum Master | Retamoso, Álvaro |
| Development Team | Roldán, Nicolás |
| Development Team | Guzmán, Santiago |
| Development Team | Sánchez, Guillermo |
| Development Team | Quintanilla, Alexis |

## Puesta en marcha

Desde la raíz del proyecto:

```bash
python -m venv env
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
cd sabor_andino
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

El proyecto usa Python, Django 6.1.3, SQLite, HTML, CSS y Pillow para el manejo de imágenes.

## Puesta en marcha con Docker

Requisito: tener Docker Desktop instalado y en ejecución.

Desde la raíz del proyecto:

```bash
docker compose build
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py createsuperuser
docker compose up
```

Luego abrir `http://localhost:8000`.

Con Docker no hace falta crear el entorno virtual ni ejecutar `runserver` manualmente.

Para detener los contenedores:

```bash
docker compose down
```

Para volver a levantar el sistema:

```bash
docker compose up
```

## Alcance y límites

El sistema es local y no depende de servicios en la nube. Tampoco incluye recuperación de contraseña, módulo de insumos, ventas, pedidos ni remitos.

La cantidad de producto se maneja en unidades enteras. El estado de calidad se controla por cada ingreso de materia prima, y Producción solo puede consumir ingresos aprobados.

## Estructura

- `acopio`: proveedores, materias primas, pesajes y comprobantes.
- `calidad`: control de materia prima y liberación de lotes.
- `produccion`: lotes, consumos y etapas del proceso.
- `inventario`: stock y ajustes.
- `catalogo`: productos y precios.
- `usuarios`: autenticación, roles y perfiles.

## Algunas pantallas

| | |
|---|---|
| <img src="capturas/inicio.png" alt="Panel principal" width="360"> | <img src="capturas/acopio.png" alt="Pesaje de materia prima" width="360"> |
| <img src="capturas/calidad.png" alt="Control de calidad" width="360"> | <img src="capturas/produccion.png" alt="Detalle de producción" width="360"> |
