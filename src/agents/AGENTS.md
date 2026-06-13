# AGENTS - src/agents

## Objetivo

Este módulo implementa el agente inteligente de atención al cliente usando **LangGraph**. El agente orquesta conversaciones, toma decisiones, ejecuta herramientas (skills) y mantiene estado conversacional a lo largo del flujo.

El diseño sigue el patrón **StateGraph** de LangGraph: estado inmutable, nodos puros, edges tipificadas, y ejecución determinística.

---

## Stack tecnológico

- **LangGraph** — orquestación de flujos de agentes (StateGraph)
- **LangChain** — herramientas, prompts, memory
- **Python 3.13+** — tipado strict con type hints
- **Pydantic** — validación de estado y contratos
- **pnpm** — mismo package manager que frontend (para consistency)

---

## Arquitectura LangGraph

### Conceptos fundamentales

**StateGraph:**
- Máquina de estados dirigida (DAG)
- Los nodos son funciones puras que transforman el estado
- Las edges definen transiciones condicionales
- El estado es **immutable** — cada nodo retorna el estado modificado

**State:**
- Estructura centralizada con todos los datos de la conversación
- Tipificada con Pydantic para validación automática
- Canales individuales que se actualizan por nodo

**Nodes:**
- Funciones que reciben estado y retornan estado
- Pueden ser síncronos, asíncronos, o llamadas a LLMs
- Reutilizables y testables en aislamiento

**Edges:**
- Transiciones entre nodos (condicionales o determinísticas)
- Pueden ser basadas en condiciones del estado
- Permiten loops, bifurcaciones, y fallbacks

---

## Estructura del módulo

```text
src/agents/
  AGENTS.md
  __init__.py
  agent.py                    # construcción de StateGraph
  state.py                    # definición de State (Pydantic)
  
  nodes/                      # funciones de nodo
    __init__.py
    router.py                 # nodo: enrutador de solicitudes
    chat.py                   # nodo: procesamiento conversacional
    tools.py                  # nodo: ejecución de skills/herramientas
    fallback.py               # nodo: manejo de errores/fallback
  
  skills/                     # wrappers locales de skills
    __init__.py
    loader.py                 # carga dinámica desde .github/skills
    catalog.py                # registro de skills disponibles
  
  memory/                     # gestión de historial conversacional
    __init__.py
    buffer.py                 # buffer de mensajes (rolling window)
    summarizer.py             # resumen de contexto largo
  
  prompts/                    # templates de prompts
    __init__.py
    system_prompt.txt         # instrucciones del agente
    routing_prompt.txt        # criterios de enrutamiento
  
  utils/                      # utilidades internas
    __init__.py
    validators.py             # validación de entrada/salida
    formatters.py             # transformación de datos
```

---

## State (src/agents/state.py)

Definición centralizada de todo lo que el agente mantiene.

### Principios

- **Tipificado** — todos los campos con type hints
- **Validado** — usar Pydantic con validators
- **Inmutable** — cada nodo retorna copia modificada
- **Canales** — cada campo es un canal que puede actualizarse independientemente

### Estructura esperada

```python
from typing import Literal
from pydantic import BaseModel, Field

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    timestamp: datetime

class AgentState(BaseModel):
    """Estado conversacional centralizado del agente."""
    
    # Conversación
    messages: list[Message] = Field(default_factory=list, description="Historial de mensajes")
    user_id: str = Field(description="ID único del cliente")
    session_id: str = Field(description="ID de sesión conversacional")
    
    # Contexto
    context: dict = Field(default_factory=dict, description="Contexto del cliente (histórico, preferencias)")
    current_intent: str = Field(default="", description="Intención detectada (chat, soporte, compra, etc.)")
    confidence: float = Field(default=0.0, description="Confianza en la intención detectada")
    
    # Ejecución
    next_node: str = Field(default="router", description="Próximo nodo a ejecutar")
    skill_queue: list[str] = Field(default_factory=list, description="Skills pendientes por ejecutar")
    skill_results: dict = Field(default_factory=dict, description="Resultados de skills ejecutadas")
    
    # Manejo de errores
    error_count: int = Field(default=0, description="Contador de errores consecutivos")
    last_error: str | None = Field(default=None, description="Último error registrado")
    
    # Metadata
    step_count: int = Field(default=0, description="Contador de pasos ejecutados")
    metadata: dict = Field(default_factory=dict, description="Metadata adicional por paso")
```

