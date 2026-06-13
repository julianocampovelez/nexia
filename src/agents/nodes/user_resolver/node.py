"""User Resolver node — core logic for user identification and registration."""

import uuid as _uuid

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src.agents.config import get_node_config
from src.agents.llm.config import get_llm
from src.agents.nodes.user_resolver.prompts import EXTRACTION_PROMPT
from src.agents.nodes.user_resolver.schemas import ExtractedUserData
from src.agents.nodes.user_resolver.validators import validate_extracted_fields
from src.agents.state import AgentState
from src.core.db.users import UserRepository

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

    Flow:
    1. Extract fields from user message.
    2. If id_number is present → try lookup FIRST (identification mode).
       - Found → welcome user, done.
       - Not found → enter registration mode.
    3. In registration mode: validate fields, merge valid ones into pending.
    4. If all 4 fields complete → create user.
    5. If incomplete or errors → report and ask for corrections/missing data.
    """
    messages = state.get("messages", [])
    pending = dict(state.get("pending_user_data") or {})

    # 1. Extract fields from last message using LLM with structured output
    last_message = messages[-1].content if messages else ""
    llm = get_llm(get_node_config("user_resolver"))
    structured_llm = llm.with_structured_output(ExtractedUserData)

    extracted: ExtractedUserData = await structured_llm.ainvoke([
        SystemMessage(content=EXTRACTION_PROMPT),
        HumanMessage(content=last_message),
    ])

    # Map Spanish schema keys → English state keys
    extracted_dict = extracted.model_dump(exclude_none=True)
    new_fields: dict[str, str] = {}
    for schema_key, state_key in SCHEMA_TO_STATE.items():
        if schema_key in extracted_dict:
            new_fields[state_key] = extracted_dict[schema_key]

    # EARLY RETURN: If no data extracted and not in registration mode,
    # just ask for the cédula politely (don't jump to full registration)
    if not new_fields and not pending:
        return {
            "pending_user_data": {},
            "messages": [
                AIMessage(
                    content=(
                        "¡Hola! Para poder ayudarte necesito identificarte.\n\n"
                        "¿Podrías indicarme tu **número de cédula**?"
                    )
                )
            ],
        }

    # 2. IDENTIFICATION: If id_number extracted or already in pending, try lookup FIRST
    id_number = new_fields.get("id_number") or pending.get("id_number")
    if id_number and not _is_registration_mode(pending):
        found_user = user_repo.find_by_id_number(id_number)
        if found_user:
            user_context = {**found_user, "customer_id": found_user["id"]}
            return {
                "user_context": user_context,
                "pending_user_data": {},
                "messages": [
                    AIMessage(
                        content=(
                            f"¡Hola, {found_user['name']}! "
                            "Qué alegría tenerte de vuelta en Nexia.\n\n"
                            "Tu información ha sido validada correctamente y ya estoy listo para ayudarte.\n\n"
                            "Puedo acompañarte a encontrar el producto ideal, consultar tus pedidos, "
                            "gestionar garantías o resolver cualquier duda relacionada con tecnología.\n\n"
                            "Cuéntame, ¿en qué puedo ayudarte hoy?"
                        )
                    )
                ],
            }
        # Not found → enter registration mode, store id_number in pending
        pending["id_number"] = id_number

    # 3. REGISTRATION MODE: Validate extracted fields (excluding id_number uniqueness
    #    check since we already know the cedula doesn't exist if we got here)
    validation_errors = validate_extracted_fields(
        new_fields, user_repo, skip_id_uniqueness=True
    )

    # Merge only valid fields into pending
    for key, value in new_fields.items():
        if key not in validation_errors:
            pending[key] = value

    # 4. Report validation errors if any
    if validation_errors:
        error_lines = [
            f"  ⚠️ **{FIELD_LABELS[field].capitalize()}**: {error}"
            for field, error in validation_errors.items()
        ]
        missing = sorted(REQUIRED_FIELDS - pending.keys())
        missing_lines = [
            f"  • {FIELD_LABELS[f].capitalize()}" for f in missing
        ] if missing else []

        response_parts = ["Hmm, encontré algunos detalles por corregir:\n\n"]
        response_parts.append("\n".join(error_lines))

        if missing_lines:
            response_parts.append("\n\nAdemás, aún necesito estos datos:\n\n")
            response_parts.append("\n".join(missing_lines))

        response_parts.append(
            "\n\nPor favor, envíame los datos corregidos y los que faltan. ¡Estoy aquí para ayudarte! 😊"
        )

        return {
            "pending_user_data": pending,
            "messages": [AIMessage(content="".join(response_parts))],
        }

    # 5. If all 4 fields complete, validate cedula uniqueness one more time then create user
    if REQUIRED_FIELDS.issubset(pending.keys()):
        # Final uniqueness check — another session could have registered this cedula
        if user_repo.find_by_id_number(pending["id_number"]):
            # Cedula was registered in the meantime — clear it and ask for a different one
            del pending["id_number"]
            return {
                "pending_user_data": pending,
                "messages": [
                    AIMessage(
                        content=(
                            "⚠️ La cédula que proporcionaste ya se encuentra registrada en el sistema.\n\n"
                            "Por favor, verifica el número e indícame tu **cédula correcta** para continuar."
                        )
                    )
                ],
            }

        new_user_data = {
            "id": f"cli_{_uuid.uuid4().hex[:6]}",
            "name": pending["name"],
            "email": pending["email"],
            "id_number": pending["id_number"],
            "phone": pending["phone"],
        }
        new_user = user_repo.create_user(new_user_data)
        user_context = {**new_user, "customer_id": new_user["id"]}
        return {
            "user_context": user_context,
            "pending_user_data": {},
            "messages": [
                AIMessage(
                    content=(
                        f"¡Registro exitoso! Bienvenido/a {new_user['name']}.\n\n"
                        "Ya estás registrado en Nexia. ¿En qué puedo ayudarte?"
                    )
                )
            ],
        }

    # 6. Ask for missing fields
    missing = sorted(REQUIRED_FIELDS - pending.keys())
    missing_str = ", ".join(FIELD_LABELS[f] for f in missing)
    response = (
        f"Para completar tu registro necesito: {missing_str}.\n"
        "¿Podrías proporcionármelos?"
    )

    return {
        "pending_user_data": pending,
        "messages": [AIMessage(content=response)],
    }


def _is_registration_mode(pending: dict) -> bool:
    """Returns True if we're already collecting registration data.

    If pending has fields beyond just id_number, we're in registration mode
    (the cedula wasn't found previously and we're collecting the rest).
    """
    non_id_fields = {k for k in pending if k != "id_number"}
    return len(non_id_fields) > 0
