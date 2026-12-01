import datetime
import io
import random
import streamlit as st
import pandas as pd
from PIL import Image, ImageDraw

try:
    import turtle
    TURTLE_AVAILABLE = True
except Exception:
    TURTLE_AVAILABLE = False

# ==========================================
# PAGE CONFIGURATION
# ==========================================
st.set_page_config(
    page_title="ShopImpact — Conscious Shopping Dashboard",
    page_icon="🌿",
    layout="wide",
)

# ==========================================
# CORE DATA STRUCTURES (LISTS & DICTIONARIES)
# ==========================================
# Estimated CO2e multiplier (kg CO2e per ₹100 spent) by product type
PRODUCT_MULTIPLIERS = {
    "Second-hand Clothing": 0.08,
    "Refillable Home Care": 0.15,
    "Organic Groceries": 0.22,
    "Electronics & Gadgets": 0.65,
    "Fast Fashion Clothing": 0.85,
    "Leather Footwear & Bags": 1.15,
}

# Greener alternatives by product type
GREEN_ALTERNATIVES = {
    "Second-hand Clothing": [
        "Curated thrift swaps & local circular wardrobes",
        "Mending & upcycling existing garments",
    ],
    "Refillable Home Care": [
        "Concentrated plant-based refill pouches",
        "Zero-waste soap & detergent bars",
    ],
    "Organic Groceries": [
        "Seasonal local mandi / farmers' market produce",
        "Bulk grains & pulses bought with cloth bags",
    ],
    "Electronics & Gadgets": [
        "Certified refurbished devices with warranty",
        "Repairing existing gear or extending device lifespan",
    ],
    "Fast Fashion Clothing": [
        "Thrifted / second-hand apparel",
        "Ethically made organic cotton or linen basics",
    ],
    "Leather Footwear & Bags": [
        "Piñatex / cork / recycled canvas accessories",
        "Repairing & resoling durable existing footwear",
    ],
}

# Ethical / lower-impact brand keywords or names
ETHICAL_BRANDS = {
    "thrift",
    "eco",
    "green",
    "earth",
    "khadi",
    "organic",
    "refurb",
    "bamboo",
    "conscious",
}

ECO_TIPS = [
    "Buying second-hand or repairing items avoids manufacturing emissions from raw material extraction.",
    "Choosing local and seasonal groceries cuts cold-storage and long-haul transport emissions.",
    "Holding onto electronics for an extra year or two significantly lowers their lifetime footprint.",
    "Refill packs reduce single-use plastic waste and lower shipping weight.",
]

MOTIVATIONAL_QUOTES = [
    "“We don’t need a handful of people doing zero waste perfectly. We need millions of people doing it imperfectly.” — Anne-Marie Bonneau",
    "“The greatest threat to our planet is the belief that someone else will save it.” — Robert Swan",
    "“Small, mindful choices repeated every day shape a greener world.” — ShopImpact",
]

SAMPLE_PURCHASES = [
    {
        "date": datetime.date.today().replace(day=1),
        "product_type": "Organic Groceries",
        "brand": "Local Organic Farm",
        "price": 850.0,
        "co2_kg": round((850.0 / 100.0) * 0.22, 2),
        "ethical_brand": True,
    },
    {
        "date": datetime.date.today().replace(day=min(5, datetime.date.today().day)),
        "product_type": "Second-hand Clothing",
        "brand": "City Thrift Collective",
        "price": 600.0,
        "co2_kg": round((600.0 / 100.0) * 0.08, 2),
        "ethical_brand": True,
    },
    {
        "date": datetime.date.today().replace(day=min(10, datetime.date.today().day)),
        "product_type": "Refillable Home Care",
        "brand": "EarthRefill",
        "price": 420.0,
        "co2_kg": round((420.0 / 100.0) * 0.15, 2),
        "ethical_brand": True,
    },
]

# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================
if "purchases" not in st.session_state:
    st.session_state.purchases = list(SAMPLE_PURCHASES)

if "last_tip" not in st.session_state:
    st.session_state.last_tip = random.choice(ECO_TIPS)

if "last_quote" not in st.session_state:
    st.session_state.last_quote = random.choice(MOTIVATIONAL_QUOTES)


