# Especificación Técnica — Agente IA Retail Electrónica
**Versión:** 1.0.0  
**Estado:** Guía de Desarrollo  
**Stack:** Python · LangGraph · FastAPI · Redis · Qdrant · React

---

## Tabla de Contenidos

1. [Visión General del Sistema](#1-visión-general-del-sistema)
2. [Carga del Estado Inicial desde FastAPI](#2-carga-del-estado-inicial-desde-fastapi)
3. [Esquema de Estado del Agente](#3-esquema-de-estado-del-agente)
4. [Grafo LangGraph — Nodos y Transiciones](#4-grafo-langgraph--nodos-y-transiciones)
5. [Nodo 1: Intent Classifier](#5-nodo-1-intent-classifier)
6. [Nodo 2: User Resolver](#6-nodo-2-user-resolver)
7. [Nodo 3: Memory Manager](#7-nodo-3-memory-manager)
8. [Nodo 4: Tool Decider](#8-nodo-4-tool-decider)
9. [Nodo 5: Tool Executor](#9-nodo-5-tool-executor)
10. [Nodo 6: Escalation Detector](#10-nodo-6-escalation-detector)
11. [Nodo 7: Response Generator](#11-nodo-7-response-generator)
12. [Herramientas Mock](#12-herramientas-mock)
13. [Gestión de Usuarios (JSON)](#13-gestión-de-usuarios-json)
14. [Base de Conocimiento Vectorial — Qdrant](#14-base-de-conocimiento-vectorial--qdrant)
15. [Flujo de Sesión Completo — Redis](#15-flujo-de-sesión-completo--redis)
16. [Escenarios Mínimos](#16-escenarios-mínimos)
17. [Contratos de Datos entre Capas](#17-contratos-de-datos-entre-capas)
18. [Observabilidad con LangSmith](#18-observabilidad-con-langsmith)

---

## 1. Visión General del Sistema

El agente es un sistema conversacional multi-turno que atiende clientes de una tienda de electrónica. Tiene tres responsabilidades principales:

- **Identificar y gestionar al cliente** (nuevo o frecuente) antes de operar.
- **Resolver solicitudes** de ventas, pedidos y garantías usando herramientas mock.
- **Mantener contexto** de la conversación durante toda la sesión.

La arquitectura es:

```
Usuario (Browser)
    │  HTTP SSE / WebSocket
    ▼
FastAPI (Backend)
    │  Construye InitialState → lanza LangGraph
    │  Publica tokens → Redis PubSub
    ▼
LangGraph (Agente)
    ├── Qdrant (vector search de productos)
    ├── Redis (memoria de sesión + cola de mensajes)
    ├── JSON Store (usuarios)
    └── LangSmith (trazas)
```

### Principio de diseño fundamental

Cada decisión en el agente sigue esta jerarquía de costo:

```
1. Heurística pura (regex, keywords, reglas)  → SIEMPRE primero
2. Metadata filtering (Qdrant payload)         → Sin embedding
3. Vector search semántico                     → Con embedding
4. Llamada al LLM                              → Solo cuando es necesario
```

No se invoca el LLM si una regla determinista puede resolver el problema. Esto reduce latencia, costo y probabilidad de alucinaciones.

---

## 2. Carga del Estado Inicial desde FastAPI

Este es el punto de entrada del agente. FastAPI es responsable de construir el `InitialAgentState` antes de invocar LangGraph. El estado inicial NO es vacío: FastAPI enriquece el estado con datos de contexto disponibles antes de que el agente procese el primer mensaje.

### 2.1 Endpoint de creación de sesión

```
POST /chat/session
Content-Type: application/json
```

**Request body:**
```json
{
  "channel": "web",
  "user_agent": "Mozilla/5.0...",
  "metadata": {
    "utm_source": "google",
    "page_origin": "/laptops"
  }
}
```

**Responsabilidades de FastAPI en este endpoint:**

1. Generar un `session_id` único (`uuid4`).
2. Registrar timestamp de inicio de sesión.
3. Detectar canal (`web`, `mobile`, `whatsapp`) desde headers o body.
4. Crear la entrada base en Redis con TTL de 1800 segundos.
5. Retornar el `session_id` al frontend.

**Response:**
```json
{
  "session_id": "sess_a1b2c3d4",
  "created_at": "2024-01-15T10:30:00Z",
  "ttl_seconds": 1800
}
```

---

### 2.2 Endpoint de envío de mensaje

```
POST /chat/message
Content-Type: application/json
```

**Request body:**
```json
{
  "session_id": "sess_a1b2c3d4",
  "message": "Necesito un portátil para diseño gráfico",
  "user_id": null
}
```

El campo `user_id` es opcional. Si el frontend ya capturó la identificación del usuario (por ejemplo, en un login previo), la envía aquí. Si no, es `null` y el agente la pedirá en conversación.

---

### 2.3 Construcción del InitialAgentState en FastAPI

Cuando llega un mensaje, FastAPI ejecuta los siguientes pasos **antes** de invocar LangGraph:

#### Paso A — Recuperar estado de sesión desde Redis

```
Clave Redis: session:{session_id}:state
Tipo: Hash
```

Si la clave existe → deserializar el estado previo (sesión en curso).  
Si no existe → construir estado inicial desde cero (primer mensaje).

#### Paso B — Resolver usuario (si `user_id` viene en el request)

Si el request trae `user_id`:
- FastAPI consulta el JSON de usuarios directamente (sin pasar por el agente).
- Valida formato con regex (`^\d{4,11}$`). Si falla → retorna `400` sin llegar al agente.
- Si pasa el regex → busca en el JSON.
- Si existe → precarga `user_context` en el estado inicial.
- Si no existe → marca `user_status: "not_found"` en el estado (el agente manejará el flujo de registro).

#### Paso C — Determinar intent previo de la sesión

FastAPI revisa si hay un `pending_intent` en Redis de un turno anterior. Por ejemplo, si el agente estaba esperando el número de pedido, ese contexto debe reinyectarse en el estado inicial del nuevo turno.

#### Paso D — Construir el InitialAgentState completo

```python
InitialAgentState = {
    # Identificadores de sesión
    "session_id": "sess_a1b2c3d4",
    "turn_number": 3,                    # Número de turno actual
    "channel": "web",                    # Canal de entrada

    # Mensaje actual
    "current_message": "Necesito un portátil para diseño gráfico",
    "messages": [                        # Historial completo de la sesión
        {"role": "user", "content": "Hola"},
        {"role": "assistant", "content": "¡Hola! ¿En qué te puedo ayudar?"},
        {"role": "user", "content": "Necesito un portátil para diseño gráfico"}
    ],

    # Estado del usuario
    "user_id": null,                     # null si no identificado
    "user_status": "unknown",            # unknown | identified | new | registering
    "user_context": null,                # null hasta que se identifique
    "registration_buffer": {},           # Campos recolectados durante registro

    # Intención y routing
    "intent": null,                      # Se llena en intent_classifier
    "intent_confidence": 0.0,
    "intent_source": null,               # "heuristic" | "llm"
    "pending_intent": null,              # Intent pendiente de turno anterior
    "extracted_entities": {},            # Entidades extraídas del mensaje

    # Memoria de sesión
    "session_memory": {
        "nombre_cliente": null,
        "presupuesto_mencionado": null,
        "productos_vistos": [],          # Lista de IDs de productos consultados
        "pedido_activo": null,           # ID del último pedido consultado
        "preferencias": [],              # ["gamer", "portátil", "precio bajo"]
        "categoria_interes": null
    },

    # Herramientas
    "tool_to_execute": null,             # Nombre de la herramienta a ejecutar
    "tool_input": {},                    # Parámetros para la herramienta
    "tool_result": null,                 # Resultado de la herramienta
    "tool_execution_count": 0,           # Contador de herramientas en este turno

    # Control de flujo
    "requires_escalation": false,
    "escalation_reason": null,
    "validation_errors": {},             # Campo → mensaje de error
    "awaiting_input_for": null,          # Qué campo está esperando el agente
    "turns_without_resolution": 0,       # Para detectar loops

    # Respuesta
    "final_response": null,              # Texto final a enviar al usuario
    "response_type": "text",            # "text" | "product_cards" | "escalation"
    "response_metadata": {}             # Datos extra para renderizado (ej: lista de productos)
}
```

#### Paso E — Persistir el estado en Redis antes de invocar LangGraph

```
SET session:{session_id}:state <json_serializado> EX 1800
```

Esto garantiza que si el worker falla o hay un reinicio, el estado no se pierde entre turnos.

#### Paso F — Encolar el trabajo en Redis

```
RPUSH queue:agent:jobs <job_json>
```

El job contiene:
```json
{
  "session_id": "sess_a1b2c3d4",
  "initial_state": { ... },
  "stream_channel": "stream:sess_a1b2c3d4"
}
```

---

### 2.4 Worker que consume la cola y ejecuta LangGraph

El worker es un proceso Python separado (no FastAPI) que:

1. Hace `BLPOP queue:agent:jobs 0` (bloquea hasta que llegue un job).
2. Deserializa el `InitialAgentState`.
3. Invoca `graph.stream(initial_state)` de LangGraph.
4. Por cada token/chunk generado → `PUBLISH stream:{session_id} <chunk>`.
5. Al finalizar → persiste el estado actualizado en Redis.
6. Publica un evento especial `{"type": "END"}` para cerrar el SSE.

---

### 2.5 Endpoint SSE para streaming

```
GET /chat/stream/{session_id}
Accept: text/event-stream
```

FastAPI abre una conexión SSE y hace `SUBSCRIBE stream:{session_id}` en Redis. Por cada mensaje publicado en ese canal, lo reenvía al navegador como:

```
data: {"type": "token", "content": "Claro"}

data: {"type": "token", "content": ", te"}

data: {"type": "token", "content": " recomiendo..."}

data: {"type": "metadata", "response_type": "product_cards", "products": [...]}

data: {"type": "end"}
```

El frontend reconstruye el texto token a token y renderiza las cards al recibir el evento `metadata`.

---

## 3. Esquema de Estado del Agente

El estado es el único objeto que viaja entre todos los nodos del grafo. Cada nodo lo lee, lo modifica parcialmente y lo pasa al siguiente. Está tipado con `TypedDict` de Python.

### 3.1 Definición completa del AgentState

```python
from typing import TypedDict, Optional, List, Dict, Any, Literal

class UserContext(TypedDict):
    identificacion: str
    nombre_completo: str
    telefono: str
    correo: str
    tipo: Literal["nuevo", "frecuente"]
    pedidos: List[str]
    historial_garantias: List[str]

class SessionMemory(TypedDict):
    nombre_cliente: Optional[str]
    presupuesto_mencionado: Optional[int]
    productos_vistos: List[str]
    pedido_activo: Optional[str]
    preferencias: List[str]
    categoria_interes: Optional[str]

class AgentState(TypedDict):
    # Sesión
    session_id: str
    turn_number: int
    channel: str

    # Conversación
    current_message: str
    messages: List[Dict[str, str]]

    # Usuario
    user_id: Optional[str]
    user_status: Literal["unknown", "identified", "new", "registering"]
    user_context: Optional[UserContext]
    registration_buffer: Dict[str, str]

    # Intención
    intent: Optional[str]
    intent_confidence: float
    intent_source: Optional[Literal["heuristic", "llm"]]
    pending_intent: Optional[str]
    extracted_entities: Dict[str, Any]

    # Memoria
    session_memory: SessionMemory

    # Herramientas
    tool_to_execute: Optional[str]
    tool_input: Dict[str, Any]
    tool_result: Optional[Any]
    tool_execution_count: int

    # Control
    requires_escalation: bool
    escalation_reason: Optional[str]
    validation_errors: Dict[str, str]
    awaiting_input_for: Optional[str]
    turns_without_resolution: int

    # Respuesta
    final_response: Optional[str]
    response_type: Literal["text", "product_cards", "order_status", "warranty_ticket", "escalation"]
    response_metadata: Dict[str, Any]
```

### 3.2 Reglas de mutación del estado

- **Ningún nodo reemplaza el estado completo.** Cada nodo retorna solo los campos que modifica usando `{**state, campo: nuevo_valor}`.
- **`messages` es append-only.** Solo el nodo `response_generator` agrega el mensaje del asistente al historial.
- **`session_memory` se actualiza de forma acumulativa.** Nunca se resetea durante la sesión.
- **`tool_result` se resetea a `None` al inicio de cada turno** en el `memory_manager`.

---

## 4. Grafo LangGraph — Nodos y Transiciones

### 4.1 Diagrama del grafo completo

```
[START]
   │
   ▼
[intent_classifier]
   │
   ├─── intent = "identify_user" OR user_status = "unknown"
   │         └──► [user_resolver]
   │                    │
   │                    ├─ user_status = "registering"
   │                    │       └──► [response_generator]  ← pide datos al usuario
   │                    │
   │                    └─ user_status = "identified" OR "new"
   │                            └──► [memory_manager]
   │
   └─── intent conocido AND user_status != "unknown"
             └──► [memory_manager]
                       │
                       ▼
                  [tool_decider]
                       │
                       ├─ tool_to_execute = None
                       │       └──► [escalation_detector]
                       │
                       └─ tool_to_execute != None
                               └──► [tool_executor]
                                         │
                                         ▼
                                  [escalation_detector]
                                         │
                                         ├─ requires_escalation = True
                                         │       └──► [response_generator] (escalation mode)
                                         │
                                         └─ requires_escalation = False
                                                 └──► [response_generator]
                                                               │
                                                             [END]
```

### 4.2 Definición de edges condicionales

```python
# Edge 1: Después de intent_classifier
def route_after_intent(state: AgentState) -> str:
    if state["user_status"] == "unknown":
        return "user_resolver"
    if state["intent"] == "identify_user":
        return "user_resolver"
    if state["user_status"] == "registering":
        return "user_resolver"
    return "memory_manager"

# Edge 2: Después de user_resolver
def route_after_user_resolver(state: AgentState) -> str:
    if state["user_status"] in ["registering", "new_pending_data"]:
        return "response_generator"
    return "memory_manager"

# Edge 3: Después de tool_decider
def route_after_tool_decider(state: AgentState) -> str:
    if state["tool_to_execute"] is not None:
        return "tool_executor"
    return "escalation_detector"

# Edge 4: Después de escalation_detector
def route_after_escalation(state: AgentState) -> str:
    return "response_generator"  # Siempre va al generador; el estado indica si es escalación
```

---

## 5. Nodo 1: Intent Classifier

**Responsabilidad:** Determinar qué quiere hacer el usuario con el menor costo computacional posible.

### 5.1 Intenciones soportadas

| Intent | Descripción |
|--------|-------------|
| `greeting` | Saludo inicial o cierre de conversación |
| `sales_consultation` | Buscar, comparar o preguntar por productos |
| `order_tracking` | Consultar estado o entrega de un pedido |
| `order_update` | Modificar dirección de entrega |
| `warranty_check` | Consultar cobertura de garantía |
| `warranty_claim` | Registrar un problema con un producto |
| `identify_user` | El usuario está proporcionando su identificación |
| `provide_registration_data` | El usuario está completando su registro |
| `out_of_scope` | Consulta fuera del dominio del agente |
| `human_request` | El usuario pide hablar con un humano explícitamente |

### 5.2 Capa 1 — Clasificación heurística

Se evalúa en orden. La primera regla que supere el umbral de confianza de `0.85` detiene la evaluación y se retorna el intent sin llamar al LLM.

```python
HEURISTIC_RULES = [
    {
        "intent": "greeting",
        "patterns": [
            r"^(hola|buenos días|buenas tardes|buenas noches|hey|hi|qué tal|buen día)[\s!.]*$"
        ],
        "confidence": 0.95
    },
    {
        "intent": "human_request",
        "patterns": [
            r"(hablar con|comunicar(me)? con|asesor|agente|humano|persona real|operador)",
        ],
        "confidence": 0.92
    },
    {
        "intent": "order_tracking",
        "patterns": [
            r"(dónde está|estado del pedido|mi pedido|número de orden|ORD-\d+|cuándo llega|fecha de entrega)"
        ],
        "confidence": 0.90
    },
    {
        "intent": "warranty_claim",
        "patterns": [
            r"(no (enciende|funciona|prende|carga)|dejó de|se dañó|falla|problema con|garantía.*(reclamar|solicitar|usar))"
        ],
        "confidence": 0.90
    },
    {
        "intent": "warranty_check",
        "patterns": [
            r"(tiene garantía|garantía vigente|está en garantía|cobertura de garantía)"
        ],
        "confidence": 0.88
    },
    {
        "intent": "sales_consultation",
        "patterns": [
            r"(necesito|busco|quiero comprar|precio de|cuánto cuesta|qué (laptop|celular|televisor|computador)|recomendar|comparar)"
        ],
        "confidence": 0.87
    },
    {
        "intent": "identify_user",
        "patterns": [
            r"^\d{4,11}$",                                    # Solo un número
            r"(mi (cédula|id|identificación|número) (es|:)\s*\d{4,11})"
        ],
        "confidence": 0.93
    },
    {
        "intent": "order_update",
        "patterns": [
            r"(cambiar|actualizar|modificar).*(dirección|domicilio|entrega)"
        ],
        "confidence": 0.88
    }
]
```

**Lógica de evaluación:**

```
Para cada regla en HEURISTIC_RULES:
    Para cada pattern en regla.patterns:
        Si re.search(pattern, mensaje.lower()) → match
            Si regla.confidence >= 0.85:
                Retornar (intent=regla.intent, confidence=regla.confidence, source="heuristic")

Si ninguna regla alcanza umbral → pasar a Capa 2
```

### 5.3 Capa 2 — Clasificación con LLM

Solo se invoca si la heurística no clasificó el mensaje. Se usa un prompt estructurado con output JSON para evitar parsing complejo.

**System prompt del clasificador:**
```
Eres un clasificador de intenciones para un agente de atención al cliente de una tienda de electrónica.

Analiza el mensaje del usuario y responde ÚNICAMENTE con un JSON con esta estructura exacta:
{
  "intent": "<una de las intenciones válidas>",
  "confidence": <número entre 0.0 y 1.0>,
  "extracted_entities": {
    "budget": <número o null>,
    "product_type": "<string o null>",
    "order_id": "<string o null>",
    "product_id": "<string o null>",
    "use_case": "<string o null>"
  },
  "reasoning": "<explicación breve en una línea>"
}

Intenciones válidas: greeting, sales_consultation, order_tracking, order_update,
warranty_check, warranty_claim, identify_user, provide_registration_data,
out_of_scope, human_request

Historial reciente de la conversación:
{ultimos_3_mensajes}
```

### 5.4 Output del nodo

El nodo actualiza el estado con:

```python
{
    "intent": "sales_consultation",
    "intent_confidence": 0.87,
    "intent_source": "heuristic",  # o "llm"
    "extracted_entities": {
        "budget": 5000000,
        "product_type": "laptop",
        "use_case": "diseño gráfico"
    }
}
```

### 5.5 Manejo de `out_of_scope`

Si el intent es `out_of_scope` con cualquier nivel de confianza, el nodo marca directamente `final_response` con un mensaje estándar y el grafo va a `response_generator` sin pasar por otros nodos.

---

## 6. Nodo 2: User Resolver

**Responsabilidad:** Gestionar todo el ciclo de identificación y registro del usuario. Este nodo es stateful por naturaleza: puede necesitar múltiples turnos para completar el registro.

### 6.1 Máquina de estados del usuario

```
"unknown"
    │
    ├─── usuario provee ID → buscar en JSON
    │         ├─── encontrado   → "identified"
    │         └─── no encontrado → "new" (preguntar si desea registrarse)
    │
    ├─── usuario confirma registro → "registering"
    │         └─── recolectar campos faltantes → completar registration_buffer
    │                   └─── todos los campos válidos → guardar en JSON → "identified"
    │
    └─── usuario no identificado después de 3 turnos → escalar
```

### 6.2 Flujo detallado para usuario existente

1. El agente detecta que `user_status = "unknown"` y el intent no es un saludo → pide identificación.
2. Usuario responde con su número.
3. **Validación heurística (sin LLM):**
   - Aplicar regex `^\d{4,11}$` al número recibido.
   - Si falla → responder inmediatamente con error de formato, pedir de nuevo.
   - Si pasa → buscar en `users.json` por campo `identificacion`.
4. Si se encuentra → cargar `UserContext` completo en el estado.
5. Actualizar `user_status = "identified"`, `user_id = id_encontrado`.
6. Actualizar `session_memory.nombre_cliente` con el nombre del usuario.
7. Continuar con el intent original que el usuario tenía antes de la identificación (recuperar de `pending_intent`).

### 6.3 Flujo detallado para usuario nuevo

**Turno de detección:**
1. Búsqueda en JSON retorna vacío.
2. Marcar `user_status = "new"`.
3. Preguntar al usuario si desea registrarse.

**Turnos de recolección:**

El agente recolecta los datos en un orden natural conversacional, no como un formulario. Pide los campos en este orden: `identificacion` → `nombre_completo` → `telefono` → `correo`.

El estado `registration_buffer` acumula los campos confirmados:
```json
{
  "identificacion": "1023456789",
  "nombre_completo": "María García",
  "telefono": null,
  "correo": null
}
```

**Para cada campo recibido:**

1. El LLM extrae el valor del campo del texto libre del usuario (una llamada estructurada).
   - Ejemplo: el usuario dice "mi número es trescientos doce cuarenta y cinco..." → LLM extrae `"3124567890"`.
2. El valor extraído pasa por validación regex (sin LLM).
3. Si falla → pedir solo ese campo de nuevo, indicar el problema específico.
4. Si pasa → guardar en `registration_buffer`.
5. Pedir el siguiente campo faltante.

**Validaciones por campo:**

```python
FIELD_VALIDATORS = {
    "identificacion": {
        "regex": r"^\d{4,11}$",
        "error_msg": "La identificación debe tener entre 4 y 11 dígitos numéricos.",
        "extra_check": "not_exists_in_json"   # Verificar unicidad
    },
    "nombre_completo": {
        "regex": r"^[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]{1,100}$",
        "error_msg": "El nombre solo puede contener letras, espacios, tildes y ñ (máximo 100 caracteres)."
    },
    "telefono": {
        "regex": r"^[36]\d{9}$",
        "error_msg": "El teléfono debe tener exactamente 10 dígitos y comenzar en 3 o 6."
    },
    "correo": {
        "regex": r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$",
        "error_msg": "El correo no tiene un formato válido. Debe contener @ y un dominio."
    }
}
```

**Al completar todos los campos:**

1. Escribir el nuevo usuario en `users.json`.
2. Marcar `user_status = "identified"`.
3. Cargar `user_context` con los datos recién registrados.
4. Continuar con el intent original.

### 6.4 Extracción de campos con LLM

Para extraer valores de texto conversacional, se usa un prompt específico y liviano:

```
Extrae el valor del campo "{campo}" del siguiente texto del usuario.
Responde SOLO con el valor extraído en formato JSON: {"value": "<valor>"}
Si no puedes extraer el valor con certeza, responde: {"value": null}

Campo a extraer: telefono
Texto del usuario: "mi número de celular es el trescientos diez, dos millones cuatrocientos"
```

Esta llamada al LLM es la única en el flujo de extracción. La validación posterior es siempre regex.

### 6.5 Output del nodo

```python
# Usuario identificado exitosamente
{
    "user_id": "1023456789",
    "user_status": "identified",
    "user_context": { ... },
    "session_memory": {
        **state["session_memory"],
        "nombre_cliente": "María García"
    },
    "pending_intent": state["intent"]  # Conservar intent para retomarlo
}

# Usuario en proceso de registro (pide más datos)
{
    "user_status": "registering",
    "registration_buffer": { "identificacion": "1023456789", ... },
    "awaiting_input_for": "telefono",
    "final_response": "Perfecto, ya tengo tu nombre. ¿Cuál es tu número de celular?"
}

# Validación fallida
{
    "validation_errors": {
        "telefono": "El teléfono debe tener exactamente 10 dígitos y comenzar en 3 o 6."
    },
    "awaiting_input_for": "telefono",
    "final_response": "El número que ingresaste no es válido. El teléfono debe tener exactamente 10 dígitos y comenzar en 3 o 6. ¿Puedes ingresarlo de nuevo?"
}
```

---

## 7. Nodo 3: Memory Manager

**Responsabilidad:** Sincronizar la memoria de sesión entre Redis y el estado del grafo. Actualiza el contexto acumulativo con información del mensaje actual.

### 7.1 Operaciones del nodo

**Lectura desde Redis (inicio del nodo):**
```
HGETALL session:{session_id}:memory
```

Si existe → merge con `state["session_memory"]` (Redis tiene prioridad sobre el estado en memoria, ya que es la fuente de verdad entre turnos).

**Actualización de campos de memoria:**

El nodo analiza el mensaje actual y los `extracted_entities` del intent_classifier para actualizar la memoria:

```python
# Actualizar presupuesto si se mencionó
if "budget" in state["extracted_entities"] and state["extracted_entities"]["budget"]:
    session_memory["presupuesto_mencionado"] = state["extracted_entities"]["budget"]

# Actualizar categoría de interés
if "product_type" in state["extracted_entities"] and state["extracted_entities"]["product_type"]:
    session_memory["categoria_interes"] = state["extracted_entities"]["product_type"]

# Actualizar use_case como preferencia
if "use_case" in state["extracted_entities"] and state["extracted_entities"]["use_case"]:
    if state["extracted_entities"]["use_case"] not in session_memory["preferencias"]:
        session_memory["preferencias"].append(state["extracted_entities"]["use_case"])

# Agregar productos vistos si viene del tool_result anterior
if state.get("tool_result") and state["tool_result"].get("products"):
    for p in state["tool_result"]["products"]:
        if p["id"] not in session_memory["productos_vistos"]:
            session_memory["productos_vistos"].append(p["id"])
```

**Reseteo de campos de turno:**

```python
# Campos que no persisten entre turnos
state_updates = {
    "tool_to_execute": None,
    "tool_input": {},
    "tool_result": None,
    "tool_execution_count": 0,
    "validation_errors": {},
    "final_response": None
}
```

**Escritura en Redis (fin del nodo):**
```
HSET session:{session_id}:memory <campos_actualizados>
EXPIRE session:{session_id}:memory 1800
```

### 7.2 Output del nodo

```python
{
    "session_memory": {
        "nombre_cliente": "María García",
        "presupuesto_mencionado": 5000000,
        "productos_vistos": ["PROD-001", "PROD-003"],
        "pedido_activo": null,
        "preferencias": ["diseño gráfico", "portabilidad"],
        "categoria_interes": "laptop"
    },
    "tool_to_execute": None,
    "tool_result": None
}
```

---

## 8. Nodo 4: Tool Decider

**Responsabilidad:** Decidir si la solicitud puede responderse con información ya disponible en el estado/memoria, o si requiere invocar una herramienta externa. Minimizar llamadas innecesarias a herramientas.

### 8.1 Árbol de decisión heurístico

**Paso 1 — ¿La respuesta está en la memoria de sesión?**

```
SI el intent es "sales_consultation" Y hay productos_vistos en session_memory
Y el mensaje es sobre los mismos productos ya consultados (ej: "¿y cuál de esos es mejor?"):
    → Responder directamente con la información ya en estado. No invocar herramienta.

SI el intent es "order_tracking" Y pedido_activo en session_memory
Y el mensaje es un seguimiento del mismo pedido (ej: "¿y ya cambió el estado?"):
    → Marcar tool_to_execute = "get_order_status" con el pedido_activo conocido (el dato puede haber cambiado)
```

**Paso 2 — ¿Faltan datos para invocar la herramienta?**

```
SI intent = "order_tracking" Y no hay order_id en extracted_entities Y no hay pedido_activo en memoria:
    → NO invocar herramienta
    → Marcar awaiting_input_for = "order_id"
    → Ir directo a response_generator pidiendo el dato

SI intent = "warranty_claim" Y no hay product_id:
    → NO invocar herramienta
    → Marcar awaiting_input_for = "product_id"
    → Ir directo a response_generator

SI intent = "order_update" Y no hay nueva_direccion:
    → NO invocar herramienta
    → Marcar awaiting_input_for = "nueva_direccion"
```

**Paso 3 — Mapear intent a herramienta**

```python
INTENT_TO_TOOL = {
    "sales_consultation": {
        "tool": "search_catalog",
        "required_params": [],          # Puede buscar sin parámetros fijos
        "optional_params": ["budget", "product_type", "use_case", "preferences"]
    },
    "order_tracking": {
        "tool": "get_order_status",
        "required_params": ["order_id"],
        "optional_params": ["user_id"]
    },
    "order_update": {
        "tool": "update_delivery_address",
        "required_params": ["order_id", "nueva_direccion"],
        "optional_params": []
    },
    "warranty_check": {
        "tool": "check_warranty",
        "required_params": ["product_id"],
        "optional_params": ["user_id"]
    },
    "warranty_claim": {
        "tool": "create_warranty_ticket",
        "required_params": ["product_id", "problema_descripcion"],
        "optional_params": ["user_id"]
    }
}
```

**Paso 4 — Construir el tool_input**

Ensamblar los parámetros de la herramienta combinando:
- `extracted_entities` del intent_classifier
- `session_memory` (presupuesto, preferencias, pedido_activo)
- `user_context` (user_id, historial)

### 8.2 Casos especiales

**Comparación de productos:**

Si el intent es `sales_consultation` y el mensaje contiene palabras como "comparar", "diferencia", "cuál es mejor entre", Y hay al menos 2 productos en `productos_vistos`:
→ Usar herramienta `compare_products` en lugar de `search_catalog`.

**Consulta de catálogo sin filtros:**

Si no hay `budget` ni `product_type` claro → invocar `search_catalog` de todas formas con los parámetros parciales disponibles. El LLM en `response_generator` manejará la respuesta vaga.

### 8.3 Output del nodo

```python
# Herramienta necesaria
{
    "tool_to_execute": "search_catalog",
    "tool_input": {
        "query": "laptop diseño gráfico",
        "budget_max": 5000000,
        "product_type": "laptop",
        "use_cases": ["diseño gráfico"],
        "preferences": ["portabilidad"]
    }
}

# Sin herramienta necesaria (respuesta directa)
{
    "tool_to_execute": None,
    "awaiting_input_for": "order_id",
    "final_response": None  # response_generator generará la respuesta
}
```

---

## 9. Nodo 5: Tool Executor

**Responsabilidad:** Ejecutar la herramienta seleccionada por `tool_decider` y normalizar su resultado para que `response_generator` pueda usarlo directamente.

### 9.1 Dispatcher de herramientas

```python
TOOL_REGISTRY = {
    "search_catalog": search_catalog_tool,
    "compare_products": compare_products_tool,
    "get_order_status": get_order_status_tool,
    "update_delivery_address": update_delivery_address_tool,
    "check_warranty": check_warranty_tool,
    "create_warranty_ticket": create_warranty_ticket_tool
}

def execute_tool(tool_name: str, tool_input: dict) -> dict:
    if tool_name not in TOOL_REGISTRY:
        return {"error": f"Herramienta {tool_name} no encontrada", "data": None}
    try:
        result = TOOL_REGISTRY[tool_name](**tool_input)
        return {"error": None, "data": result}
    except Exception as e:
        return {"error": str(e), "data": None}
```

### 9.2 Manejo de errores de herramienta

Si la herramienta retorna error:
- Si es el primer intento (`tool_execution_count < 2`) → marcar `tool_execution_count += 1` y reintentar con parámetros simplificados.
- Si es el segundo intento → marcar `requires_escalation = True` con razón `"tool_failure"`.

### 9.3 Caché de resultados en Redis

Para herramientas cuyo resultado no cambia frecuentemente:

```
Clave: tool_cache:{tool_name}:{hash(tool_input)}
TTL: 
  - search_catalog → 300 segundos (5 min, el catálogo no cambia en tiempo real)
  - get_order_status → 30 segundos (cambia más seguido)
  - check_warranty → 300 segundos
  - compare_products → 300 segundos
  - create_warranty_ticket → sin caché (operación de escritura)
  - update_delivery_address → sin caché (operación de escritura)
```

**Flujo con caché:**
1. Calcular `cache_key = f"tool_cache:{tool_name}:{md5(json.dumps(tool_input, sort_keys=True))}"`
2. `GET cache_key` en Redis.
3. Si existe → retornar el resultado cacheado sin ejecutar la herramienta.
4. Si no existe → ejecutar herramienta, guardar resultado en Redis con TTL correspondiente.

### 9.4 Output del nodo

```python
{
    "tool_result": {
        "error": None,
        "data": {
            "products": [
                {
                    "id": "PROD-001",
                    "nombre": "MacBook Pro 14",
                    "precio": 8500000,
                    "precio_display": "$8.500.000",
                    "specs": { ... },
                    "disponible": True,
                    "match_score": 0.94
                }
            ],
            "total_found": 5,
            "filtered_by": ["budget_max: 5000000", "category: laptop"]
        }
    },
    "tool_execution_count": 1,
    "session_memory": {
        **state["session_memory"],
        "productos_vistos": ["PROD-001", "PROD-002", "PROD-003"]
    }
}
```

---

## 10. Nodo 6: Escalation Detector

**Responsabilidad:** Detectar condiciones que requieran transferir la conversación a un humano. La detección es mayoritariamente heurística.

### 10.1 Condiciones de escalación (evaluadas en orden)

**Escalación inmediata (sin contar turnos):**

```python
IMMEDIATE_ESCALATION_TRIGGERS = [
    # El usuario lo pide explícitamente
    (lambda s: s["intent"] == "human_request", "solicitud_usuario"),
    
    # La herramienta falló dos veces
    (lambda s: s["tool_execution_count"] >= 2 and s["tool_result"]["error"], "fallo_herramienta"),
    
    # Garantía con daño físico evidente (detectado en la descripción)
    (lambda s: s["intent"] == "warranty_claim" and _has_physical_damage_keywords(s["current_message"]), "daño_fisico"),
]

def _has_physical_damage_keywords(message: str) -> bool:
    keywords = ["golpe", "caída", "mojado", "agua", "roto", "quebrado", "aplastado", "quemado"]
    return any(k in message.lower() for k in keywords)
```

**Escalación por acumulación:**

```python
# Si hay más de 4 turnos sin resolver el mismo intent
if state["turns_without_resolution"] >= 4:
    return True, "loop_sin_resolucion"

# Si el usuario expresó frustración en los últimos 2 mensajes
FRUSTRATION_KEYWORDS = [
    "no sirve", "qué malo", "terrible", "pésimo", "nunca funciona",
    "ya me cansé", "devolución", "queja", "denunciar", "inútil"
]
recent_messages = [m["content"] for m in state["messages"][-4:] if m["role"] == "user"]
frustration_count = sum(
    1 for msg in recent_messages
    if any(k in msg.lower() for k in FRUSTRATION_KEYWORDS)
)
if frustration_count >= 2:
    return True, "frustracion_usuario"
```

### 10.2 Actualización del contador de turnos sin resolución

```python
# Se incrementa si el intent sigue siendo el mismo que el turno anterior
# y no hubo un tool_result exitoso
if (state["pending_intent"] == state["intent"] and
    (not state["tool_result"] or state["tool_result"]["error"])):
    turns_without_resolution = state["turns_without_resolution"] + 1
else:
    turns_without_resolution = 0  # Resetear si hubo progreso
```

### 10.3 Output del nodo

```python
# Sin escalación
{
    "requires_escalation": False,
    "turns_without_resolution": 1
}

# Con escalación
{
    "requires_escalation": True,
    "escalation_reason": "solicitud_usuario",
    "response_type": "escalation"
}
```

---

## 11. Nodo 7: Response Generator

**Responsabilidad:** Generar la respuesta final en lenguaje natural. Es el único nodo que siempre llama al LLM. Recibe el estado completo y produce la respuesta que verá el usuario.

### 11.1 System prompt del agente

```
Eres un agente de atención al cliente de TechStore, una tienda especializada en
electrónica. Tu nombre es Alex.

PERSONALIDAD:
- Amigable, profesional y conciso.
- Adaptas el tono según el cliente: más formal con clientes nuevos,
  más cercano con clientes frecuentes.
- Nunca inventas precios, fechas, stocks ni datos técnicos.
  Si no tienes la información, lo dices claramente.
- Nunca dices "como IA" o "como modelo de lenguaje".

REGLAS ESTRICTAS:
- Si tienes resultados de herramientas en el contexto, úsalos. No improvises datos.
- Si necesitas un dato que no tienes, pídelo de forma natural.
- Si el caso requiere escalación, informa al cliente con empatía y proporciona
  el número de ticket si existe.
- Máximo 3 productos en una recomendación inicial. Si el usuario quiere ver más, los muestras.
- Las respuestas deben ser concisas. Máximo 200 palabras salvo comparativas detalladas.

CONTEXTO ACTUAL:
- Cliente: {nombre_cliente}
- Estado: {user_status}
- Intención detectada: {intent}
- Memoria de sesión: {session_memory_json}
```

### 11.2 Construcción del prompt por intent

El nodo construye el mensaje de usuario del LLM concatenando:

```
[system_prompt con variables llenadas]

[historial de conversación: últimos N mensajes]

[CONTEXTO DE HERRAMIENTA si existe]:
La herramienta {tool_name} retornó los siguientes datos:
{tool_result_json}

Basándote en esta información, responde al cliente de forma natural.
```

El historial se trunca a los últimos **8 mensajes** para controlar el tamaño del contexto. Si hay más historia relevante, se resume en el `session_memory`.

### 11.3 Casos especiales de respuesta

**Caso: Respuesta con productos (sales_consultation exitoso):**
- El LLM genera la respuesta textual.
- El nodo adicionalmente serializa `tool_result.data.products` en `response_metadata`.
- El `response_type` se marca como `"product_cards"`.
- El frontend renderiza cards visuales además del texto.

**Caso: Escalación:**
- El LLM recibe en el prompt la razón de escalación.
- Genera un mensaje empático explicando la transferencia.
- Si existe un `ticket_id` en `tool_result` → lo incluye en la respuesta.
- `response_type = "escalation"`.

**Caso: Error de herramienta:**
- El LLM es informado de que la herramienta no pudo ejecutarse.
- Genera una respuesta alternativa o pide datos adicionales.
- No inventa la información que la herramienta debía proveer.

**Caso: Awaiting input:**
- El estado tiene `awaiting_input_for` definido.
- El LLM genera una pregunta específica para ese campo.
- La respuesta se mantiene corta y directa.

### 11.4 Post-procesamiento de la respuesta

Antes de retornar, el nodo:
1. Agrega el mensaje del asistente al historial: `messages.append({"role": "assistant", "content": response})`.
2. Incrementa `turn_number`.
3. Actualiza `pending_intent = None` si el intent fue resuelto.
4. Actualiza `pending_intent = state["intent"]` si el intent sigue abierto.

### 11.5 Output del nodo

```python
{
    "final_response": "¡Hola María! Encontré tres laptops perfectas para diseño gráfico dentro de tu presupuesto de $5 millones...",
    "response_type": "product_cards",
    "response_metadata": {
        "products": [
            { "id": "PROD-002", "nombre": "Dell XPS 15", "precio": 4800000, ... },
            { "id": "PROD-004", "nombre": "ASUS ProArt", "precio": 4500000, ... },
            { "id": "PROD-007", "nombre": "HP Spectre x360", "precio": 4990000, ... }
        ]
    },
    "messages": [
        ...historial_previo,
        {"role": "assistant", "content": "¡Hola María! Encontré tres laptops..."}
    ],
    "pending_intent": "sales_consultation",
    "turn_number": 4
}
```

---

## 12. Herramientas Mock

Todas las herramientas son funciones Python con datos hardcoded. Deben comportarse como si llamaran a una API real: retornar estructuras coherentes, incluir campos de error, simular latencia mínima.

### 12.1 search_catalog

```python
def search_catalog_tool(
    query: str,
    budget_max: Optional[int] = None,
    product_type: Optional[str] = None,
    use_cases: Optional[List[str]] = None,
    preferences: Optional[List[str]] = None,
    limit: int = 5
) -> dict:
    """
    Busca productos en el catálogo.
    En producción: buscaría en Qdrant con filtros de metadata + vector search.
    En mock: filtra sobre una lista hardcoded.
    """
```

**Datos mock incluidos (mínimo 15 productos):**
- 4 laptops (rango: $2M - $12M)
- 4 celulares (rango: $800K - $5M)
- 3 televisores (rango: $1.5M - $8M)
- 4 accesorios (rango: $50K - $800K)

**Retorno:**
```json
{
  "products": [...],
  "total_found": 3,
  "filtered_by": ["budget_max: 5000000", "product_type: laptop"],
  "search_query": "laptop diseño gráfico"
}
```

### 12.2 compare_products

```python
def compare_products_tool(product_ids: List[str]) -> dict:
    """
    Compara entre 2 y 4 productos por sus especificaciones clave.
    """
```

**Retorno:**
```json
{
  "comparison": {
    "products": ["PROD-001", "PROD-002"],
    "specs_compared": {
      "precio": {"PROD-001": 8500000, "PROD-002": 4800000},
      "ram_gb": {"PROD-001": 18, "PROD-002": 16},
      "procesador": {"PROD-001": "M3 Pro", "PROD-002": "Intel i7-13700H"},
      "pantalla_pulgadas": {"PROD-001": 14.2, "PROD-002": 15.6},
      "peso_kg": {"PROD-001": 1.6, "PROD-002": 1.86}
    },
    "recommendation": "PROD-002"  # Mejor relación calidad-precio para el presupuesto
  }
}
```

### 12.3 get_order_status

```python
def get_order_status_tool(
    order_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> dict:
    """
    Retorna el estado de un pedido. Puede buscar por order_id o por user_id
    (retorna el último pedido del usuario).
    """
```

**Retorno:**
```json
{
  "order": {
    "id": "ORD-001",
    "estado": "en_camino",
    "estado_display": "En camino",
    "producto": "MacBook Pro 14",
    "fecha_pedido": "2024-01-10",
    "fecha_estimada_entrega": "2024-01-17",
    "direccion_entrega": "Calle 80 #45-23, Medellín",
    "transportadora": "Servientrega",
    "numero_guia": "SRV-9876543210",
    "historial": [
      {"estado": "confirmado", "fecha": "2024-01-10", "hora": "10:30"},
      {"estado": "en_bodega", "fecha": "2024-01-12", "hora": "08:15"},
      {"estado": "en_camino", "fecha": "2024-01-15", "hora": "07:00"}
    ]
  }
}
```

**Estados posibles:** `confirmado` | `en_preparacion` | `en_bodega` | `en_camino` | `entregado` | `cancelado`

### 12.4 update_delivery_address

```python
def update_delivery_address_tool(
    order_id: str,
    nueva_direccion: str,
    user_id: Optional[str] = None
) -> dict:
```

**Validación mock:** Solo permite actualizar si el estado es `confirmado` o `en_preparacion`.

**Retorno:**
```json
{
  "success": true,
  "order_id": "ORD-001",
  "direccion_anterior": "Calle 80 #45-23, Medellín",
  "direccion_nueva": "Carrera 50 #90-12, Medellín",
  "mensaje": "La dirección de entrega fue actualizada exitosamente."
}
```

### 12.5 check_warranty

```python
def check_warranty_tool(
    product_id: Optional[str] = None,
    order_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> dict:
```

**Retorno:**
```json
{
  "warranty": {
    "product_id": "PROD-001",
    "product_name": "MacBook Pro 14",
    "fecha_compra": "2023-07-15",
    "fecha_vencimiento_garantia": "2024-07-15",
    "vigente": true,
    "dias_restantes": 182,
    "tipo_garantia": "fabricante",
    "cobertura": ["defectos de fábrica", "fallas de hardware"],
    "no_cubre": ["daños físicos", "daños por líquidos", "mal uso"]
  }
}
```

### 12.6 create_warranty_ticket

```python
def create_warranty_ticket_tool(
    product_id: str,
    problema_descripcion: str,
    user_id: Optional[str] = None,
    requiere_recogida: bool = False
) -> dict:
```

**Retorno:**
```json
{
  "ticket": {
    "id": "GAR-2024-0042",
    "estado": "abierto",
    "product_id": "PROD-001",
    "product_name": "MacBook Pro 14",
    "problema": "El televisor no enciende",
    "fecha_creacion": "2024-01-15T10:30:00Z",
    "tiempo_respuesta_estimado": "24-48 horas hábiles",
    "proximos_pasos": "Un técnico se comunicará contigo para coordinar la revisión.",
    "requiere_escalacion": false
  }
}
```

Si el problema mencionado incluye palabras clave de daño físico → `requiere_escalacion: true`.

---

## 13. Gestión de Usuarios (JSON)

### 13.1 Estructura del archivo users.json

```json
{
  "version": "1.0",
  "last_updated": "2024-01-15T10:00:00Z",
  "users": [
    {
      "identificacion": "1023456789",
      "nombre_completo": "María García López",
      "telefono": "3001234567",
      "correo": "maria.garcia@email.com",
      "tipo": "frecuente",
      "fecha_registro": "2023-05-10T09:00:00Z",
      "pedidos": ["ORD-001", "ORD-003"],
      "historial_garantias": ["GAR-2023-0015"],
      "preferencias_registradas": ["laptops", "accesorios"]
    },
    {
      "identificacion": "9876543",
      "nombre_completo": "Carlos Mendoza",
      "telefono": "3109876543",
      "correo": "carlos.m@correo.co",
      "tipo": "nuevo",
      "fecha_registro": "2024-01-14T14:30:00Z",
      "pedidos": [],
      "historial_garantias": [],
      "preferencias_registradas": []
    }
  ]
}
```

### 13.2 Operaciones sobre el JSON

Se implementa una clase `UserRepository` que encapsula todas las operaciones:

```python
class UserRepository:
    def find_by_id(self, identificacion: str) -> Optional[dict]
    def exists(self, identificacion: str) -> bool
    def create(self, user_data: dict) -> dict
    def update_orders(self, identificacion: str, order_id: str) -> None
    def update_warranties(self, identificacion: str, ticket_id: str) -> None
```

El archivo se lee en memoria al iniciar el servicio y se escribe a disco solo cuando hay cambios (registro de usuario, actualización de pedidos). Se usa un lock de archivo para evitar escrituras concurrentes.

---

## 14. Base de Conocimiento Vectorial — Qdrant

### 14.1 Colección: `productos`

**Configuración:**
```python
COLLECTION_CONFIG = {
    "collection_name": "productos",
    "vectors_config": {
        "size": 1536,        # Dimensión de text-embedding-3-small (OpenAI)
                             # O 768 para multilingual-e5-base (local)
        "distance": "Cosine"
    }
}
```

**Texto a vectorizar por producto:**
```
{nombre} - {descripcion_corta}. {categoria} marca {marca}.
Procesador: {procesador}. RAM: {ram_gb}GB. Almacenamiento: {almacenamiento_gb}GB.
Ideal para: {usos_recomendados}. Características: {caracteristicas_clave}.
```

**Schema del payload:**
```json
{
  "id": "PROD-001",
  "nombre": "MacBook Pro 14",
  "categoria": "computadores",
  "subcategoria": "laptop",
  "marca": "Apple",
  "precio": 8500000,
  "precio_display": "$8.500.000",
  "stock": 12,
  "disponible": true,
  "specs": {
    "procesador": "Apple M3 Pro",
    "ram_gb": 18,
    "almacenamiento_gb": 512,
    "pantalla_pulgadas": 14.2,
    "peso_kg": 1.6,
    "bateria_horas": 18,
    "sistema_operativo": "macOS"
  },
  "usos_recomendados": ["diseño gráfico", "video", "programación", "productividad"],
  "tags": ["profesional", "premium", "portátil", "apple silicon"],
  "garantia_meses": 12,
  "score_popularidad": 0.92,
  "imagen_url": "/products/macbook-pro-14.jpg"
}
```

### 14.2 Estrategia de búsqueda (implementación mock)

En el mock, `search_catalog_tool` simula la búsqueda en Qdrant así:

**Etapa 1 — Filtro por metadata (heurístico, sin embedding):**
```python
# Filtrar por precio
productos_filtrados = [p for p in CATALOG if p["precio"] <= budget_max]

# Filtrar por categoría/subcategoría
if product_type:
    productos_filtrados = [
        p for p in productos_filtrados
        if product_type.lower() in p["subcategoria"] or product_type.lower() in p["categoria"]
    ]

# Solo productos con stock
productos_filtrados = [p for p in productos_filtrados if p["disponible"]]
```

**Etapa 2 — Scoring semántico simulado (heurístico):**
```python
def score_product(product: dict, use_cases: List[str], preferences: List[str]) -> float:
    score = 0.0
    # Coincidencia de usos
    for use in use_cases:
        if any(use.lower() in u.lower() for u in product["usos_recomendados"]):
            score += 0.3
    # Coincidencia de tags/preferencias
    for pref in preferences:
        if any(pref.lower() in t.lower() for t in product["tags"]):
            score += 0.2
    # Popularidad base
    score += product["score_popularidad"] * 0.3
    return min(score, 1.0)
```

**Etapa 3 — Ordenar y limitar:**
```python
productos_filtrados.sort(key=lambda p: score_product(p, use_cases, preferences), reverse=True)
return productos_filtrados[:limit]
```

---

## 15. Flujo de Sesión Completo — Redis

### 15.1 Claves Redis utilizadas

| Clave | Tipo | TTL | Contenido |
|-------|------|-----|-----------|
| `session:{sid}:state` | String (JSON) | 1800s | Estado completo del agente |
| `session:{sid}:memory` | Hash | 1800s | session_memory del agente |
| `session:{sid}:messages` | List | 1800s | Historial de mensajes |
| `stream:{sid}` | PubSub Channel | — | Canal de streaming de tokens |
| `queue:agent:jobs` | List | — | Cola de trabajos del worker |
| `tool_cache:{tool}:{hash}` | String (JSON) | Variable | Caché de resultados |
| `ratelimit:{user_id}` | String (int) | 60s | Contador de rate limiting |

### 15.2 Secuencia completa de un turno

```
1. [Frontend] POST /chat/message → FastAPI

2. [FastAPI]
   a. GET session:{sid}:state → cargar estado previo
   b. Resolver usuario si hay user_id en el request
   c. Construir InitialAgentState
   d. SET session:{sid}:state <nuevo_estado>
   e. RPUSH queue:agent:jobs <job>
   f. Retornar HTTP 202 Accepted

3. [Frontend] GET /chat/stream/{sid} → abrir SSE

4. [FastAPI SSE Handler]
   a. SUBSCRIBE stream:{sid}
   b. Por cada mensaje en el canal → enviar como data: SSE

5. [Worker]
   a. BLPOP queue:agent:jobs → obtener job
   b. Invocar graph.stream(initial_state)
   c. Por cada chunk del grafo → PUBLISH stream:{sid} <chunk>
   d. Al finalizar → persistir estado final en Redis
   e. PUBLISH stream:{sid} {"type": "end"}

6. [Frontend]
   a. Recibe tokens → renderiza en tiempo real
   b. Al recibir {"type": "end"} → cerrar SSE
   c. Si recibe {"type": "metadata"} → renderizar product cards
```

---

## 16. Escenarios Mínimos

### 16.1 Escenario 1 — Venta consultiva

**Flujo esperado:**

```
Usuario: "Necesito un portátil para diseño gráfico por menos de 5 millones"

[intent_classifier]
  → Heurística: match "necesito" + "portátil" → sales_consultation (0.87)
  → Entidades: budget=5000000, product_type="laptop", use_case="diseño gráfico"

[user_resolver]
  → user_status = "unknown" → preguntar identificación
  → Usuario responde con cédula → validar regex → buscar en JSON → identified

[memory_manager]
  → Guardar presupuesto: 5000000, categoria: "laptop", preferencias: ["diseño gráfico"]

[tool_decider]
  → intent = sales_consultation, tiene budget y use_case → search_catalog
  → tool_input = {budget_max: 5000000, product_type: "laptop", use_cases: ["diseño gráfico"]}

[tool_executor]
  → Verificar caché → miss → ejecutar search_catalog → 3 productos encontrados
  → Guardar en caché 300s

[escalation_detector]
  → Sin triggers → continuar

[response_generator]
  → Generar respuesta con los 3 productos
  → response_type = "product_cards"
  → Renderizar cards en el frontend
```

**Turno de comparación (continuación):**

```
Usuario: "¿Cuál de esas es mejor para Photoshop y Premiere?"

[intent_classifier]
  → LLM (mensaje ambiguo sin keywords claras)
  → intent = sales_consultation, use_case = ["Photoshop", "Premiere"]

[memory_manager]
  → productos_vistos tiene 3 IDs → actualizar preferencias

[tool_decider]
  → Hay "mejor" en el mensaje + múltiples productos en memoria → compare_products
  → tool_input = {product_ids: ["PROD-X", "PROD-Y", "PROD-Z"]}

[response_generator]
  → Explicar la comparación y justificar la recomendación
```

### 16.2 Escenario 2 — Seguimiento de pedido

**Flujo esperado:**

```
Usuario: "Quiero saber dónde está mi pedido"

[intent_classifier]
  → Heurística: "mi pedido" → order_tracking (0.90)
  → Entidades: order_id = null (no mencionado)

[user_resolver]
  → Si no identificado → pedir identificación primero
  → Si identificado → continuar

[tool_decider]
  → order_id = null, pero user_id disponible
  → Usar user_id para buscar último pedido del usuario
  → tool_input = {user_id: "1023456789"}

[tool_executor]
  → get_order_status(user_id="1023456789")
  → Retorna último pedido del usuario

[memory_manager]
  → pedido_activo = "ORD-001"

[response_generator]
  → "Tu pedido ORD-001 está en camino. Número de guía: SRV-9876543210..."
```

### 16.3 Escenario 3 — Gestión de garantía

**Flujo esperado:**

```
Usuario: "Mi televisor dejó de encender y tiene garantía"

[intent_classifier]
  → Heurística: "dejó de encender" + "garantía" → warranty_claim (0.90)

[user_resolver]
  → Si no identificado → pedir identificación

[tool_decider]
  → warranty_claim, necesita product_id
  → product_id no disponible → awaiting_input_for = "product_id"

[response_generator]
  → "Lo siento, veo que tu televisor está fallando. Para verificar la garantía,
     ¿podrías indicarme el número de serie o el ID del producto? Lo encuentras
     en la factura de compra o en la parte trasera del televisor."

Usuario: "El número es PROD-TV-Samsung-4K"

[tool_decider]
  → Ya tiene product_id → check_warranty primero

[tool_executor]
  → check_warranty(product_id="PROD-TV-Samsung-4K")
  → vigente: true, dias_restantes: 280

[tool_decider] (segunda herramienta en el mismo turno)
  → Garantía vigente + hay problema descrito → create_warranty_ticket

[tool_executor]
  → create_warranty_ticket(product_id=..., problema="No enciende")
  → ticket: GAR-2024-0042, requiere_escalacion: false

[escalation_detector]
  → No hay daño físico en el mensaje → sin escalación

[response_generator]
  → "Tu televisor tiene garantía vigente hasta julio 2024. He creado el ticket
     GAR-2024-0042. Un técnico te contactará en 24-48 horas hábiles."
```

**Variante con daño físico:**

```
Usuario: "Se me cayó el televisor y ya no enciende"

[escalation_detector]
  → "se me cayó" → _has_physical_damage_keywords → True
  → requires_escalation = True, reason = "daño_fisico"

[response_generator] (modo escalación)
  → "Entiendo que tu televisor sufrió una caída. Desafortunadamente los daños
     físicos no están cubiertos por la garantía de fábrica. Para evaluar
     opciones de reparación, te voy a conectar con uno de nuestros asesores.
     Ticket de soporte: GAR-2024-0043."
```

---

## 17. Contratos de Datos entre Capas

### 17.1 FastAPI → LangGraph

El `InitialAgentState` es el único contrato. No hay otro mecanismo de comunicación.

### 17.2 LangGraph → Redis (persistencia)

Al finalizar cada turno, el worker persiste:

```python
redis.set(f"session:{sid}:state", json.dumps(final_state), ex=1800)
redis.hset(f"session:{sid}:memory", mapping=final_state["session_memory"])
redis.rpush(f"session:{sid}:messages", json.dumps({
    "role": "assistant",
    "content": final_state["final_response"],
    "timestamp": datetime.utcnow().isoformat()
}))
```

### 17.3 LangGraph → Frontend (SSE)

Los eventos SSE tienen estos tipos:

```typescript
type SSEEvent =
  | { type: "token"; content: string }
  | { type: "metadata"; response_type: string; data: any }
  | { type: "error"; message: string }
  | { type: "end" };
```

El frontend acumula tokens hasta recibir `"end"`, luego procesa `"metadata"` para renderizar componentes adicionales.

---

## 18. Observabilidad con LangSmith

### 18.1 Configuración

```python
# Variables de entorno requeridas
LANGCHAIN_API_KEY=<key>
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=retail-agent-prod  # o retail-agent-dev
```

### 18.2 Métricas clave a monitorear

| Métrica | Cómo medirla | Umbral de alerta |
|---------|--------------|-----------------|
| Tasa de clasificación heurística | `intent_source = "heuristic"` / total | < 60% sugiere ajustar reglas |
| Latencia por nodo | Automático en LangSmith | > 3s en cualquier nodo |
| Tasa de escalación | `requires_escalation = True` / total | > 15% |
| Tasa de errores de herramienta | `tool_result.error != null` / total | > 5% |
| Turnos promedio hasta resolución | `turn_number` cuando `pending_intent` se limpia | > 4 |
| Tasa de registro exitoso | Usuarios creados / flujos de registro iniciados | < 80% |

### 18.3 Tags por traza

Cada traza en LangSmith debe tener estos metadata para facilitar filtrado:

```python
with langsmith_client.trace(
    name=f"agent_turn_{state['turn_number']}",
    tags=[
        f"intent:{state['intent']}",
        f"intent_source:{state['intent_source']}",
        f"user_status:{state['user_status']}",
        f"channel:{state['channel']}",
        f"escalation:{state['requires_escalation']}"
    ],
    metadata={
        "session_id": state["session_id"],
        "turn_number": state["turn_number"]
    }
):
    # Ejecución del nodo
```

---

*Fin de la especificación. Versión 1.0.0*