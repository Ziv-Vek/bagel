"""The menu: sample data shipped with the app in menu.json.

A real shop would keep its menu in a database and edit it through an admin screen.
Here a JSON file is enough: the API is a stand-in workload for the platform around it.
"""

from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel


class MenuItem(BaseModel):
    name: str
    description: str = ""
    category: str
    # Decimal, not float: money must not pick up rounding errors. Sent as a string ("3.50").
    price: Decimal


class Menu(BaseModel):
    currency: str
    items: list[MenuItem]


MENU_FILE = Path(__file__).parent / "menu.json"

# Read once, when the app starts. The tests load the same file, so a broken menu can't ship.
MENU = Menu.model_validate_json(MENU_FILE.read_bytes())
