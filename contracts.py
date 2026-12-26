from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
Term = Annotated[str, Field(min_length=1, max_length=80)]
Allergies = Annotated[list[Term], Field(max_length=32)]
Money = Annotated[float, Field(ge=0, le=99999999, allow_inf_nan=False)]
Qty = Annotated[int, Field(ge=1, le=99)]
DishID = Annotated[str, Field(pattern="^D[0-9]{4}$")]
RestaurantID = Annotated[str, Field(pattern="^R[0-9]{3}$")]
Spice = Annotated[int, Field(ge=0, le=5)]
Minutes = Annotated[int, Field(gt=0, le=10080)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Profile(Input):
    diet: Diet
    allergens: Allergies
    city: Term
    budget: Money

    @field_validator("budget")
    @classmethod
    def precision(cls, v):
        if round(v, 2) != v:
            raise ValueError("Use at most two decimal places")
        return v


class Login(Input):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: SecretStr = Field(min_length=12, max_length=128)


class Signup(Login):
    profile: Profile


class Address(Input):
    label: str = Field(min_length=1, max_length=250)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class Constraints(Input):
    max_total: Money | None = None
    max_eta: Minutes | None = None
    diet: Diet | None = None
    allergens: Allergies = Field(default_factory=list)
    min_spice: Spice = 0
    max_spice: Spice = 5


class Page(Input):
    offset: int = Field(default=0, ge=0, le=1000000)
    limit: int = Field(default=10, ge=1, le=40)


class Search(Page, Constraints):
    replace_spice: bool = Field(
        default=False,
        description="Search alternatives to an existing spice preference. Other limits remain active.",
    )
    city: Term | None = None
    restaurant_id: RestaurantID | None = None
    restaurant_name: Term = ""
    dish_name: Term = ""
    cuisine: Term = ""
    min_price: Money = 0
    max_price: Money | None = None
    min_rating: float = Field(default=0, ge=0, le=5)
    min_dish_rating: float = Field(default=0, ge=0, le=5)
    preferred_spice: Spice | None = None
    preferred_cuisine: Term | None = None
    open_only: bool = True
    available_only: bool = True


class Menu(Search):
    restaurant_id: RestaurantID


class Add(Input):
    dish_id: DishID
    quantity: Qty = 1
    constraints: Constraints | None = Field(
        default=None,
        description="Apply stricter cart limits from this request. Persist explicit budgets and restrictions here.",
    )


class Edit(Input):
    items: dict[DishID, Qty] = Field(
        max_length=40,
        description="Entire replacement cart mapping dish IDs to quantities. Omit a dish to remove. Empty clears.",
    )
    version: int = Field(ge=0)


class Revise(Edit):
    constraints: Constraints
    replace_spice: bool = Field(
        default=False,
        description="Explicitly replace only the spice range for a requested alternative.",
    )


class Confirmation(Input):
    confirmation_id: str = Field(pattern="^[A-Za-z0-9_-]{43}$")


class Order(Input):
    order_id: str = Field(
        pattern="^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
    )


class Token(BaseModel):
    token: str


class Result(BaseModel):
    ok: bool
    code: str
    data: dict


TOOLS = {
    "revise_cart": (
        Revise,
        "Replace quantities and tighten limits together. Version required. Budget, ETA, diet and allergen limits carry forward.",
    ),
    "search_restaurants": (
        Search,
        "Find safe dishes by restaurant, cuisine, INR, spice (0-5), ratings and minutes. Defaults to open and available. Pass explicit limits again as constraints on add.",
    ),
    "get_menu": (
        Menu,
        "List compatible dishes at one restaurant ID with search filters and pagination.",
    ),
    "add_to_cart": (
        Add,
        "Increment quantity at a single restaurant. Include all explicit dietary, allergy, budget and ETA constraints.",
    ),
    "view_cart": (
        Input,
        "Show current items, version, restrictions, INR total and validation problems.",
    ),
    "restrict_cart": (
        Constraints,
        "Persist explicit order limits before discovery, including a maximum INR total. Only tightens existing limits.",
    ),
    "update_cart": (
        Edit,
        "Atomically replace all cart quantities using the latest version. Limits persist.",
    ),
    "preview_order": (
        Input,
        "Revalidate and issue a five-minute confirmation. Show summary and obtain explicit consent before placing.",
    ),
    "place_order": (
        Confirmation,
        "Place once after explicit consent. Above INR 2000 obtain separate high-value approval first.",
    ),
    "approve_high_value": (
        Confirmation,
        "Record a second explicit approval above INR 2000 for evaluation users only. Registered accounts must use the approval page.",
    ),
    "track_order": (
        Order,
        "Read current status, item prices and UTC events by order ID.",
    ),
    "cancel_order": (Order, "Cancel your order while PLACED or ACCEPTED."),
    "order_history": (Page, "List your orders, newest first."),
    "get_profile": (Input, "Read your city, diet, allergies and default INR budget."),
}
READ = {
    "search_restaurants",
    "get_menu",
    "get_profile",
    "view_cart",
    "track_order",
    "order_history",
}