---

## Nodes (src/agents/nodes/)

Funciones puras que procesan el estado.

### Principios de nodos

1. **Entrada:** reciben `state: AgentState`
2. **Lógica:** procesan, transforman, llaman servicios
3. **Salida:** retornan diccionario con claves actualizadas
4. **Puro:** sin side-effects globales (excepto logging)
5. **Tipificado:** con type hints en entrada/salida

### Ejemplo: Nodo Router

```python
# src/agents/nodes/router.py
from typing import Literal
from src.agents.state import AgentState
from src.core.llm import get_llm

async def router_node(state: AgentState) -> dict:
    """
    Enruta la solicitud del usuario a una de las capabilities del agente:
    - "chat": conversación general, recomendaciones
    - "support": soporte técnico, devoluciones
    - "purchase": asistencia en compra
    - "escalate": derivación a humano
    """
    
    # Extrae último mensaje del usuario
    user_message = state.messages[-1].content
    
    # LLM clasifica intención
    llm = get_llm()
    result = llm.invoke(
        f"Clasifica esta solicitud en: chat, support, purchase, escalate\n\n{user_message}"
    )
    
    intent = result.lower().strip()
    confidence = 0.85  # placeholder, usar probabilidades del LLM
    
    # Determina próximo nodo basado en intención
    next_node_map = {
        "chat": "chat_handler",
        "support": "support_handler",
        "purchase": "purchase_handler",
        "escalate": "escalate_handler",
    }
    
    return {
        "current_intent": intent,
        "confidence": confidence,
        "next_node": next_node_map.get(intent, "fallback"),
        "step_count": state.step_count + 1,
    }
```

### Ejemplo: Nodo que ejecuta Skills

```python
# src/agents/nodes/tools.py
from src.agents.skills.loader import load_skill

async def tools_node(state: AgentState) -> dict:
    """
    Ejecuta skills registradas basado en la intención y contexto.
    Los skills están en .github/skills/
    """
    
    if not state.skill_queue:
        return {"skill_results": state.skill_results}
    
    # Extrae próximo skill de la queue
    skill_name = state.skill_queue[0]
    
    try:
        # Carga skill dinámicamente desde .github/skills
        skill = load_skill(skill_name)
        
        # Prepara inputs
        inputs = {
            "user_message": state.messages[-1].content,
            "context": state.context,
            "user_id": state.user_id,
        }
        
        # Ejecuta skill
        result = await skill.invoke(inputs)
        
        # Almacena resultado
        skill_results = state.skill_results.copy()
        skill_results[skill_name] = result
        
        # Remueve skill de queue
        remaining_skills = state.skill_queue[1:]
        
        return {
            "skill_results": skill_results,
            "skill_queue": remaining_skills,
            "error_count": 0,  # reset error counter on success
        }
    
    except Exception as e:
        # Manejo de errores con reintentos
        error_count = state.error_count + 1
        
        if error_count >= 3:
            # Demasiados errores, derivar a fallback
            return {
                "error_count": error_count,
                "last_error": str(e),
                "next_node": "fallback",
            }
        else:
            # Reintentar el mismo skill
            return {
                "error_count": error_count,
                "last_error": str(e),
            }
```

---

## Skills (.github/skills/)

Funciones reutilizables invocadas por el agente como herramientas.

### Ubicación y estructura

```text
.github/
  skills/
    README.md                 # catálogo de skills disponibles
    
    customer_lookup/
      __init__.py
      skill.py                # implementación
      schema.py               # inputs/outputs tipificados
      README.md               # documentación
    
    order_status/
      __init__.py
      skill.py
      schema.py
      README.md
    
    product_search/
      __init__.py
      skill.py
      schema.py
      README.md
    
    inventory_check/
      __init__.py
      skill.py
      schema.py
      README.md
```

### Interfaz estándar de Skill

