
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from contextvars import ContextVar

import httpx
from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse
from pydantic import BaseModel

# Configuration
API_BASE = os.getenv("TWIGGY_API_URL", "http://127.0.0.1:8000")
ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "twiggy.db"

# Per-request authenticated user token.
# ContextVar prevents tokens from different users being mixed.
user_token: ContextVar[str] = ContextVar("user_token")


mcp = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    host="0.0.0.0"
)


def validate_token(token: str) -> bool:
    """Check whether the bearer token belongs to a real Twiggy user."""
    if not token or not DB_PATH.exists():
        return False

    try:
        with sqlite3.connect(DB_PATH) as db:
            result = db.execute(
                "SELECT 1 FROM users WHERE token = ?",
                (token,)
            ).fetchone()
        return result is not None
    except sqlite3.Error:
        return False


class BearerAuthMiddleware:
    """Protect every MCP HTTP request with a valid user token."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "").rstrip("/")

        if path == "/mcp":
            headers = {
                key.decode("latin-1").lower():
                value.decode("latin-1")
                for key, value in scope.get("headers", [])
            }

            authorization = headers.get("authorization", "")

            if not authorization.lower().startswith("bearer "):
                response = JSONResponse(
                    {"error": "Bearer token required"},
                    status_code=401
                )
                await response(scope, receive, send)
                return

            token = authorization.split(" ", 1)[1].strip()

            if not validate_token(token):
                response = JSONResponse(
                    {"error": "Invalid bearer token"},
                    status_code=401
                )
                await response(scope, receive, send)
                return

            context_token = user_token.set(token)

            try:
                await self.app(scope, receive, send)
            finally:
                user_token.reset(context_token)
        else:
            await self.app(scope, receive, send)


async def api_request(method: str, endpoint: str, **kwargs):
    """Call the existing Commerce API using the authenticated user."""
    token = user_token.get(None)

    if not token:
        raise ValueError("User authentication is missing")

    headers = kwargs.pop("headers", {})
    headers["Authorization"] = f"Bearer {token}"

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.request(
            method,
            f"{API_BASE}{endpoint}",
            headers=headers,
            **kwargs
        )

    if response.is_error:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text

        raise ValueError(
            f"Commerce API error ({response.status_code}): {detail}"
        )

    return response.json()


class SearchResult(BaseModel):
    restaurants: list[dict]
    count: int

class Menu(BaseModel):
    restaurant: dict
    dishes: list[dict]

class CartItem(BaseModel):
    dish_id: str
    name: str
    restaurant_id: str
    restaurant: str
    quantity: int
    unit_price: float
    line_total: float
    allergens: list[str]

class Cart(BaseModel):
    items: list[CartItem]
    total: float
    currency: str

class Preview(BaseModel):
    cart: Cart
    confirmation_id: str | None = None
    expires_at: str | None = None
    requires_user_confirmation: bool = False
    requires_high_value_confirmation: bool = False
    message: str | None = None

class Order(BaseModel):
    order_id: str
    status: str
    total: float | None = None
    items: list[CartItem] | None = None


# TOOL 1: Search restaurants
@mcp.tool()
async def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    veg: bool | None = None,
    min_rating: float | None = None,
    max_price: float | None = None,
    max_eta: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    query: str | None = None
) -> SearchResult:
    """Search open restaurants using city, cuisine, diet, rating,
    price and estimated delivery time filters."""

    filters = {
        "city": city,
        "cuisine": cuisine,
        "veg": veg,
        "min_rating": min_rating,
        "max_price": max_price,
        "max_eta": max_eta,
        "min_spice": min_spice,
        "max_spice": max_spice,
        "query": query
    }

    return await api_request(
        "POST",
        "/api/restaurants/search",
        json=filters
    )


# TOOL 2: Get restaurant menu
@mcp.tool()
async def get_menu(restaurant_id: str) -> Menu:
    """Get the complete menu for a restaurant using its restaurant ID."""

    return await api_request(
        "GET",
        f"/api/restaurants/{restaurant_id}/menu"
    )


# TOOL 3: Add dish to cart
@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> Cart:
    """Add a dish to the authenticated user's cart.
    Backend validates diet, allergens and restaurant availability."""

    return await api_request(
        "POST",
        "/api/cart/items",
        json={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


# TOOL 4: View cart
@mcp.tool()
async def view_cart() -> Cart:
    """View the authenticated user's current cart and total price."""

    return await api_request("GET", "/api/cart")


@mcp.tool()
async def remove_from_cart(dish_id: str) -> Cart:
    """Remove a dish from the user's cart (use before swapping dishes)."""
    return await api_request("DELETE", f"/api/cart/items/{dish_id}")


# TOOL 5: Preview order
@mcp.tool()
async def preview_order(confirm_high_value: bool = False) -> Preview:
    """Preview the cart and generate a short-lived confirmation ID.
    Show the returned cart and total to the user before ordering."""

    return await api_request("POST", "/api/orders/preview",
                             json={"confirm_high_value": confirm_high_value})


# TOOL 6: Place order
@mcp.tool()
async def place_order(confirmation_id: str) -> Order:
    """Place an order only with the valid confirmation ID returned
    by preview_order. The backend checks expiry and cart integrity."""

    return await api_request(
        "POST",
        "/api/orders/place",
        json={"confirmation_id": confirmation_id}
    )


# TOOL 7: Track order
@mcp.tool()
async def track_order(order_id: str) -> Order:
    """Get the authenticated user's order status."""

    return await api_request(
        "GET",
        f"/api/orders/{order_id}"
    )


# TOOL 8: Cancel order
@mcp.tool()
async def cancel_order(order_id: str) -> Order:
    """Cancel an eligible order belonging to the authenticated user."""

    return await api_request(
        "POST",
        f"/api/orders/{order_id}/cancel"
    )


# Expose Streamable HTTP endpoint at /mcp
mcp_app = mcp.streamable_http_app()

# Add bearer-token protection to the MCP endpoint.
app = BearerAuthMiddleware(mcp_app)
