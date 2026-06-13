"""Tools for the Customer Assistant node.

Each tool is a LangChain tool that the LLM can invoke during conversation.
Add new tools here as capabilities expand.
"""

from __future__ import annotations

from datetime import date

from langchain_core.tools import tool

from src.core.adapters.qdrant import get_qdrant_store
from src.core.db.orders import OrderRepository
from src.core.db.purchases import PurchaseRepository
from src.core.db.warranties import WarrantyRepository
from src.core.db.messages import EscalationRepository

# Singleton instances — loaded once, reused across invocations
_order_repo = OrderRepository()
_purchase_repo = PurchaseRepository()
_warranty_repo = WarrantyRepository()
_escalation_repo = EscalationRepository()


@tool
def search_products(
    query: str,
    categoria: str | None = None,
    marca: str | None = None,
    precio_min: int | None = None,
    precio_max: int | None = None,
    limit: int = 5,
) -> str:
    """Busca productos en el catálogo de la tienda de electrónicos.

    Soporta búsqueda semántica por texto con filtros estrictos por categoría, marca y precio.
    Los filtros se aplican ANTES de la búsqueda semántica, garantizando que solo se devuelvan
    productos que cumplan las condiciones exactas.

    IMPORTANTE:
    - Si la conversación es sobre un tipo específico de producto (computadores,
      celulares, televisores, accesorios), SIEMPRE usa el parámetro 'categoria'.
    - Para consultas generales como "qué productos hay", "qué tienes", "catálogo",
      usa query="productos electrónicos disponibles" sin filtros para obtener una
      muestra variada del catálogo.

    Args:
        query: Texto de búsqueda (ej: "laptop para gaming", "celular con buena cámara",
               "productos electrónicos disponibles" para búsqueda general).
        categoria: Filtro por categoría. Valores: "computadores", "celulares", "televisores", "accesorios".
        marca: Filtro por marca (Apple, Samsung, ASUS, Dell, Lenovo, HP, LG, Sony, etc).
        precio_min: Precio mínimo en pesos colombianos.
        precio_max: Precio máximo en pesos colombianos.
        limit: Número máximo de resultados (default 5).

    Returns:
        Listado formateado de productos encontrados con nombre, precio, marca y specs.
    """
    store = get_qdrant_store()

    # Handle generic/empty queries by using a broad search term
    effective_query = query.strip()
    if not effective_query or effective_query.lower() in (
        "productos", "catálogo", "catalogo", "disponibles",
        "qué hay", "que hay", "qué tienes", "que tienes",
        "productos disponibles", "todo",
    ):
        effective_query = "productos electrónicos celulares computadores televisores accesorios"

    # Build filters dict for Qdrant native pre-filtering
    filters: dict = {}
    if categoria:
        filters["category"] = categoria
    if marca:
        filters["brand"] = marca
    if precio_min:
        filters["price_min"] = precio_min
    if precio_max:
        filters["price_max"] = precio_max

    # Search with native Qdrant filters (pre-filter, not post-filter)
    results = store.search(
        query=effective_query,
        limit=limit,
        filters=filters if filters else None,
    )

    if not results:
        return "No se encontraron productos que coincidan con tu búsqueda."

    # Formatear resultados para el LLM
    lines = []
    for r in results:
        p = r.product
        specs_str = ", ".join(f"{k}: {v}" for k, v in p.specs.items()) if p.specs else "N/A"
        lines.append(
            f"• {p.name} ({p.brand}) — {p.price_display}\n"
            f"  Categoría: {p.category} | Stock: {p.stock} unidades\n"
            f"  Specs: {specs_str}\n"
            f"  Garantía: {p.warranty_months} meses | Segmento: {p.segment}"
        )

    return "\n\n".join(lines)


