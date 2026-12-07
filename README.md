# Rutas del Bajío

**Rutas del Bajío** es un proyecto académico desarrollado en Python como parte de un proyecto integrador. Su propósito es aplicar los conocimientos adquiridos durante el curso mediante el desarrollo de un sistema que integra diferentes módulos para la gestión de inventario, pedidos, logística, producción y calidad.

El proyecto utiliza como escenario de trabajo el caso planteado de Gabinetes Eléctricos del Bajío S.A. de C.V. Los datos y procesos se emplean con fines de demostración y pruebas.

## Módulos del sistema

El proyecto está dividido en tres módulos principales:

- **P1 – Inventario:** administración de materiales, existencias y movimientos de inventario.
- **P2 – Pedidos y logística:** gestión de pedidos, clientes, rutas y estados de entrega.
- **P3 – Producción y calidad:** gestión de órdenes de producción, consumo de materiales, estaciones de trabajo e inspecciones de calidad.

## Tecnologías utilizadas

- Python 3.14.2
- Git y GitHub
- Archivos CSV para la persistencia de datos
- Pytest 9.2.0 para las pruebas automatizadas

## Estructura del proyecto

```text
Rutas-del-Bajio/
│
├── inventario/
├── rutas_app/
├── produccion/
├── tests/
├── datos/
├── datos_demo/
│
├── ejecutar_sistema.py
├── preparar_datos_demo.py
├── demo_integracion.py
├── .gitignore
└── README.md
```

## Requisitos previos

- Python 3.14.2
- Git

## Instalación y configuración

Clonar el repositorio:

```bash
git clone https://github.com/AIVM28/Rutas-del-Bajio.git
```

Entrar al directorio:

```bash
cd Rutas-del-Bajio
```

Crear un entorno virtual:

```bash
py -3.14 -m venv .venv
```

Activar el entorno virtual en Windows:

```bash
.venv\Scripts\activate
```

Actualizar pip:

```bash
python -m pip install --upgrade pip
```

Instalar Pytest para ejecutar las pruebas automatizadas:

```bash
python -m pip install pytest
```

## Preparación de los datos

Para generar los archivos CSV necesarios para la demostración, ejecutar:

```bash
python preparar_datos_demo.py --datos-dir datos_demo
```

Este proceso genera los datos iniciales de materiales, clientes, rutas, pedidos, listas de materiales y estaciones de trabajo.

**Importante:** el directorio indicado debe estar vacío antes de ejecutar el comando.

## Ejecución del proyecto

Para verificar la carga de los módulos y los datos:

```bash
python ejecutar_sistema.py --datos-dir datos_demo
```

Para ejecutar la demostración de integración:

```bash
python demo_integracion.py --datos-dir datos_demo
```

La demostración presenta un escenario de trabajo que incluye:

1. Carga de datos iniciales.
2. Consulta de inventario.
3. Verificación de disponibilidad de materiales.
4. Consumo de materiales.
5. Creación de una orden de producción.
6. Ejecución de inspecciones de calidad.
7. Validación de la producción.
8. Autorización de entrega.
9. Asignación de una ruta logística.
10. Simulación de la recepción del pedido en su destino.

## Persistencia de información

Los datos del proyecto se almacenan mediante archivos CSV organizados por módulo. Esto permite conservar la información generada durante la ejecución y consultar los resultados de la demostración.

El parámetro `--datos-dir` permite indicar el directorio donde se encuentran los archivos de datos.

## Pruebas automatizadas

Para ejecutar las pruebas automatizadas del proyecto, utilizar:

```bash
python -m pytest -v
```