```python
# .github/skills/customer_lookup/skill.py
from pydantic import BaseModel, Field
from typing import Any

class CustomerLookupInput(BaseModel):
    customer_id: str = Field(description="ID del cliente")
    include_history: bool = Field(default=False, description="Incluir histórico de compras")

class CustomerLookupOutput(BaseModel):
    found: bool
    customer_name: str | None = None
    email: str | None = None
    purchase_history: list[dict] | None = None
    error: str | None = None

async def customer_lookup_skill(inputs: CustomerLookupInput) -> CustomerLookupOutput:
    """
    Busca información del cliente en el backend.
    
    Invocación desde el agente:
    result = await skill.invoke({"customer_id": "12345"})
    """
    
    try:
        # Llamada a src/api
        customer = await fetch_customer(inputs.customer_id)
        
        return CustomerLookupOutput(
            found=True,
            customer_name=customer.name,
            email=customer.email,
            purchase_history=customer.orders if inputs.include_history else None,
        )
    
    except NotFoundError:
        return CustomerLookupOutput(found=False, error="Cliente no encontrado")
    except Exception as e:
        return CustomerLookupOutput(found=False, error=str(e))
```

### Loader de Skills (.github/skills/)

```python
# src/agents/skills/loader.py
import importlib
from pathlib import Path

SKILLS_DIR = Path(__file__).parent.parent.parent / ".github" / "skills"

async def load_skill(skill_name: str):
    """
    Carga un skill dinámicamente desde .github/skills/{skill_name}/
    
    Convención:
    - Archivo: .github/skills/{skill_name}/skill.py
    - Función: async def {skill_name}_skill(inputs) -> output
    """
    
    skill_path = SKILLS_DIR / skill_name
    
    if not skill_path.exists():
        raise ValueError(f"Skill '{skill_name}' no encontrado en .github/skills/")
    
    # Importa dinámicamente
    module = importlib.import_module(f"skills.{skill_name}.skill")
    
    skill_func = getattr(module, f"{skill_name}_skill")
    
    return skill_func
```

---

## StateGraph (src/agents/agent.py)

Construcción del grafo completo.

### Estructura esperada

```python
from langgraph.graph import StateGraph
from src.agents.state import AgentState
from src.agents.nodes import router_node, tools_node, chat_handler, fallback_node

def build_agent_graph() -> StateGraph:
    """Construye el grafo de estados del agente."""
    
    graph = StateGraph(AgentState)
    
    # 1. Agregar nodos
    graph.add_node("router", router_node)
    graph.add_node("chat_handler", chat_handler_node)
    graph.add_node("tools", tools_node)
    graph.add_node("fallback", fallback_node)
    graph.add_node("respond", respond_node)  # nodo que genera respuesta final
    
    # 2. Definir punto de entrada
    graph.set_entry_point("router")
    
    # 3. Agregar edges (transiciones)
    
    # Router → handlers específicos según intención
    graph.add_conditional_edges(
        "router",
        lambda state: state.current_intent,  # condición
        {
            "chat": "chat_handler",
            "support": "support_handler",
            "purchase": "purchase_handler",
        }
    )
    
    # Chat handler → Tools si hay skills en queue, si no → Respond
    def route_chat_output(state):
        if state.skill_queue:
            return "tools"
        return "respond"
    
    graph.add_conditional_edges("chat_handler", route_chat_output)
    
    # Tools → recursivamente si hay más skills en queue, si no → respond
    def route_tools_output(state):
        if state.skill_queue:
            return "tools"
        if state.error_count >= 3:
            return "fallback"
        return "respond"
    
    graph.add_conditional_edges("tools", route_tools_output)
    
    # Fallback → Respond
    graph.add_edge("fallback", "respond")
    
    # Respond → FIN
    graph.set_finish_point("respond")
    
    return graph.compile()

# Instancia global compilada
agent = build_agent_graph()
```

---

## Cuando enrutar aquí

Usar este `AGENTS.md` cuando la solicitud trate sobre:

- ✅ **Lógica del agente** — flujo conversacional, intenciones, enrutamiento
- ✅ **State management** — campos de estado, canales, validación
- ✅ **Nodos** — crear, modificar, o debugear funciones de nodo
- ✅ **Skills** — registrar nuevas herramientas en `.github/skills/`
- ✅ **Memory** — buffer, histórico, resumen de contexto
- ✅ **Prompts** — system prompt, instrucciones al agente
- ✅ **Testing** — tests unitarios de nodos, integración con StateGraph
- ✅ **Debugging** — tracing de ejecución, stepping

