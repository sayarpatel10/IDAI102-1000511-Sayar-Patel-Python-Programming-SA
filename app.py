import datetime
import io
import random
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw

try:
    import turtle
    TURTLE_AVAILABLE = True
except Exception:
    TURTLE_AVAILABLE = False

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================
st.set_page_config(
    page_title="ShopImpact — Conscious Shopping Dashboard",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# 2. CORE DATA STRUCTURES (LISTS & DICTIONARIES)
# ==========================================
# Estimated CO2e multiplier (kg CO2e per ₹100 spent) by product category
PRODUCT_MULTIPLIERS = {
    "Second-hand Clothing": 0.08,
    "Refillable Home Care": 0.14,
    "Bamboo & Zero-Waste Essentials": 0.16,
    "Organic & Local Groceries": 0.22,
    "Recycled Stationery & Books": 0.25,
    "Ethical Cotton / Khadi Apparel": 0.30,
    "Refurbished Electronics": 0.32,
    "Personal Care & Cosmetics": 0.48,
    "Packaged Snacks & Beverages": 0.55,
    "New Electronics & Gadgets": 0.68,
    "Fast Fashion Clothing": 0.88,
    "Leather Footwear & Bags": 1.15,
}

# Product catalog presets: specific item names, brands, and typical ₹ prices
CATALOG_PRESETS = {
    "Second-hand Clothing": [
        {"name": "Pre-loved Denim Jacket", "brand": "City Thrift Collective", "price": 750.0},
        {"name": "Vintage Cotton Shirt", "brand": "Relove Closet", "price": 450.0},
    ],
    "Refillable Home Care": [
        {"name": "Concentrated Floor Cleaner Refill (1L)", "brand": "EarthRefill", "price": 240.0},
        {"name": "Plant-Based Dish & Laundry Pouch", "brand": "EcoWash India", "price": 380.0},
    ],
    "Bamboo & Zero-Waste Essentials": [
        {"name": "Bamboo Toothbrush Pack (4 pcs)", "brand": "BambooRoots", "price": 220.0},
        {"name": "Steel Straw & Cutlery Travel Kit", "brand": "GreenHabit", "price": 350.0},
    ],
    "Organic & Local Groceries": [
        {"name": "Weekly Seasonal Mandi Basket", "brand": "Local Organic Farm", "price": 850.0},
        {"name": "Unpolished Millets & Pulses (3 kg)", "brand": "Kisan Earth", "price": 520.0},
    ],
    "Recycled Stationery & Books": [
        {"name": "Seed-Paper Notebook Set", "brand": "GreenNote", "price": 280.0},
        {"name": "Pre-owned Reference Book", "brand": "BookSwap", "price": 320.0},
    ],
    "Ethical Cotton / Khadi Apparel": [
        {"name": "Handloom Khadi Kurta", "brand": "Khadi Gramodyog", "price": 1200.0},
        {"name": "Organic Unbleached Cotton Tee", "brand": "ConsciousThread", "price": 890.0},
    ],
    "Refurbished Electronics": [
        {"name": "Certified Refurbished Earbuds", "brand": "RefurbTech", "price": 1800.0},
        {"name": "Refurbished Study Tablet", "brand": "GreenGadgets", "price": 9500.0},
    ],
    "Personal Care & Cosmetics": [
        {"name": "Plastic-Bottled Shampoo & Wash", "brand": "GlowCorp", "price": 650.0},
        {"name": "Synthetic Sunscreen & Serum Set", "brand": "UrbanStyle", "price": 1100.0},
    ],
    "Packaged Snacks & Beverages": [
        {"name": "Imported Chips & Soda Multipack", "brand": "MegaFoods", "price": 480.0},
        {"name": "Bottled Cold Coffee Pack (6x)", "brand": "QuickSip", "price": 420.0},
    ],
    "New Electronics & Gadgets": [
        {"name": "Brand-New Gaming Headphones", "brand": "HyperVolt", "price": 3200.0},
        {"name": "Fast-Charging Power Bank", "brand": "VoltMax", "price": 1900.0},
    ],
    "Fast Fashion Clothing": [
        {"name": "Polyester Graphic T-Shirt", "brand": "TrendZara", "price": 999.0},
        {"name": "Synthetic Party Jacket", "brand": "FlashWear", "price": 2499.0},
    ],
    "Leather Footwear & Bags": [
        {"name": "Genuine Leather Formal Shoes", "brand": "LuxHide", "price": 3400.0},
        {"name": "Leather Messenger Bag", "brand": "RoyalTan", "price": 2900.0},
    ],
}

# Greener swaps with estimated price multiplier & target category for price + CO2 comparison
GREEN_ALTERNATIVES = {
    "Second-hand Clothing": [
        {"swap": "Local Community Cloth Swap", "alt_category": "Second-hand Clothing", "price_factor": 0.50, "note": "Zero new manufacturing emissions"},
        {"swap": "Upcycled / Mended Wardrobe Piece", "alt_category": "Second-hand Clothing", "price_factor": 0.40, "note": "Extends garment lifespan"},
    ],
    "Refillable Home Care": [
        {"swap": "Zero-Waste Soap & Dish Bar", "alt_category": "Bamboo & Zero-Waste Essentials", "price_factor": 0.75, "note": "Eliminates plastic pouches"},
        {"swap": "Bulk Refill Station Top-Up", "alt_category": "Refillable Home Care", "price_factor": 0.85, "note": "Reuses existing bottles"},
    ],
    "Bamboo & Zero-Waste Essentials": [
        {"swap": "Locally Crafted Neem Alternative", "alt_category": "Bamboo & Zero-Waste Essentials", "price_factor": 0.90, "note": "Short local supply chain"},
    ],
    "Organic & Local Groceries": [
        {"swap": "Direct Farmers' Mandi Produce", "alt_category": "Organic & Local Groceries", "price_factor": 0.80, "note": "Less cold-chain & packaging"},
    ],
    "Recycled Stationery & Books": [
        {"swap": "Library Borrow / Second-hand Book", "alt_category": "Recycled Stationery & Books", "price_factor": 0.35, "note": "Lowest per-use footprint"},
    ],
    "Ethical Cotton / Khadi Apparel": [
        {"swap": "Thrifted Handloom / Vintage Khadi", "alt_category": "Second-hand Clothing", "price_factor": 0.55, "note": "Circular reuse + natural fibre"},
    ],
    "Refurbished Electronics": [
        {"swap": "Repair Existing Device / Battery", "alt_category": "Refurbished Electronics", "price_factor": 0.45, "note": "Avoids e-waste & mining"},
    ],
    "Personal Care & Cosmetics": [
        {"swap": "Refillable Herbal / Soap-Bar Kit", "alt_category": "Refillable Home Care", "price_factor": 0.70, "note": "Cuts plastic packaging"},
        {"swap": "Bamboo & Natural Loofah Set", "alt_category": "Bamboo & Zero-Waste Essentials", "price_factor": 0.65, "note": "Biodegradable essentials"},
    ],
    "Packaged Snacks & Beverages": [
        {"swap": "Fresh Local Fruits & Roasted Chana", "alt_category": "Organic & Local Groceries", "price_factor": 0.75, "note": "Avoids multi-layer wrappers"},
    ],
    "New Electronics & Gadgets": [
        {"swap": "Certified Refurbished Model", "alt_category": "Refurbished Electronics", "price_factor": 0.65, "note": "Saves money & manufacturing CO₂"},
        {"swap": "Repair / Upgrade Existing Gear", "alt_category": "Refurbished Electronics", "price_factor": 0.35, "note": "Minimal e-waste impact"},
    ],
    "Fast Fashion Clothing": [
        {"swap": "Curated Thrift / Second-hand Item", "alt_category": "Second-hand Clothing", "price_factor": 0.50, "note": "Much lower CO₂ & cost"},
        {"swap": "Durable Organic Cotton / Khadi", "alt_category": "Ethical Cotton / Khadi Apparel", "price_factor": 0.95, "note": "Longer wear life, no synthetics"},
    ],
    "Leather Footwear & Bags": [
        {"swap": "Cork / Recycled Canvas Alternative", "alt_category": "Ethical Cotton / Khadi Apparel", "price_factor": 0.70, "note": "Lower leather tanning footprint"},
        {"swap": "Cobbler Resole & Repair", "alt_category": "Second-hand Clothing", "price_factor": 0.25, "note": "Restores existing pair cheaply"},
    ],
}

ETHICAL_BRANDS = {
    "thrift", "eco", "green", "earth", "khadi", "organic", "refurb",
    "bamboo", "conscious", "relove", "kisan", "sustainable", "solar", "herbal",
}

ECO_TIPS = [
    "Buying second-hand or repairing items avoids manufacturing emissions from raw material extraction.",
    "Choosing local and seasonal groceries cuts cold-storage and long-haul transport emissions.",
    "Holding onto electronics for an extra year or two significantly lowers their lifetime footprint.",
    "Concentrated refill packs reduce single-use plastic waste and lower shipping weight.",
    "Bamboo grows rapidly without heavy chemical inputs, making it a low-impact material choice.",
]

MOTIVATIONAL_QUOTES = [
    "“We don’t need a handful of people doing zero waste perfectly. We need millions of people doing it imperfectly.” — Anne-Marie Bonneau",
    "“The greatest threat to our planet is the belief that someone else will save it.” — Robert Swan",
    "“Small, mindful choices repeated every day shape a greener world.” — ShopImpact",
]


def get_default_purchases() -> list:
    today = datetime.date.today()
    return [
        {
            "date": today.replace(day=1),
            "product_name": "Weekly Seasonal Mandi Basket",
            "product_type": "Organic & Local Groceries",
            "brand": "Local Organic Farm",
            "price": 850.0,
            "co2_kg": round((850.0 / 100.0) * 0.22, 2),
            "ethical_brand": True,
        },
        {
            "date": today.replace(day=min(4, today.day)),
            "product_name": "Vintage Cotton Shirt",
            "product_type": "Second-hand Clothing",
            "brand": "City Thrift Collective",
            "price": 550.0,
            "co2_kg": round((550.0 / 100.0) * 0.08, 2),
            "ethical_brand": True,
        },
        {
            "date": today.replace(day=min(7, today.day)),
            "product_name": "Concentrated Floor Cleaner Refill",
            "product_type": "Refillable Home Care",
            "brand": "EarthRefill",
            "price": 320.0,
            "co2_kg": round((320.0 / 100.0) * 0.14, 2),
            "ethical_brand": True,
        },
        {
            "date": today.replace(day=min(10, today.day)),
            "product_name": "Polyester Graphic T-Shirt",
            "product_type": "Fast Fashion Clothing",
            "brand": "TrendZara",
            "price": 999.0,
            "co2_kg": round((999.0 / 100.0) * 0.88, 2),
            "ethical_brand": False,
        },
    ]


# ==========================================
# 3. SESSION STATE INITIALIZATION
# ==========================================
if "purchases" not in st.session_state:
    st.session_state.purchases = get_default_purchases()

if "last_tip" not in st.session_state:
    st.session_state.last_tip = random.choice(ECO_TIPS)

if "last_quote" not in st.session_state:
    st.session_state.last_quote = random.choice(MOTIVATIONAL_QUOTES)

if "last_action_positive" not in st.session_state:
    st.session_state.last_action_positive = True


# ==========================================
# 4. MODULAR LOGIC FUNCTIONS
# ==========================================
def is_ethical_brand(brand_name: str) -> bool:
    """Checks if a brand name reflects eco/ethical keywords."""
    cleaned = brand_name.strip().lower()
    if not cleaned:
        return False
    return any(keyword in cleaned for keyword in ETHICAL_BRANDS)


def calculate_co2_kg(product_type: str, price: float) -> float:
    """Calculates estimated CO2e in kg based on product type multiplier and price (₹)."""
    multiplier = PRODUCT_MULTIPLIERS.get(product_type, 0.40)
    return round((price / 100.0) * multiplier, 2)


def add_purchase(
    product_name: str,
    product_type: str,
    brand: str,
    price: float,
    purchase_date: datetime.date,
) -> dict:
    """Creates and appends a purchase record to session_state.purchases."""
    co2_val = calculate_co2_kg(product_type, price)
    ethical_flag = is_ethical_brand(brand)
    multiplier = PRODUCT_MULTIPLIERS.get(product_type, 0.40)

    record = {
        "date": purchase_date,
        "product_name": product_name.strip() if product_name.strip() else product_type,
        "product_type": product_type,
        "brand": brand.strip() if brand.strip() else "Unbranded / General",
        "price": round(float(price), 2),
        "co2_kg": co2_val,
        "ethical_brand": ethical_flag,
    }
    st.session_state.purchases.append(record)
    st.session_state.last_tip = random.choice(ECO_TIPS)
    st.session_state.last_quote = random.choice(MOTIVATIONAL_QUOTES)
    st.session_state.last_action_positive = (multiplier <= 0.32) or ethical_flag
    return record


def filter_month_purchases(purchases: list, year: int, month: int) -> list:
    """Returns purchases belonging to the selected year and month."""
    return [
        p for p in purchases
        if p["date"].year == year and p["date"].month == month
    ]


def evaluate_badges(month_purchases: list, monthly_co2_budget: float) -> tuple[list, list]:
    """Evaluates earned and locked sustainability badges for the month."""
    earned = []
    locked = []

    if not month_purchases:
        return earned, [
            ("Eco Saver of the Month", "Keep monthly CO₂ within your target budget."),
            ("Low Impact Shopper", "Make at least half of your buys in low-impact categories."),
            ("Mindful Brand Champion", "Support at least 2 conscious or ethical brands."),
        ]

    total_co2 = sum(p["co2_kg"] for p in month_purchases)
    ethical_count = sum(1 for p in month_purchases if p["ethical_brand"])
    low_impact_count = sum(
        1 for p in month_purchases if PRODUCT_MULTIPLIERS.get(p["product_type"], 0.5) <= 0.25
    )

    if total_co2 <= monthly_co2_budget:
        earned.append(("Eco Saver of the Month", "Monthly CO₂ stayed within your target budget!"))
    else:
        locked.append(("Eco Saver of the Month", f"{round(total_co2 - monthly_co2_budget, 2)} kg CO₂e over target."))

    needed_low = max(1, len(month_purchases) // 2)
    if low_impact_count >= needed_low:
        earned.append(("Low Impact Shopper", "Most of your logged buys are lower-impact categories."))
    else:
        locked.append(("Low Impact Shopper", f"Log {needed_low - low_impact_count} more low-impact buy(s)."))

    if ethical_count >= 2:
        earned.append(("Mindful Brand Champion", "Consistently supporting conscious & ethical brands."))
    else:
        locked.append(("Mindful Brand Champion", f"Log {2 - ethical_count} more ethical-brand buy(s)."))

    return earned, locked


def build_price_comparison_df(product_type: str, base_price: float) -> pd.DataFrame:
    """Builds a price and CO2 comparison table between current choice and greener swaps."""
    base_co2 = calculate_co2_kg(product_type, base_price)
    rows = [
        {
            "Option": f"Current: {product_type}",
            "Price (₹)": round(base_price, 2),
            "Est. CO₂ (kg)": base_co2,
            "₹ Saved": 0.0,
            "CO₂ Saved (kg)": 0.0,
            "Note": "Planned baseline item",
        }
    ]
    for alt in GREEN_ALTERNATIVES.get(product_type, []):
        alt_price = round(base_price * alt["price_factor"], 2)
        alt_co2 = calculate_co2_kg(alt["alt_category"], alt_price)
        rows.append(
            {
                "Option": f"🌱 {alt['swap']}",
                "Price (₹)": alt_price,
                "Est. CO₂ (kg)": alt_co2,
                "₹ Saved": round(base_price - alt_price, 2),
                "CO₂ Saved (kg)": round(max(0.0, base_co2 - alt_co2), 2),
                "Note": alt["note"],
            }
        )
    return pd.DataFrame(rows)


def draw_turtle_badge_image(mode: str, high_contrast: bool) -> Image.Image:
    """
    Draws an eco badge/leaf/footprint using Python's turtle graphics and converts it to a PIL Image.
    Falls back cleanly to Pillow drawing on headless servers without a display.
    """
    bg_color = "#121212" if high_contrast else "#F4F1EA"
    outline_color = "#FFFFFF" if high_contrast else "#1E3A2F"

    if mode == "star":
        fill_color = "#F4B400"
        label_txt = "Eco Champion Star"
    elif mode == "leaf":
        fill_color = "#4CAF50"
        label_txt = "Eco Leaf Emblem"
    else:
        fill_color = "#D9822B"
        label_txt = "Carbon Footprint"

    if TURTLE_AVAILABLE:
        try:
            screen = turtle.Screen()
            screen.setup(width=260, height=220)
            screen.bgcolor(bg_color)
            screen.tracer(0)

            t = turtle.Turtle()
            t.hideturtle()
            t.pensize(3)
            t.pencolor(outline_color)
            t.fillcolor(fill_color)

            if mode == "star":
                t.penup()
                t.goto(-50, 18)
                t.setheading(0)
                t.pendown()
                t.begin_fill()
                for _ in range(5):
                    t.forward(100)
                    t.right(144)
                t.end_fill()
            elif mode == "leaf":
                t.penup()
                t.goto(0, -65)
                t.pendown()
                t.setheading(60)
                t.begin_fill()
                t.circle(75, 90)
                t.left(90)
                t.circle(75, 90)
                t.end_fill()

                t.penup()
                t.goto(0, -65)
                t.setheading(90)
                t.pendown()
                t.forward(115)
            else:
                t.penup()
                t.goto(0, -60)
                t.setheading(0)
                t.pendown()
                t.begin_fill()
                t.circle(38)
                t.end_fill()

            screen.update()
            canvas = screen.getcanvas()
            ps_data = canvas.postscript(colormode="color")
            screen.bye()

            img = Image.open(io.BytesIO(ps_data.encode("utf-8"))).convert("RGB")
            return img.resize((260, 220))
        except Exception:
            pass

    img = Image.new("RGB", (260, 220), color=bg_color)
    draw = ImageDraw.Draw(img)
    draw.ellipse([65, 35, 195, 165], fill=fill_color, outline=outline_color, width=4)
    draw.line([(130, 50), (130, 185)], fill=outline_color, width=3)
    draw.text((68, 188), label_txt, fill=outline_color)
    return img


def purchases_to_csv(purchases: list) -> bytes:
    """Converts purchase records into downloadable CSV bytes."""
    return pd.DataFrame(purchases).to_csv(index=False).encode("utf-8")


# ==========================================
# 5. STYLING (EARTHY PALETTE + HIGH CONTRAST)
# ==========================================
high_contrast_mode = st.sidebar.toggle("High-Contrast Accessibility Mode", value=False)

if high_contrast_mode:
    bg_main = "#111613"
    card_bg = "#1D2620"
    text_main = "#F7FAF7"
    accent_green = "#6EE787"
    accent_sand = "#253129"
    border_col = "#A3E635"
else:
    bg_main = "#F6F3EC"
    card_bg = "#FFFDF9"
    text_main = "#1F2D24"
    accent_green = "#2E6F40"
    accent_sand = "#EAE4D7"
    border_col = "#C8D5C5"

st.markdown(
    f"""
    <style>
        .stApp {{
            background-color: {bg_main};
            color: {text_main};
        }}
        .shop-card {{
            background-color: {card_bg};
            border: 1.5px solid {border_col};
            border-radius: 14px;
            padding: 18px;
            margin-bottom: 14px;
        }}
        .big-title {{
            font-size: 2.1rem;
            font-weight: 800;
            color: {accent_green};
            margin-bottom: 0.2rem;
        }}
        .sub-caption {{
            font-size: 1.05rem;
            opacity: 0.9;
            margin-bottom: 1rem;
        }}
        .info-pill {{
            display: inline-block;
            background-color: {accent_sand};
            color: {text_main};
            border: 1px solid {border_col};
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 0.85rem;
            font-weight: 600;
            margin-right: 6px;
            margin-top: 4px;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# 6. HEADER & SIDEBAR CONTROLS
# ==========================================
st.markdown('<div class="big-title">🌿 ShopImpact</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-caption">Mindful, eco-conscious shopping tracker — estimate CO₂ impact, compare greener prices, and earn eco badges.</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Monthly Settings & Filters")
    today = datetime.date.today()
    selected_year = st.selectbox("Year", options=[today.year - 1, today.year, today.year + 1], index=1)
    selected_month = st.selectbox(
        "Month",
        options=list(range(1, 13)),
        index=today.month - 1,
        format_func=lambda m: datetime.date(2026, m, 1).strftime("%B"),
    )
    monthly_co2_budget = st.slider(
        "Monthly CO₂ Target (kg CO₂e)",
        min_value=2.0,
        max_value=50.0,
        value=15.0,
        step=0.5,
    )
    show_all_history = st.checkbox("Show all-time purchases table", value=False)

    st.divider()
    st.subheader("CSV Data")
    if st.session_state.purchases:
        st.download_button(
            "Download CSV",
            data=purchases_to_csv(st.session_state.purchases),
            file_name=f"shopimpact_{selected_year}_{selected_month:02d}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    uploaded_csv = st.file_uploader("Upload Purchases CSV", type=["csv"])
    if uploaded_csv is not None:
        try:
            df_csv = pd.read_csv(uploaded_csv)
            req = {"date", "product_type", "brand", "price"}
            if req.issubset(df_csv.columns):
                loaded = []
                for _, r in df_csv.iterrows():
                    p_type = str(r["product_type"])
                    p_price = float(r["price"])
                    p_brand = str(r["brand"])
                    p_name = str(r["product_name"]) if "product_name" in df_csv.columns else p_type
                    p_date = pd.to_datetime(r["date"]).date()
                    loaded.append(
                        {
                            "date": p_date,
                            "product_name": p_name,
                            "product_type": p_type,
                            "brand": p_brand,
                            "price": round(p_price, 2),
                            "co2_kg": calculate_co2_kg(p_type, p_price),
                            "ethical_brand": is_ethical_brand(p_brand),
                        }
                    )
                st.session_state.purchases = loaded
                st.success(f"Imported {len(loaded)} purchases.")
            else:
                st.error("CSV needs columns: date, product_type, brand, price.")
        except Exception as exc:
            st.error(f"CSV error: {exc}")

    st.divider()
    b1, b2 = st.columns(2)
    with b1:
        if st.button("Undo Last", use_container_width=True) and st.session_state.purchases:
            st.session_state.purchases.pop()
            st.rerun()
    with b2:
        if st.button("Reset Demo", use_container_width=True):
            st.session_state.purchases = get_default_purchases()
            st.rerun()

# ==========================================
# 7. TOP SECTION: PLANNED PURCHASE INPUTS
# ==========================================
st.markdown('<div class="shop-card">', unsafe_allow_html=True)
st.subheader("1. Log a Planned Purchase")

p_col1, p_col2 = st.columns([1.4, 2.6])
with p_col1:
    product_type = st.selectbox(
        "Product Type",
        options=list(PRODUCT_MULTIPLIERS.keys()),
    )
with p_col2:
    presets = CATALOG_PRESETS.get(product_type, [])
    preset_options = ["Custom Product"] + [
        f"{item['name']} ({item['brand']}) — ₹{item['price']:,.0f}" for item in presets
    ]
    selected_preset = st.selectbox("Sample Product Catalog (Optional)", options=preset_options)

default_prod_name = ""
default_brand = ""
default_price = 500.0
if selected_preset != "Custom Product":
    p_idx = preset_options.index(selected_preset) - 1
    default_prod_name = presets[p_idx]["name"]
    default_brand = presets[p_idx]["brand"]
    default_price = float(presets[p_idx]["price"])

with st.form("purchase_form", clear_on_submit=False):
    col_a, col_b, col_c, col_d = st.columns([2.1, 1.8, 1.3, 1.3])

    with col_a:
        product_name_input = st.text_input(
            "Product Name",
            value=default_prod_name,
            placeholder="e.g., Cotton Kurta, Refurbished Earbuds",
        )
    with col_b:
        brand_input = st.text_input(
            "Brand Name",
            value=default_brand,
            placeholder="e.g., EarthRefill, Local Thrift, BrandX",
        )
    with col_c:
        price_input = st.number_input(
            "Price (₹)",
            min_value=10.0,
            max_value=500000.0,
            value=default_price,
            step=50.0,
        )
    with col_d:
        purchase_date = st.date_input(
            "Purchase Date",
            value=today,
        )

    preview_co2 = calculate_co2_kg(product_type, price_input)
    brand_status = "Ethical / Eco Brand" if is_ethical_brand(brand_input) else "Standard Brand"
    st.markdown(
        f'<span class="info-pill">Est. Footprint: {preview_co2:.2f} kg CO₂e</span>'
        f'<span class="info-pill">Multiplier: {PRODUCT_MULTIPLIERS[product_type]:.2f} kg/₹100</span>'
        f'<span class="info-pill">{brand_status}</span>',
        unsafe_allow_html=True,
    )

    submitted = st.form_submit_button("Add Purchase & Update Impact", type="primary")

if submitted:
    logged = add_purchase(
        product_name=product_name_input,
        product_type=product_type,
        brand=brand_input,
        price=price_input,
        purchase_date=purchase_date,
    )
    st.success(
        f"Logged **{logged['product_name']}** ({logged['brand']}) for **₹{logged['price']:,.2f}** — "
        f"Estimated impact: **{logged['co2_kg']:.2f} kg CO₂e**."
    )

st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# 8. MAIN BODY: CENTER DASHBOARD + SIDE BADGES & TURTLE
# ==========================================
month_records = filter_month_purchases(st.session_state.purchases, selected_year, selected_month)
total_spend = sum(p["price"] for p in month_records)
total_co2 = round(sum(p["co2_kg"] for p in month_records), 2)
ethical_buys = sum(1 for p in month_records if p["ethical_brand"])

dash_col, side_col = st.columns([2.1, 1.1], gap="large")

with dash_col:
    st.markdown('<div class="shop-card">', unsafe_allow_html=True)
    month_label = datetime.date(selected_year, selected_month, 1).strftime("%B %Y")
    st.subheader(f"2. Monthly Impact Dashboard — {month_label}")

    m1, m2, m3 = st.columns(3)
    m1.metric("Monthly Spend", f"₹{total_spend:,.2f}")
    m2.metric("Estimated CO₂", f"{total_co2:.2f} kg CO₂e", delta=f"Target: {monthly_co2_budget:.1f} kg")
    m3.metric("Ethical Brand Buys", f"{ethical_buys} / {len(month_records)}")

    progress_ratio = min(total_co2 / monthly_co2_budget, 1.0) if monthly_co2_budget > 0 else 0.0
    st.progress(progress_ratio, text=f"CO₂ Budget Usage: {(total_co2 / monthly_co2_budget * 100) if monthly_co2_budget else 0:.0f}%")

    if month_records:
        df_month = pd.DataFrame(month_records)
        df_month["date"] = pd.to_datetime(df_month["date"])

        g_tab1, g_tab2, g_tab3, g_tab4 = st.tabs(
            ["CO₂ by Category", "Cumulative Trend", "Spend vs. CO₂", "Purchases Table"]
        )

        with g_tab1:
            by_category = df_month.groupby("product_type", as_index=False)["co2_kg"].sum()
            st.bar_chart(by_category.set_index("product_type"))

        with g_tab2:
            daily_co2 = df_month.groupby("date", as_index=False)["co2_kg"].sum().sort_values("date")
            daily_co2["Cumulative CO₂"] = daily_co2["co2_kg"].cumsum()
            daily_co2["Monthly Target"] = monthly_co2_budget
            st.line_chart(daily_co2.set_index("date")[["Cumulative CO₂", "Monthly Target"]])

        with g_tab3:
            by_spend = df_month.groupby("product_type", as_index=False)[["price"]].sum()
            st.bar_chart(by_spend.set_index("product_type"))

        with g_tab4:
            display_records = st.session_state.purchases if show_all_history else month_records
            st.dataframe(pd.DataFrame(display_records), use_container_width=True, hide_index=True)
    else:
        st.info("No purchases logged for this month yet. Add one above to see your live dashboard!")

    st.markdown("</div>", unsafe_allow_html=True)

    # Price Comparison & Greener Alternatives Section
    st.markdown('<div class="shop-card">', unsafe_allow_html=True)
    st.subheader("3. Price & CO₂ Comparison — Greener Alternatives")
    st.write(f"Comparing **₹{price_input:,.2f}** on **{product_type}** against lower-impact swaps:")

    comp_df = build_price_comparison_df(product_type, price_input)
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    if len(comp_df) > 1:
        st.bar_chart(comp_df.set_index("Option")[["Est. CO₂ (kg)"]])

    for alt in GREEN_ALTERNATIVES.get(product_type, []):
        st.markdown(f"- 🌱 **{alt['swap']}** — {alt['note']}")
    st.markdown("</div>", unsafe_allow_html=True)

with side_col:
    st.markdown('<div class="shop-card">', unsafe_allow_html=True)
    st.subheader("4. Eco Badges & Turtle Emblem")

    earned_badges, locked_badges = evaluate_badges(month_records, monthly_co2_budget)

    if len(earned_badges) >= 2 and total_co2 <= monthly_co2_budget:
        turtle_mode = "star"
    elif st.session_state.last_action_positive and total_co2 <= monthly_co2_budget:
        turtle_mode = "leaf"
    else:
        turtle_mode = "footprint"

    turtle_img = draw_turtle_badge_image(
        mode=turtle_mode,
        high_contrast=high_contrast_mode,
    )
    st.image(turtle_img, caption="Turtle Eco Emblem", use_container_width=True)

    if earned_badges:
        for badge_title, badge_desc in earned_badges:
            st.success(f"🏅 **{badge_title}** — {badge_desc}")
    else:
        st.warning("Keep your monthly CO₂ within target or pick greener categories to unlock badges!")

    if locked_badges:
        with st.expander("Next badges to unlock"):
            for l_title, l_hint in locked_badges:
                st.markdown(f"- **{l_title}:** {l_hint}")

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="shop-card">', unsafe_allow_html=True)
    st.subheader("💡 Eco Tip & Inspiration")
    st.write(st.session_state.last_tip)
    st.divider()
    st.caption(st.session_state.last_quote)
    st.markdown("</div>", unsafe_allow_html=True)