@tool
def check_orders(
    customer_id: str | None = None,
    order_number: str | None = None,
    order_id: str | None = None,
) -> str:
    """Consulta el estado de pedidos del cliente.

    Puede buscar de tres formas:
    - Por customer_id: lista todos los pedidos del cliente.
    - Por order_number: busca un pedido específico (ej: "NX-2026-0001").
    - Por order_id: busca un pedido por su ID interno (ej: "ord_001").

    Usa customer_id para listar todos los pedidos de la persona.
    Usa order_number u order_id cuando el cliente pregunte por un pedido específico.

    Args:
        customer_id: ID del cliente (ej: "cli_001"). Se obtiene del user_context.
        order_number: Número de pedido visible al cliente (ej: "NX-2026-0001").
        order_id: ID interno del pedido (ej: "ord_001").

    Returns:
        Información formateada de los pedidos encontrados o mensaje indicando que no hay pedidos.
    """
    orders: list[dict] = []

    if order_number:
        order = _order_repo.find_by_order_number(order_number)
        if order:
            orders = [order]
    elif order_id:
        order = _order_repo.find_by_id(order_id)
        if order:
            orders = [order]
    elif customer_id:
        orders = _order_repo.find_by_customer_id(customer_id)

    if not orders:
        return "No se encontraron pedidos con los criterios proporcionados."

    # Formatear resultados
    lines = []
    for o in orders:
        items_str = "\n".join(
            f"    - {item['name']} ({item['brand']}) x{item['quantity']} — "
            f"${item['subtotal']:,.0f}".replace(",", ".")
            for item in o.get("items", [])
        )

        status_emoji = {
            "pending": "⏳",
            "confirmed": "✅",
            "preparing": "📦",
            "in_transit": "🚚",
            "delivered": "✔️",
            "cancelled": "❌",
        }.get(o["status"], "📋")

        lines.append(
            f"📋 Pedido: {o['order_number']}\n"
            f"  Estado: {status_emoji} {o['status'].replace('_', ' ').title()}\n"
            f"  Fecha de creación: {o['created_at'][:10]}\n"
            f"  Entrega estimada: {o['estimated_delivery'][:10]}\n"
            f"  Dirección: {o['delivery_address']}\n"
            f"  Total: ${o['total']:,.0f}\n".replace(",", ".") +
            f"  Productos:\n{items_str}"
        )

    return "\n\n".join(lines)


@tool
def get_customer_purchases(customer_id: str) -> str:
    """Lista todos los productos comprados por el cliente.

    Usa esta herramienta cuando el cliente menciona problemas, fallos o errores con un
    producto, o cuando quiera consultar garantía. Primero lista sus compras para que pueda
    identificar cuál producto tiene el problema.

    Args:
        customer_id: ID del cliente (ej: "cli_001"). Se obtiene del user_context.

    Returns:
        Lista de productos comprados con fecha, garantía y estado de cobertura.
    """
    purchases = _purchase_repo.find_by_customer_id(customer_id)

    if not purchases:
        return "No se encontraron compras registradas para este cliente."

    today = date.today()
    lines = []

    for i, p in enumerate(purchases, 1):
        expiration = date.fromisoformat(p["warranty_expiration_date"])
        is_covered = today <= expiration
        status = "✅ Vigente" if is_covered else "❌ Vencida"
        days_left = (expiration - today).days if is_covered else 0

        lines.append(
            f"{i}. **{p['product_name']}** (ID: {p['product_id']})\n"
            f"   Categoría: {p['category']}\n"
            f"   Fecha de compra: {p['purchase_date']}\n"
            f"   Garantía: {p['warranty_months']} meses — {status}\n"
            f"   Vencimiento: {p['warranty_expiration_date']}"
            + (f" ({days_left} días restantes)" if is_covered else " (garantía expirada)")
        )

    return (
        "Productos comprados por el cliente:\n\n"
        + "\n\n".join(lines)
        + "\n\n---\nSi el cliente reporta un problema, pregunta cuál producto es el afectado."
    )


