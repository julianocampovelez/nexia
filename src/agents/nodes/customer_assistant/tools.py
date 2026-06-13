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

# Singleton instances — loaded once, reused across invocations
_order_repo = OrderRepository()
_purchase_repo = PurchaseRepository()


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

    IMPORTANTE: Si la conversación es sobre un tipo específico de producto (computadores,
    celulares, televisores, accesorios), SIEMPRE usa el parámetro 'categoria' para evitar
    mostrar productos irrelevantes de otras categorías.

    Args:
        query: Texto de búsqueda (ej: "laptop para gaming", "celular con buena cámara").
        categoria: Filtro por categoría. Valores: "computadores", "celulares", "televisores", "accesorios". Usar SIEMPRE que el contexto indique un tipo de producto.
        marca: Filtro por marca (Apple, Samsung, ASUS, Dell, Lenovo, HP, LG, Sony, etc).
        precio_min: Precio mínimo en pesos colombianos.
        precio_max: Precio máximo en pesos colombianos.
        limit: Número máximo de resultados (default 5).

    Returns:
        Listado formateado de productos encontrados con nombre, precio, marca y specs.
    """
    store = get_qdrant_store()

    # Build filters dict for Qdrant native pre-filtering
    filters: dict = {}
    if categoria:
        filters["categoria"] = categoria
    if marca:
        filters["marca"] = marca
    if precio_min:
        filters["precio_min"] = precio_min
    if precio_max:
        filters["precio_max"] = precio_max

    # Search with native Qdrant filters (pre-filter, not post-filter)
    results = store.search(
        query=query,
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
            f"• {p.nombre} ({p.marca}) — {p.precio_display}\n"
            f"  Categoría: {p.categoria} | Stock: {p.stock} unidades\n"
            f"  Specs: {specs_str}\n"
            f"  Garantía: {p.garantia_meses} meses | Segmento: {p.segmento}"
        )

    return "\n\n".join(lines)


@tool
def check_orders(
    customer_id: str | None = None,
    numero_pedido: str | None = None,
    order_id: str | None = None,
) -> str:
    """Consulta el estado de pedidos del cliente.

    Puede buscar de tres formas:
    - Por customer_id: lista todos los pedidos del cliente.
    - Por numero_pedido: busca un pedido específico (ej: "NX-2026-0001").
    - Por order_id: busca un pedido por su ID interno (ej: "ord_001").

    Usa customer_id para listar todos los pedidos de la persona.
    Usa numero_pedido u order_id cuando el cliente pregunte por un pedido específico.

    Args:
        customer_id: ID del cliente (ej: "cli_001"). Se obtiene del user_context.
        numero_pedido: Número de pedido visible al cliente (ej: "NX-2026-0001").
        order_id: ID interno del pedido (ej: "ord_001").

    Returns:
        Información formateada de los pedidos encontrados o mensaje indicando que no hay pedidos.
    """
    orders: list[dict] = []

    if numero_pedido:
        order = _order_repo.find_by_numero_pedido(numero_pedido)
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
            f"    - {item['nombre']} ({item['marca']}) x{item['cantidad']} — "
            f"${item['subtotal']:,.0f}".replace(",", ".")
            for item in o.get("items", [])
        )

        estado_emoji = {
            "pendiente": "⏳",
            "confirmado": "✅",
            "en_preparacion": "📦",
            "en_ruta": "🚚",
            "entregado": "✔️",
            "cancelado": "❌",
        }.get(o["estado"], "📋")

        lines.append(
            f"📋 Pedido: {o['numero_pedido']}\n"
            f"  Estado: {estado_emoji} {o['estado'].replace('_', ' ').title()}\n"
            f"  Fecha de creación: {o['fecha_creacion'][:10]}\n"
            f"  Entrega estimada: {o['fecha_estimada_entrega'][:10]}\n"
            f"  Dirección: {o['direccion_entrega']}\n"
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
            "**Próximos pasos:**\n"
            "El cliente puede proceder con la solicitud de garantía. "
            "Indícale que debe llevar el producto a la tienda más cercana o "
            "programar una recogida con nuestro equipo de soporte técnico.\n"
            "Necesitará: factura de compra y descripción detallada del problema."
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


# ─── Tool registry ───
# All tools available to the customer_assistant node.
# Add new tools to this list as they are created.
CUSTOMER_ASSISTANT_TOOLS = [
    search_products,
    check_orders,
    get_customer_purchases,
    check_warranty_coverage,
]
