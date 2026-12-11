
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(
    page_title="Bangladesh Retail Sales Dashboard",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
.main {background-color: #f5f7fb;}
h1,h2,h3 {color:#142d4e;}
[data-testid="stMetric"] {
    background:white;
    padding:15px;
    border-radius:12px;
    border:1px solid #e5e7eb;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    data = pd.read_csv("cleaned_bangladesh_retail_sales.csv")

    for col in data.columns:
        if any(x in col.lower() for x in ["date", "time"]):
            converted = pd.to_datetime(data[col], errors="coerce")
            if converted.notna().mean() >= 0.7:
                data[col] = converted

    return data

df = load_data()

st.title("🇧🇩 Bangladesh Retail Sales Analytics")
st.markdown("### Interactive Business Intelligence Dashboard")

numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
categorical_cols = df.select_dtypes(
    include=["object","category","bool"]
).columns.tolist()
date_cols = df.select_dtypes(include=["datetime"]).columns.tolist()

# Sidebar filters
st.sidebar.title("Dashboard Filters")

filtered_df = df.copy()

for col in categorical_cols:

    values = sorted(df[col].dropna().unique().tolist(), key=str)

    if len(values) <= 100:

        selected = st.sidebar.multiselect(
            f"Filter: {col.replace('_',' ').title()}",
            values,
            default=values
        )

        filtered_df = filtered_df[
            filtered_df[col].isin(selected)
        ]

if date_cols:

    date_col = date_cols[0]

    min_date = filtered_df[date_col].min()
    max_date = filtered_df[date_col].max()

    if pd.notna(min_date) and pd.notna(max_date):

        date_range = st.sidebar.date_input(
            "Date Range",
            value=(min_date.date(), max_date.date())
        )

        if isinstance(date_range, tuple) and len(date_range) == 2:

            filtered_df = filtered_df[
                filtered_df[date_col].dt.date.between(
                    date_range[0], date_range[1]
                )
            ]

# KPI
st.subheader("📌 Key Performance Indicators")

revenue_cols = [
    c for c in numeric_cols
    if any(k in c.lower() for k in [
        "total_amount","total_sales","revenue","sales","amount"
    ])
]

quantity_cols = [
    c for c in numeric_cols
    if any(k in c.lower() for k in ["quantity","units","qty"])
]

c1,c2,c3,c4 = st.columns(4)

c1.metric("Total Records",f"{len(filtered_df):,}")
c2.metric("Total Columns",len(df.columns))

c3.metric(
    "Total Sales",
    f"{filtered_df[revenue_cols[0]].sum():,.2f}"
    if revenue_cols else "N/A"
)

c4.metric(
    "Total Quantity",
    f"{filtered_df[quantity_cols[0]].sum():,.0f}"
    if quantity_cols else "N/A"
)

st.markdown("---")

# Dataset overview
st.subheader("📋 Dataset Overview")

t1,t2,t3 = st.tabs(["Data Preview","Statistics","Data Information"])

with t1:
    st.dataframe(filtered_df,use_container_width=True)

with t2:
    st.dataframe(
        filtered_df.describe(include="all").T,
        use_container_width=True
    )

with t3:
    info = pd.DataFrame({
        "Column":df.columns,
        "Data Type":df.dtypes.astype(str).values,
        "Missing Values":df.isnull().sum().values,
        "Unique Values":df.nunique().values
    })
    st.dataframe(info,use_container_width=True)

st.markdown("---")
st.header("📊 Interactive Visualizations")

# Bar and Pie Charts
st.subheader("1. Sales and Category Analysis")

if numeric_cols:

    c1,c2 = st.columns(2)

    with c1:

        options = categorical_cols + numeric_cols

        x_col = st.selectbox("Bar Chart Category",options)
        y_col = st.selectbox("Bar Chart Value",numeric_cols)

        bar_data = filtered_df.copy()

        if x_col in numeric_cols:
            bar_data[x_col] = pd.cut(
                bar_data[x_col],
                bins=10,
                duplicates="drop"
            ).astype(str)

        bar_data = (
            bar_data.groupby(x_col,observed=True)[y_col]
            .sum()
            .reset_index()
            .sort_values(y_col,ascending=False)
            .head(30)
        )

        fig = px.bar(
            bar_data,
            x=x_col,
            y=y_col,
            color=y_col,
            title=f"{y_col} by {x_col}",
            template="plotly_white"
        )
        st.plotly_chart(fig,use_container_width=True)

    with c2:

        if categorical_cols:

            pie_col = st.selectbox(
                "Pie Chart Category",
                categorical_cols
            )

            pie_data = (
                filtered_df[pie_col]
                .value_counts()
                .head(15)
                .reset_index()
            )

            pie_data.columns = [pie_col,"Count"]

            fig = px.pie(
                pie_data,
                names=pie_col,
                values="Count",
                hole=0.4,
                title=f"Distribution of {pie_col}"
            )
            st.plotly_chart(fig,use_container_width=True)

# Trend Analysis
st.markdown("---")
st.subheader("2. Trend Analysis")

if numeric_cols:

    if date_cols:

        x = st.selectbox("Date Column",date_cols)
        y = st.selectbox("Trend Value",numeric_cols,key="trend_y")

        trend = (
            filtered_df.groupby(x,as_index=False)[y]
            .sum()
            .sort_values(x)
        )

        fig = px.line(
            trend,x=x,y=y,markers=True,
            title=f"{y} Over Time"
        )
        st.plotly_chart(fig,use_container_width=True)

    else:

        y = st.selectbox(
            "Numeric Trend Variable",
            numeric_cols,
            key="trend_without_date"
        )

        fig = px.line(
            filtered_df.reset_index(),
            x="index",y=y,
            title=f"{y} Trend"
        )
        st.plotly_chart(fig,use_container_width=True)

# Distribution
st.markdown("---")
st.subheader("3. Distribution Analysis")

if numeric_cols:

    c1,c2 = st.columns(2)

    with c1:

        hist = st.selectbox("Histogram Variable",numeric_cols)

        fig = px.histogram(
            filtered_df,x=hist,marginal="box",
            title=f"Distribution of {hist}"
        )
        st.plotly_chart(fig,use_container_width=True)

    with c2:

        box = st.selectbox(
            "Box Plot Variable",
            numeric_cols,
            key="box"
        )

        fig = px.box(
            filtered_df,y=box,
            title=f"Box Plot of {box}"
        )
        st.plotly_chart(fig,use_container_width=True)

# Scatter Plot
st.markdown("---")
st.subheader("4. Relationship Analysis")

if len(numeric_cols)>=2:

    c1,c2 = st.columns(2)

    with c1:
        sx = st.selectbox("Scatter X Axis",numeric_cols)

    with c2:
        sy = st.selectbox(
            "Scatter Y Axis",
            numeric_cols,
            index=1,
            key="scatter_y"
        )

    fig = px.scatter(
        filtered_df.head(5000),
        x=sx,y=sy,
        color=categorical_cols[0] if categorical_cols else None,
        title="Relationship Between Variables"
    )
    st.plotly_chart(fig,use_container_width=True)

# Correlation
st.markdown("---")
st.subheader("5. Correlation Heatmap")

if len(numeric_cols)>=2:

    fig = px.imshow(
        filtered_df[numeric_cols].corr(),
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        title="Correlation Between Numeric Variables"
    )

    st.plotly_chart(fig,use_container_width=True)

# Category analysis
st.markdown("---")
st.subheader("6. Category-wise Analysis")

if categorical_cols:

    category = st.selectbox(
        "Select Category",
        categorical_cols,
        key="category"
    )

    cat_data = (
        filtered_df[category]
        .value_counts()
        .head(20)
        .reset_index()
    )

    cat_data.columns = ["Category","Count"]

    fig = px.bar(
        cat_data,
        x="Category",
        y="Count",
        color="Count",
        title=f"Category Analysis: {category}"
    )

    st.plotly_chart(fig,use_container_width=True)

# Download filtered data
st.markdown("---")
st.subheader("⬇️ Download Filtered Dataset")

csv = filtered_df.to_csv(index=False).encode("utf-8")

st.download_button(
    "Download Filtered CSV",
    csv,
    "filtered_retail_sales.csv",
    "text/csv"
)

st.success("Dashboard Loaded Successfully!")