@tool
def check_warranty_coverage(customer_id: str, product_id: str) -> str:
    """Verifica si un producto específico del cliente tiene garantía vigente.

    Usa esta herramienta DESPUÉS de que el cliente identifique cuál producto tiene el
    problema. Valida la cobertura comparando la fecha actual contra la fecha de
    vencimiento de garantía.

    Args:
        customer_id: ID del cliente (ej: "cli_001"). Se obtiene del user_context.
        product_id: ID del producto a verificar (ej: "PROD-011"). Se obtiene de get_customer_purchases.

    Returns:
        Resultado de la verificación de garantía con estado, fechas y próximos pasos.
    """
    purchases = _purchase_repo.find_by_customer_id(customer_id)

    # Find the specific purchase
    matching = [p for p in purchases if p["product_id"] == product_id]

    if not matching:
        return (
            f"No se encontró el producto {product_id} en las compras de este cliente.\n"
            "Verifica que el ID del producto sea correcto o usa get_customer_purchases para listar las compras."
        )

    purchase = matching[0]
    today = date.today()
    expiration = date.fromisoformat(purchase["warranty_expiration_date"])
    purchase_date = date.fromisoformat(purchase["purchase_date"])
    is_covered = today <= expiration

    if is_covered:
        days_remaining = (expiration - today).days
        months_used = (today - purchase_date).days // 30

        return (
            f"✅ **GARANTÍA VIGENTE** para {purchase['product_name']}\n\n"
            f"• Producto: {purchase['product_name']} ({purchase['product_id']})\n"
            f"• Fecha de compra: {purchase['purchase_date']}\n"
            f"• Garantía: {purchase['warranty_months']} meses\n"
            f"• Vencimiento: {purchase['warranty_expiration_date']}\n"
            f"• Tiempo restante: {days_remaining} días ({months_used} meses usados)\n\n"
            "**Opciones para el cliente:**\n"
            "1. Llevar el producto a la tienda más cercana con la factura de compra.\n"
            "2. Registrar un ticket de garantía para que personal de soporte se comunique con él.\n\n"
            "Pregunta al cliente cuál opción prefiere. Si elige el ticket, usa register_warranty_claim."
        )
    else:
        days_expired = (today - expiration).days

        return (
            f"❌ **GARANTÍA VENCIDA** para {purchase['product_name']}\n\n"
            f"• Producto: {purchase['product_name']} ({purchase['product_id']})\n"
            f"• Fecha de compra: {purchase['purchase_date']}\n"
            f"• Garantía: {purchase['warranty_months']} meses\n"
            f"• Venció el: {purchase['warranty_expiration_date']} (hace {days_expired} días)\n\n"
            "**Opciones disponibles:**\n"
            "1. Servicio técnico con costo (reparación pagada)\n"
            "2. Consultar si existe extensión de garantía disponible\n"
            "3. Evaluar opciones de reemplazo con descuento por fidelidad"
        )


@tool
def register_warranty_claim(
    customer_id: str,
    customer_name: str,
    product_id: str,
    product_name: str,
    purchase_id: str,
    issue_description: str,
) -> str:
    """Registra un ticket de solicitud de garantía para un producto del cliente.

    Usa esta herramienta SOLO cuando:
    1. Ya se verificó que la garantía está vigente (con check_warranty_coverage).
    2. El cliente CONFIRMA que quiere proceder con la solicitud de garantía.

    NO uses esta herramienta si la garantía está vencida o si el cliente no ha confirmado.

    Args:
        customer_id: ID del cliente (ej: "cli_001"). Del user_context.
        customer_name: Nombre del cliente. Del user_context.
        product_id: ID del producto con el problema (ej: "PROD-011").
        product_name: Nombre del producto (ej: "Samsung Neo QLED 65 4K").
        purchase_id: ID de la compra asociada (ej: "PUR-001"). De get_customer_purchases.
        issue_description: Descripción del problema reportado por el cliente.

    Returns:
        Confirmación del ticket creado con número de seguimiento.
    """
    claim = _warranty_repo.create_claim(
        customer_id=customer_id,
        customer_name=customer_name,
        product_id=product_id,
        product_name=product_name,
        purchase_id=purchase_id,
        issue_description=issue_description,
    )

    return (
        f"✅ **Ticket de garantía registrado exitosamente**\n\n"
        f"• Número de ticket: **{claim['ticket_number']}**\n"
        f"• ID: {claim['id']}\n"
        f"• Cliente: {claim['customer_name']}\n"
        f"• Producto: {claim['product_name']} ({claim['product_id']})\n"
        f"• Estado: Abierto\n"
        f"• Fecha: {claim['created_at'][:10]}\n\n"
        "**Próximos pasos:**\n"
        "1. Guardar el número de ticket para seguimiento.\n"
        "2. Un asesor de soporte técnico se comunicará con el cliente en las próximas 24-48 horas hábiles.\n"
        "3. El asesor coordinará la revisión del producto."
    )