# ==========================================
# MODULAR LOGIC FUNCTIONS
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


def add_purchase(product_type: str, brand: str, price: float, purchase_date: datetime.date) -> dict:
    """Creates and appends a purchase record to session_state.purchases."""
    co2_val = calculate_co2_kg(product_type, price)
    record = {
        "date": purchase_date,
        "product_type": product_type,
        "brand": brand.strip() if brand.strip() else "Unbranded / General",
        "price": round(float(price), 2),
        "co2_kg": co2_val,
        "ethical_brand": is_ethical_brand(brand),
    }
    st.session_state.purchases.append(record)
    st.session_state.last_tip = random.choice(ECO_TIPS)
    st.session_state.last_quote = random.choice(MOTIVATIONAL_QUOTES)
    return record


def filter_month_purchases(purchases: list, year: int, month: int) -> list:
    """Returns purchases belonging to the selected year and month."""
    return [
        p for p in purchases
        if p["date"].year == year and p["date"].month == month
    ]


def evaluate_badges(month_purchases: list, monthly_co2_budget: float) -> list:
    """Evaluates earned sustainability badges based on monthly CO2 and ethical choices."""
    badges = []
    if not month_purchases:
        return badges

    total_co2 = sum(p["co2_kg"] for p in month_purchases)
    ethical_count = sum(1 for p in month_purchases if p["ethical_brand"])
    low_impact_count = sum(
        1 for p in month_purchases if PRODUCT_MULTIPLIERS.get(p["product_type"], 0.5) <= 0.25
    )

    if total_co2 <= monthly_co2_budget:
        badges.append(("Eco Saver of the Month", "Monthly CO₂ stayed within your target budget!"))

    if low_impact_count >= max(1, len(month_purchases) // 2):
        badges.append(("Low Impact Shopper", "Most of your logged buys are lower-impact categories."))

    if ethical_count >= 2:
        badges.append(("Mindful Brand Champion", "Consistently supporting conscious & ethical brands."))

    return badges


def draw_turtle_badge_image(earned_positive_choice: bool, high_contrast: bool) -> Image.Image:
    """
    Attempts to draw a leaf/badge using Python's turtle graphics and convert it to a PIL Image.
    Falls back cleanly to Pillow drawing if headless Turtle cannot open a window.
    """
    bg_color = "#121212" if high_contrast else "#F4F1EA"
    leaf_fill = "#4CAF50" if earned_positive_choice else "#D9822B"
    outline_color = "#FFFFFF" if high_contrast else "#1E3A2F"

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
            t.fillcolor(leaf_fill)

            # Draw a stylized leaf / eco emblem
            t.penup()
            t.goto(0, -65)
            t.pendown()
            t.setheading(60)
            t.begin_fill()
            t.circle(75, 90)
            t.left(90)
            t.circle(75, 90)
            t.end_fill()

            # Center vein
            t.penup()
            t.goto(0, -65)
            t.setheading(90)
            t.pendown()
            t.forward(115)

            screen.update()
            canvas = screen.getcanvas()
            ps_data = canvas.postscript(colormode="color")
            screen.bye()

            img = Image.open(io.BytesIO(ps_data.encode("utf-8"))).convert("RGB")
            return img.resize((260, 220))
        except Exception:
            pass

    # Fallback Pillow badge drawing (used when no display server is available)
    img = Image.new("RGB", (260, 220), color=bg_color)
    draw = ImageDraw.Draw(img)
    draw.ellipse([65, 35, 195, 165], fill=leaf_fill, outline=outline_color, width=4)
    draw.line([(130, 50), (130, 185)], fill=outline_color, width=3)
    draw.text((62, 185), "Eco Leaf Emblem", fill=outline_color)
    return img


# ==========================================
# STYLING (EARTHY PALETTE + HIGH CONTRAST)
# ==========================================
high_contrast_mode = st.sidebar.toggle("High-Contrast Accessibility Mode", value=False)

if high_contrast_mode:
    bg_main = "#111613"
    card_bg = "#1D2620"
    text_main = "#F7FAF7"
    accent_green = "#6EE787"
    border_col = "#A3E635"
else:
    bg_main = "#F6F3EC"
    card_bg = "#FFFDF9"
    text_main = "#1F2D24"
    accent_green = "#2E6F40"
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
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# HEADER & SIDEBAR CONTROLS
# ==========================================
st.markdown('<div class="big-title">🌿 ShopImpact</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-caption">Mindful, eco-conscious shopping tracker — estimate CO₂ impact, spot greener swaps, and earn eco badges.</div>',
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

    if st.button("Reset Demo Data"):
        st.session_state.purchases = list(SAMPLE_PURCHASES)
        st.rerun()

# ==========================================
# TOP SECTION: PLANNED PURCHASE INPUTS
# ==========================================
st.markdown('<div class="shop-card">', unsafe_allow_html=True)
st.subheader("1. Log a Planned Purchase")

with st.form("purchase_form", clear_on_submit=True):
    col_a, col_b, col_c, col_d = st.columns([2.2, 2.0, 1.5, 1.5])

    with col_a:
        product_type = st.selectbox(
            "Product Type",
            options=list(PRODUCT_MULTIPLIERS.keys()),
        )
    with col_b:
        brand_input = st.text_input(
            "Brand Name",
            placeholder="e.g., EarthRefill, Local Thrift, BrandX",
        )
    with col_c:
        price_input = st.number_input(
            "Price (₹)",
            min_value=10.0,
            max_value=500000.0,
            value=500.0,
            step=50.0,
        )
    with col_d:
        purchase_date = st.date_input(
            "Purchase Date",
            value=today,
        )

    # Instant preview inside form
    preview_co2 = calculate_co2_kg(product_type, price_input)
    st.caption(f"Estimated footprint for this item: **{preview_co2:.2f} kg CO₂e**")

    submitted = st.form_submit_button("Add Purchase & Update Impact", type="primary")

if submitted:
    logged = add_purchase(product_type, brand_input, price_input, purchase_date)
    st.success(
        f"Logged **{logged['product_type']}** ({logged['brand']}) for **₹{logged['price']:,.2f}** — "
        f"Estimated impact: **{logged['co2_kg']:.2f} kg CO₂e**."
    )

st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# MAIN BODY: CENTER DASHBOARD + SIDE BADGES & TURTLE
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
        by_category = df_month.groupby("product_type", as_index=False)["co2_kg"].sum()

        st.markdown("**CO₂ Footprint by Product Type (kg CO₂e)**")
        st.bar_chart(by_category.set_index("product_type"))

        display_records = st.session_state.purchases if show_all_history else month_records
        st.markdown("**Logged Purchases**")
        st.dataframe(pd.DataFrame(display_records), use_container_width=True, hide_index=True)
    else:
        st.info("No purchases logged for this month yet. Add one above to see your live dashboard!")

    st.markdown("</div>", unsafe_allow_html=True)

    # Greener Alternatives Section
    st.markdown('<div class="shop-card">', unsafe_allow_html=True)
    st.subheader("3. Greener Alternatives for Your Choice")
    st.write(f"Selected category: **{product_type}**")
    for alt in GREEN_ALTERNATIVES.get(product_type, []):
        st.markdown(f"- 🌱 {alt}")
    st.markdown("</div>", unsafe_allow_html=True)

with side_col:
    st.markdown('<div class="shop-card">', unsafe_allow_html=True)
    st.subheader("4. Eco Badges & Turtle Emblem")

    earned_badges = evaluate_badges(month_records, monthly_co2_budget)
    positive_choice = len(earned_badges) > 0 and total_co2 <= monthly_co2_budget

    turtle_img = draw_turtle_badge_image(
        earned_positive_choice=positive_choice,
        high_contrast=high_contrast_mode,
    )
    st.image(turtle_img, caption="Turtle Eco Emblem", use_container_width=True)

    if earned_badges:
        for badge_title, badge_desc in earned_badges:
            st.success(f"🏅 **{badge_title}** — {badge_desc}")
    else:
        st.warning("Keep your monthly CO₂ within target or pick greener categories to unlock badges!")

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="shop-card">', unsafe_allow_html=True)
    st.subheader("💡 Eco Tip & Inspiration")
    st.write(st.session_state.last_tip)
    st.divider()
    st.caption(st.session_state.last_quote)
    st.markdown("</div>", unsafe_allow_html=True)