import streamlit as st
import pandas as pd

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(page_title="Student Food Price Comparison", page_icon="🛒", layout="wide")

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp { background-color: #f5f8f5; color: #1f2a22; }
h1, h2, h3 { color: #176b3a; }
[data-testid="stSidebar"] { background-color: #e8f3e9; }
.stButton button { background-color: #188447; color: white; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

# ---------------- DATA ----------------


def sample_data():
    products = {
        "Cooking Oil": [85, 90, 78, 95, 88],
        "Sugar": [32, 35, 30, 38, 34],
        "Rice": [65, 70, 60, 75, 68],
    }
    shops = ["Shoprite", "Boxer", "PicknPay", "Spar", "OK Foods"]
    return pd.DataFrame(products, index=shops).astype(float)


def read_upload(file):
    """Check an uploaded CSV. Returns (table, number of bad prices)."""
    data = pd.read_csv(file, index_col=0)
    if data.empty or len(data.columns) == 0:
        raise ValueError("The file needs shop names, then at least one product column.")
    if data.index.isna().any() or data.index.duplicated().any():
        raise ValueError("Every row needs its own shop name.")
    data = data.apply(pd.to_numeric, errors="coerce")
    data = data.where((data > 0) & (data < float("inf"))).astype(float)
    if data.isna().all().all():
        raise ValueError("No valid prices were found.")
    return data, int(data.isna().sum().sum())


def finish(message):
    st.session_state.message = message
    st.rerun()


# Each visitor gets their own copy of the data
if "df" not in st.session_state:
    st.session_state.df = sample_data()

df = st.session_state.df

# ---------------- SIDEBAR ----------------

st.sidebar.title("🛒 Food Price Finder")
st.sidebar.write("Student Shopping Assistant")

page = st.sidebar.radio(
    "Navigation",
    ["Home", "Compare Prices", "Shopping Basket", "Price Charts", "Manage Products"],
)

st.sidebar.divider()
st.sidebar.caption("STA 321 Statistical Computing")

if "message" in st.session_state:
    st.success(st.session_state.pop("message"))

# ---------------- HOME ----------------

if page == "Home":
    st.title("🛒 Student Food Price Comparison")
    st.subheader("Shop smarter. Save more.")
    st.write("Compare food prices across supermarkets and find the best deals for your budget.")

    col1, col2, col3 = st.columns(3)
    col1.metric("Supermarkets", len(df))
    col2.metric("Products", len(df.columns))
    col3.metric("Cheapest product price", f"E{df.min().min():.2f}")

    st.subheader("Product Price Overview")
    st.dataframe(df, width="stretch")

    st.subheader("Upload your own prices")
    st.write("CSV file: first column = shop names, other columns = products, prices in Emalangeni.")
    upload = st.file_uploader("Choose a CSV file", type="csv")
    if upload is not None and st.button("Use this file"):
        try:
            new_data, bad = read_upload(upload)
        except Exception as error:
            st.error(f"Could not use this file: {error}")
        else:
            st.session_state.df = new_data
            finish(f"File loaded. {bad} missing or invalid price(s) were left blank.")

# ---------------- COMPARE PRICES ----------------

elif page == "Compare Prices":
    st.title("🔎 Compare Product Prices")
    search = st.text_input("Search for a product").strip()
    matches = [p for p in df.columns if search.lower() in p.lower()]

    if not search:
        st.info("Enter a product name to begin.")
    elif not matches:
        st.warning("Product not found.")
    else:
        product = st.selectbox("Select product", matches)
        prices = df[product].dropna().sort_values()
        if prices.empty:
            st.warning("No prices for this product yet.")
        else:
            col1, col2 = st.columns(2)
            col1.metric("Cheapest price", f"E{prices.min():.2f}")
            col2.metric("Most expensive price", f"E{prices.max():.2f}")
            st.dataframe(prices.rename("Price (E)"), width="stretch")
            st.success(f"Cheapest shop: {prices.idxmin()}")
            st.bar_chart(prices)

# ---------------- SHOPPING BASKET ----------------

elif page == "Shopping Basket":
    st.title("🧺 Shopping Basket")
    selected = st.multiselect("Choose products", list(df.columns))
    budget = st.number_input("Enter your budget (E)", min_value=0.0, value=200.0)

    if not selected:
        st.info("Choose products to calculate your basket.")
    else:
        st.subheader("Product quantities")
        quantities = {
            p: st.number_input(f"Quantity of {p}", min_value=1, value=1, key=f"qty_{p}")
            for p in selected
        }

        # Only compare shops that have a price for every chosen product
        available = df[selected].dropna()
        if available.empty:
            st.warning("No shop has prices for all of these products.")
        else:
            results = available.mul(pd.Series(quantities)).sum(axis=1).sort_values()
            st.subheader("Basket comparison")
            st.dataframe(results.rename("Basket total (E)"), width="stretch")
            st.bar_chart(results)

            total = results.min()
            st.success(f"Best shop: {results.idxmin()} with a total of E{total:.2f}")
            if total <= budget:
                st.success("Your basket is within budget!")
            else:
                st.warning(f"You are E{total - budget:.2f} over your budget.")
            st.metric("Potential savings", f"E{results.max() - total:.2f}")

# ---------------- PRICE CHARTS ----------------

elif page == "Price Charts":
    st.title("📊 Price Comparison Charts")
    product = st.selectbox("Choose a product", list(df.columns))
    st.bar_chart(df[product], x_label="Supermarket", y_label="Price (E)")
    st.subheader("Summary (E)")
    st.dataframe(df.describe().loc[["mean", "50%", "min", "max", "std"]]
                 .rename(index={"50%": "median"}).round(2), width="stretch")

# ---------------- MANAGE PRODUCTS ----------------

elif page == "Manage Products":
    st.title("⚙️ Manage Products")
    st.dataframe(df, width="stretch")
    st.download_button("Download prices (CSV)", df.to_csv(), "student_food_prices.csv", "text/csv")
    st.divider()

    action = st.selectbox("Choose an action", ["Add product", "Update price", "Remove product"])

    if action == "Add product":
        name = st.text_input("New product name").strip()
        new_prices = [
            st.number_input(f"Price at {shop} (E)", min_value=0.0, value=0.0, key=f"new_{shop}")
            for shop in df.index
        ]
        if st.button("Add product"):
            if not name:
                st.error("Enter a product name.")
            elif name.lower() in [c.lower() for c in df.columns]:
                st.error("This product already exists.")
            elif min(new_prices) <= 0:
                st.error("Enter a price above 0 for every shop.")
            else:
                df[name] = new_prices
                finish("Product added.")

    elif action == "Update price":
        product = st.selectbox("Select product", list(df.columns))
        shop = st.selectbox("Select supermarket", list(df.index))
        current = df.loc[shop, product]
        price = st.number_input(
            "New price (E)",
            min_value=0.01,
            value=None if pd.isna(current) else float(current),
            key=f"price_{shop}_{product}",
        )
        if st.button("Update price"):
            if price is None:
                st.error("Enter a price.")
            else:
                df.loc[shop, product] = price
                finish("Price updated.")

    else:
        product = st.selectbox("Select product to remove", list(df.columns))
        if st.button("Remove product"):
            if len(df.columns) == 1:
                st.error("You need to keep at least one product.")
            else:
                st.session_state.df = df.drop(columns=product)
                finish("Product removed.")

st.caption("Prices shown are sample demonstration data or user uploads. "
           "They are not verified live supermarket prices.")
