<p align="center">
  <img src="docs/logo_nombre.jpg" alt="Nexia" width="300"/>
</p>

<h3 align="center">Agente inteligente de atención al cliente para retail de productos electrónicos</h3>

---

## Tabla de contenidos

- [Descripción general](#descripción-general)
- [Arquitectura de la solución](#arquitectura-de-la-solución)
- [Stack tecnológico](#stack-tecnológico)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Requisitos previos](#requisitos-previos)
- [Instalación y configuración](#instalación-y-configuración)
- [Ejecución](#ejecución)

---

## Descripción general

Nexia es un agente conversacional multi-turno construido con LangGraph que atiende clientes de una tienda de electrónica (celulares, computadores, televisores y accesorios). El sistema está diseñado para resolver solicitudes de forma autónoma durante el proceso de compra y postventa.

El planteamiento de la solución parte de un **orquestador central** que gobierna el flujo completo de la conversación. Este orquestador diferencia dos grandes fases:

1. **Validación y registro de persona** — Un nodo dedicado (`user_resolver`) se encarga de identificar al usuario, validar sus datos y, en caso de ser nuevo, recolectar la información necesaria para registrarlo de forma conversacional.

2. **Asistente especializado** — Una vez el usuario está identificado, el orquestador transfiere el control al nodo `customer_assistant`, un agente especializado equipado con herramientas (tools) que le permiten resolver las solicitudes del cliente: búsqueda de productos en catálogo vectorial, consulta de estado de pedidos, modificación de direcciones de entrega, verificación de garantías y creación de tickets de reclamo.

El grafo de ejecución se estructura así:

```
[Entrada] → [Orquestador] → [User Resolver]       → [FIN]
                           → [Customer Assistant]  → [FIN]
```

El orquestador evalúa en cada turno si el usuario ya está identificado para enrutar al nodo correcto, y controla límites de turnos para evitar bucles infinitos.

---

## Arquitectura de la solución

<p align="center">
  <img src="docs/diagrama_solucion.png" alt="Diagrama de la solución" width="700"/>
</p>

---

## Telemetría y Observabilidad con LangSmith

<p align="center">
  <img src="docs/telemetria.png" alt="Dashboard de LangSmith" width="700"/>
</p>

Nexia integra **LangSmith** como plataforma de observabilidad para el agente. Esto permite tener visibilidad completa sobre cada ejecución del grafo en producción y desarrollo.

### Ventajas de la integración

- **Trazas completas**: cada invocación del agente se registra como un trace con todos los pasos (nodos ejecutados, tools llamadas, respuestas del LLM), permitiendo entender exactamente qué pasó en cada conversación.
- **Depuración rápida**: cuando algo falla o el agente da una respuesta inesperada, se puede inspeccionar el trace completo para ver qué datos recibió, qué decisión tomó y dónde falló.
- **Métricas de latencia y costo**: se monitorea el tiempo de respuesta de cada nodo y el consumo de tokens por invocación, facilitando la optimización de costos.
- **Evaluación de calidad**: permite comparar versiones de prompts y configuraciones de modelos para medir mejoras objetivas en la calidad de las respuestas.
- **Historial de ejecuciones**: todas las conversaciones quedan registradas con sus inputs y outputs, útil para auditoría y mejora continua.

### Configuración

La telemetría se activa automáticamente al arrancar la API si las variables de entorno `LANGSMITH_API_KEY` y `LANGSMITH_TRACING=true` están configuradas en el `.env`. El módulo `src/core/observability/tracing.py` se encarga de establecer las variables necesarias al inicio del lifespan.

```env
LANGSMITH_API_KEY=tu-api-key
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=NEXIA
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

Si las credenciales no están presentes, la aplicación funciona normalmente sin telemetría.

---

## Stack tecnológico

| Capa | Tecnologías |
|------|-------------|
| Agente IA | Python, LangGraph, LangChain, OpenAI |
| Backend | FastAPI, Uvicorn, Pydantic |
| Frontend | React 19, Vite, TailwindCSS, TypeScript |
| Base de datos vectorial | Qdrant (Docker) |
| Embeddings | sentence-transformers |
| Observabilidad | LangSmith |
| Persistencia de estado | SQLite (checkpoints) |
| Package manager Python | UV |
| Package manager Frontend | pnpm |

---

## Estructura del proyecto

```
nexia/
├── src/
│   ├── agents/          # Lógica del agente: grafo, estado, nodos, memoria
│   │   ├── nodes/       # Nodos del grafo (orchestrator, user_resolver, customer_assistant)
│   │   ├── memory/      # Gestión de memoria conversacional y resumen
│   │   ├── llm/         # Configuración del modelo de lenguaje
│   │   └── runtime/     # Runtime del agente con checkpointing
│   ├── api/             # Backend FastAPI, endpoints y bootstrap
│   ├── core/            # Utilidades compartidas, adaptadores, config
│   └── web/             # Frontend React con Vite y TailwindCSS
├── scripts/             # Scripts utilitarios (seed de Qdrant, limpieza)
├── knowledge/           # Datos de productos para la base vectorial
├── infra/               # Infraestructura (docker-compose para Qdrant)
├── docs/                # Documentación y diagramas
├── pyproject.toml       # Dependencias Python y configuración del proyecto
└── langgraph.json       # Configuración de LangGraph
```

---

## Requisitos previos

- Python 3.12 o superior
- [UV](https://docs.astral.sh/uv/getting-started/installation/) (gestor de paquetes y entornos Python)
- [Docker](https://www.docker.com/) (para levantar Qdrant)
- [pnpm](https://pnpm.io/) (para el frontend)
- Una API Key de OpenAI con acceso a GPT-4o-mini (o el modelo configurado)

---

## Instalación y configuración

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd nexia
```

### 2. Configurar variables de entorno

Copiar el archivo de ejemplo y completar los valores requeridos:

```bash
cp .env.example .env
```

Abrir `.env` y configurar como mínimo:

```env
LLM_API_KEY=sk-tu-api-key-de-openai
```

Las demás variables tienen valores por defecto funcionales para desarrollo local. Opcionalmente se pueden configurar las credenciales de LangSmith para trazabilidad.

### 3. Levantar Qdrant con Docker

Desde la carpeta de infraestructura:

```bash
cd infra/qdrant
docker compose up -d
```

Esto levanta Qdrant en `http://localhost:6333`. Verificar que esté corriendo antes de continuar.

### 4. Crear entorno virtual e instalar dependencias Python

Se recomienda usar UV para gestionar el entorno:

```bash
uv venv
```

Activar el entorno virtual:

```bash
# Windows (cmd)
.venv\Scripts\activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate
```

Instalar dependencias:

```bash
uv sync
```

### 5. Poblar la base de datos vectorial (seed)

Con el entorno activado y Qdrant corriendo, ejecutar el script de seed que carga los productos en la colección vectorial:

```bash
python scripts/seed_qdrant.py
```

Si se necesita recrear la colección desde cero:

```bash
python scripts/seed_qdrant.py --force
```

### 6. Instalar dependencias del frontend

```bash
cd src/web
pnpm install
```

---

## Ejecución

### Levantar el backend (FastAPI)

Desde la raíz del proyecto con el entorno virtual activado:

```bash
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

El backend estará disponible en `http://localhost:8000`.

### Levantar el frontend (React)

En otra terminal, desde la carpeta del frontend:

```bash
cd src/web
pnpm run dev
```

El frontend estará disponible en `http://localhost:5173` (o el puerto que Vite asigne).

---

## Resumen de comandos rápidos

```bash
# 1. Variables de entorno
cp .env.example .env

# 2. Qdrant
cd infra/qdrant && docker compose up -d && cd ../..

# 3. Entorno Python
uv venv && .venv\Scripts\activate && uv sync

# 4. Seed de productos
python scripts/seed_qdrant.py

# 5. Backend
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# 6. Frontend (en otra terminal)
cd src/web && pnpm install && pnpm run dev
```

---

Elaborado por Julián Ocampo Vélez en junio de 2025.
