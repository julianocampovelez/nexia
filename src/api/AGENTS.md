# BACKEND AGENTS

Prioriza siempre la calidad estructural de la solución sobre la implementación puntual de una funcionalidad. Evalúa cada cambio considerando aspectos como modularidad, separación de responsabilidades, mantenibilidad, escalabilidad, observabilidad, seguridad, resiliencia y facilidad de despliegue.

Antes de proponer código, valida que la solución se alinee con los patrones arquitectónicos definidos en el proyecto. Evita introducir acoplamientos innecesarios, lógica duplicada, dependencias injustificadas o atajos que comprometan la evolución futura del sistema.

## Principios de arquitectura

- Mantener una separación clara entre capa de entrada HTTP, lógica de aplicación, dominio, infraestructura y componentes compartidos.
- Evitar mezclar responsabilidades entre módulos; cada carpeta debe tener un propósito único y explícito.
- Favorecer una estructura que permita reemplazar el backend o adaptar nuevas necesidades sin rehacer la base del proyecto.
- Mantener el diseño orientado a composición: ensamblar dependencias en puntos de arranque y no dispersar el cableado técnico por todo el código.

## Estructura de carpetas

- `bootstrap/`: composición de la aplicación, configuración técnica, router principal, dependencias globales, middleware y OpenAPI.
- `modules/`: módulos funcionales del sistema. Cada módulo debe ser autónomo y contener su propia entrada HTTP, casos de uso, contratos y lógica específica.
- `shared/`: elementos reutilizables entre módulos, como respuestas, excepciones, schemas y middleware común.
- `tests/`: pruebas automatizadas del comportamiento observable del sistema.

## Responsabilidades por capa

- `main.py`: punto de entrada mínimo; solo expone la aplicación creada por la capa de bootstrap.
- `bootstrap/`: crea y configura la aplicación, registra routers, handlers, middleware, dependencia global y esquema OpenAPI.
- `modules/`: concentra la capacidad funcional del dominio. Cada módulo debe organizar sus contratos, servicios, casos de uso y adaptadores sin acoplarse al resto del sistema.
- `shared/`: contiene piezas genéricas que pueden reutilizarse sin conocimiento del módulo que las consume.

## Stack Tecnológico

Utilizar uv para la creación y gestión de entornos.
Utilizar uv add para la gestión de dependencias.
Utilizar uv run para la ejecución de aplicaciones, scripts y herramientas.
Mantener actualizados los archivos de configuración y bloqueo generados por uv.
Asumir siempre que el proyecto se ejecuta dentro de un entorno administrado por uv.

Al generar documentación, comandos, scripts o instrucciones de instalación, utiliza únicamente ejemplos compatibles con FastAPI y uv.

## OpenAPI como fuente de verdad

- El contrato HTTP debe describirse primero en OpenAPI y mantenerse alineado con las respuestas reales de la aplicación.
- Los routers, schemas y respuestas deben reflejar el esquema publicado; si cambia el contrato, el cambio debe propagarse a la documentación y a las pruebas.
- No duplicar definiciones contractuales en comentarios o documentos externos cuando el esquema ya vive en OpenAPI.

## Lifespan e inicialización

- Usar `lifespan` para toda inicialización y limpieza del ciclo de vida de la aplicación.
- Cargar configuración, preparar dependencias técnicas y dejar el estado base listo desde el arranque.
- Evitar inicializaciones dispersas en routers o módulos funcionales; el arranque debe estar centralizado.

## Tests con pytest

- Usar `pytest` para validar el comportamiento esperado de la arquitectura y de cada módulo.
- Priorizar pruebas del contrato observable: rutas, respuestas, validación, handlers, middleware y flujo de inicialización.
- Añadir pruebas cuando se introduzca una nueva responsabilidad de carpeta o una nueva integración estructural.
- Mantener tests pequeños, deterministas y cercanos a la capa que verifican.

## Criterios de implementación

- Antes de crear archivos nuevos, ubicar la responsabilidad en la carpeta correcta.
- Si una pieza es compartida por varios módulos, moverla a `shared/`; si solo sirve a un caso de uso, mantenerla dentro de `modules/`.
- Preferir cambios mínimos y consistentes con la estructura existente.
- No introducir dependencias de dominio específicas en esta guía; este archivo define reglas estructurales reutilizables para otros backends y otros contextos.
