"""User Resolver node — core logic for user identification and registration."""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src.agents.llm.config import get_llm
from src.agents.nodes.user_resolver.prompts import EXTRACTION_PROMPT
from src.agents.nodes.user_resolver.schemas import ExtractedUserData
from src.agents.state import AgentState
from src.core.db.user_repository import UserRepository

user_repo = UserRepository()

REQUIRED_FIELDS = {"name", "email", "id_number", "phone"}

FIELD_LABELS = {
    "name": "nombre",
    "email": "correo electrónico",
    "id_number": "cédula",
    "phone": "teléfono",
}

# Mapping from schema keys (Spanish) to state keys (English)
SCHEMA_TO_STATE = {
    "nombre": "name",
    "correo": "email",
    "cedula": "id_number",
    "telefono": "phone",
}


async def user_resolver_node(state: AgentState) -> dict:
    """Resolves user identity via id_number lookup or progressive registration.

    Behavior:
    1. Extracts registration fields from the last user message using structured output.
    2. Merges extracted fields into pending_user_data (preserving existing).
    3. If id_number is present, queries the mock database:
       - Found → sets user_context, clears pending_user_data, returns welcome.
       - Not found → continues collecting remaining fields.
    4. If all 4 fields are complete → creates the user, sets user_context.
    5. If incomplete → responds listing only the missing fields.
    """
    messages = state.get("messages", [])
    pending = dict(state.get("pending_user_data") or {})

    # 1. Extract fields from last message using LLM with structured output
    last_message = messages[-1].content if messages else ""
    llm = get_llm()
    structured_llm = llm.with_structured_output(ExtractedUserData)

    extracted: ExtractedUserData = await structured_llm.ainvoke([
        SystemMessage(content=EXTRACTION_PROMPT),
        HumanMessage(content=last_message),
    ])

    # 2. Merge into pending_user_data (map Spanish schema keys → English state keys)
    extracted_dict = extracted.model_dump(exclude_none=True)
    for schema_key, state_key in SCHEMA_TO_STATE.items():
        if schema_key in extracted_dict:
            pending[state_key] = extracted_dict[schema_key]

    # 3. If id_number present, try lookup
    if "id_number" in pending:
        found_user = user_repo.find_by_cedula(pending["id_number"])
        if found_user:
            return {
                "user_context": found_user,
                "pending_user_data": {},
                "messages": [
                    AIMessage(
                        content=(
                            f"¡Hola {found_user['nombre']}! "
                            "Te he identificado correctamente. "
                            "¿En qué puedo ayudarte hoy?"
                        )
                    )
                ],
            }

    # 4. If all 4 fields complete, create user
    if REQUIRED_FIELDS.issubset(pending.keys()):
        # Map English state keys back to Spanish for DB storage
        new_user_data = {
            "nombre": pending["name"],
            "correo": pending["email"],
            "cedula": pending["id_number"],
            "telefono": pending["phone"],
        }
        new_user = user_repo.create_user(new_user_data)
        return {
            "user_context": new_user,
            "pending_user_data": {},
            "messages": [
                AIMessage(
                    content=(
                        f"¡Registro exitoso! Bienvenido/a {new_user['nombre']}. "
                        "¿En qué puedo ayudarte?"
                    )
                )
            ],
        }

    # 5. Ask for missing fields
    missing = sorted(REQUIRED_FIELDS - pending.keys())
    missing_str = ", ".join(FIELD_LABELS[f] for f in missing)
    response = (
        f"Para poder atenderte necesito los siguientes datos: {missing_str}. "
        "¿Podrías proporcionármelos?"
    )

    return {
        "pending_user_data": pending,
        "messages": [AIMessage(content=response)],
    }