---

## Convenciones

### Archivos

| Tipo | Convención | Ejemplos |
|---|---|---|
| **Nodo** | `{intent}_node.py` o `{action}.py` | `router_node.py`, `tools_node.py` |
| **Skill** | `.github/skills/{skill_name}/` | `.github/skills/customer_lookup/` |
| **State** | `state.py` (centralizado) | `state.py` |
| **Prompt** | `{purpose}_prompt.txt` | `system_prompt.txt`, `routing_prompt.txt` |

### Funciones de nodo

```python
# ✅ Correcto
async def chat_handler_node(state: AgentState) -> dict:
    """Maneja conversación general."""
    return {"messages": [...], "next_node": "..."}

# ❌ Incorrecto
def process_state(s):
    s.messages = [...]
    return s
```

### Skills

```python
# ✅ Correcto
async def customer_lookup_skill(inputs: CustomerLookupInput) -> CustomerLookupOutput:
    """Busca cliente en el backend."""
    ...

# ❌ Incorrecto
async def lookup(data):
    ...
```

---

## Testing

### Test de nodos aislados

```python
import pytest
from src.agents.state import AgentState, Message
from src.agents.nodes.router import router_node

@pytest.mark.asyncio
async def test_router_detects_support_intent():
    """Router clasifica correctamente solicitud de soporte."""
    
    state = AgentState(
        user_id="user-1",
        session_id="session-1",
        messages=[Message(role="user", content="Mi producto no funciona")]
    )
    
    result = await router_node(state)
    
    assert result["current_intent"] == "support"
    assert result["next_node"] == "support_handler"
```

### Test de StateGraph

```python
from src.agents.agent import agent

@pytest.mark.asyncio
async def test_agent_full_flow():
    """Agente completa flujo de chat a respuesta."""
    
    initial_state = AgentState(
        user_id="user-1",
        session_id="session-1",
        messages=[Message(role="user", content="¿Dónde está mi pedido?")]
    )
    
    result = agent.invoke(initial_state)
    
    assert result.next_node == "END"
    assert len(result.messages) > 1  # Agente respondió
```

---

## Debugging

### Ver trazas de ejecución

```python
from langgraph.debug import visualize_graph

# Generar visualización del grafo
graph_png = visualize_graph(agent)
# Guardar como PNG para inspeccionar flujo
```

### Stepping manual

```python
# Ejecutar un paso a la vez
for step in agent.stream(initial_state):
    print(f"Node: {step.get('node_id')}")
    print(f"State: {step.get('state')}")
```

---

## Relación con otros módulos

### `src/api`
- El agente **invoca** endpoints de `src/api` a través de skills
- Los skills son el puente entre agente y backend
- Ejemplo: skill `customer_lookup` → `GET /api/customers/{id}`

### `src/webs`
- La web **invoca** el agente a través de `src/api`
- El API expone un endpoint `/chat` que ejecuta el agente
- El frontend envía mensajes, backend retorna respuestas del agente

### `src/core`
- Utilitarios compartidos (logging, validación, tipado)
- Configuración de LLM centralizada
- Clientes HTTP reutilizables

---

## Stack Python recomendado

```text
langgraph>=0.0.x
langchain>=0.1.x
langchain-openai  (o langchain-anthropic, etc.)
pydantic>=2.0
pytest>=7.0
pytest-asyncio
python-dotenv
```

---

## Resultado esperado

El módulo debe mantener:

✅ **Orquestación clara** — StateGraph como fuente de verdad del flujo
✅ **Estado tipificado** — Pydantic validando cada transición
✅ **Nodos puros** — sin side-effects, fácilmente testeables
✅ **Skills desacopladas** — herramientas reutilizables en `.github/skills/`
✅ **Debugging sencillo** — trazas claras, stepping posible
✅ **Escalabilidad** — arquitectura preparada para N nodos y skills
✅ **Integración backend** — skills conectan con `src/api` automáticamente