@tool
def update_delivery_address(order_number: str, new_address: str) -> str:
    """Actualiza la dirección de entrega de un pedido.

    Validaciones que realiza automáticamente:
    - El pedido debe existir con el order_number exacto.
    - El pedido debe estar en estado "in_transit" (en ruta).
    - Si el pedido ya fue entregado o cancelado, NO se puede modificar.

    Usa esta herramienta cuando el cliente quiera cambiar la dirección de entrega.
    Primero confirma con el cliente la nueva dirección antes de ejecutar.

    Args:
        order_number: Número de pedido exacto (ej: "NX-2026-0001").
        new_address: Nueva dirección de entrega completa.

    Returns:
        Confirmación del cambio o motivo por el que no se puede realizar.
    """
    # Validate order exists
    order = _order_repo.find_by_order_number(order_number)
    if not order:
        return (
            f"❌ No se encontró el pedido con número **{order_number}**.\n"
            "Verifica que el número sea correcto (formato: NX-XXXX-XXXX)."
        )

    # Validate order status allows modification
    status = order.get("status", "")
    if status == "delivered":
        return (
            f"❌ El pedido **{order_number}** ya fue **entregado**.\n"
            "No es posible cambiar la dirección de un pedido que ya se entregó."
        )
    if status == "cancelled":
        return (
            f"❌ El pedido **{order_number}** está **cancelado**.\n"
            "No es posible modificar un pedido cancelado."
        )
    if status not in ("in_transit", "confirmed", "preparing"):
        return (
            f"❌ El pedido **{order_number}** tiene estado '{status}' "
            "que no permite cambios de dirección en este momento."
        )

    # Validate new address is not empty
    if not new_address.strip():
        return "❌ La nueva dirección no puede estar vacía."

    # Perform update
    old_address = order.get("delivery_address", "")
    updated_order = _order_repo.update_delivery_address(order_number, new_address.strip())

    if not updated_order:
        return "❌ Ocurrió un error al actualizar la dirección. Intenta de nuevo."

    return (
        f"✅ **Dirección de entrega actualizada**\n\n"
        f"• Pedido: **{order_number}**\n"
        f"• Dirección anterior: {old_address}\n"
        f"• Nueva dirección: {new_address.strip()}\n"
        f"• Estado del pedido: {status.replace('_', ' ').title()}\n\n"
        "El cambio ha sido registrado. La entrega se realizará en la nueva dirección."
    )


@tool
def escalate_to_human_agent(
    customer_id: str,
    customer_name: str,
    reason: str,
    conversation_summary: str,
    phone: str = "",
) -> str:
    """Escala la conversación a un asesor humano de soporte.

    Usa esta herramienta SOLO cuando:
    1. El cliente pide EXPLÍCITAMENTE hablar con un asesor humano ("quiero hablar con alguien",
       "comuníquenme con un asesor", "necesito hablar con una persona").
    2. Ya se intentaron varias soluciones sin éxito y el cliente sigue insatisfecho.
    3. El problema es demasiado complejo para resolver por este canal.

    NO uses esta herramienta si:
    - El cliente apenas está empezando a describir su problema.
    - Aún no has intentado ayudarlo con las herramientas disponibles.
    - El cliente solo está molesto pero no ha pedido escalar.

    Args:
        customer_id: ID del cliente. Del user_context.
        customer_name: Nombre del cliente. Del user_context.
        reason: Motivo de la escalación (breve).
        conversation_summary: Resumen de lo que se intentó y por qué se escala.
        phone: Teléfono del cliente para que lo contacten (del user_context si está disponible).

    Returns:
        Confirmación de escalación con número de ticket.
    """
    escalation = _escalation_repo.create_escalation(
        customer_id=customer_id,
        customer_name=customer_name,
        reason=reason,
        conversation_summary=conversation_summary,
        phone=phone,
    )

    return (
        f"📞 **Solicitud de atención con asesor registrada**\n\n"
        f"• Ticket: **{escalation['ticket_number']}**\n"
        f"• Cliente: {escalation['customer_name']}\n"
        f"• Motivo: {escalation['reason']}\n"
        f"• Estado: Pendiente de contacto\n\n"
        "Un asesor de nuestro equipo se comunicará contigo en las próximas horas. "
        "Si proporcionaste tu número de teléfono, te contactarán por ese medio.\n\n"
        "Mientras tanto, ¿hay algo más en lo que pueda ayudarte?"
    )


# ─── Tool registry ───
# All tools available to the customer_assistant node.
# Add new tools to this list as they are created.
CUSTOMER_ASSISTANT_TOOLS = [
    search_products,
    check_orders,
    get_customer_purchases,
    check_warranty_coverage,
    register_warranty_claim,
    update_delivery_address,
    escalate_to_human_agent,
]
