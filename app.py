"""Presentation dashboard for H&M fashion trends."""

import colorsys
import hashlib
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from PIL import Image, UnidentifiedImageError

from modules.hm_trend_analyzer import (
    DATASET_END_DATE,
    STABLE_THRESHOLD_PERCENT,
    classify_change,
)

PROJECT_ROOT = Path(__file__).resolve().parent
HM_WEEKLY_FILE = PROJECT_ROOT / "outputs" / "hm_weekly_trends.csv"
HM_ARTICLES_FILE = Path(
    r"C:\Users\Manya H M\Downloads\HM_Staging\articles.csv"
)
HM_IMAGE_ROOT = PROJECT_ROOT / "dataset" / "hm_images"
HM_DIMENSIONS = {
    "Colours": "colour_group_name",
    "Product groups": "product_group_name",
    "Product types": "product_type_name",
}
PALETTE = {
    "rose": "#c98478",
    "teal": "#4c9f96",
    "purple": "#7868c8",
    "blue": "#5e87b6",
    "gold": "#bd9b62",
    "ink": "#25313b",
    "muted": "#75808a",
    "paper": "#ffffff",
    "canvas": "#f6f4ef",
}
CATEGORY_COLORS = {
    "black": "#222222",
    "white": "#FFFFFF",
    "blue": "#2878B5",
    "dark blue": "#183A63",
    "beige": "#D8C3A5",
    "light beige": "#D8C3A5",
    "grey": "#808080",
    "gray": "#808080",
    "pink": "#E7A0B1",
    "red": "#C94C4C",
    "green": "#4C956C",
    "purple": "#8064A2",
}
CHART_FONT = "DM Sans, Arial, sans-serif"
CHART_GRID = "#E8ECEF"

st.set_page_config(
    page_title="Fashion Intelligence",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600&display=swap');
        :root { --bg:#f6f4ef; --ink:#25313b; --muted:#75808a; --paper:#fff; --line:#e7e5df; --primary-color:#4c9f96; }
        .stApp { background:var(--bg); color:var(--ink); }
        [data-testid="stHeader"] { background:rgba(246,244,239,.94); }
        [data-testid="stSidebar"] { background:#263640; width:270px; min-width:270px; max-width:270px; }
        [data-testid="stSidebar"] * { color:#f7f5ef; }
        [data-testid="stSidebar"] [data-baseweb="select"] * { color:#25313b !important; }
        [data-testid="stSidebar"] input { color:#25313b !important; background:#fff !important; }
        .block-container { padding-top:1.5rem; padding-bottom:2.5rem; max-width:1540px; }
        h1,h2,h3,h4,p,div { font-family:'DM Sans',Arial,sans-serif; }
        .brand { font-family:'Playfair Display',serif; font-size:1.4rem; letter-spacing:.08em; font-weight:600; }
        .hero { background:linear-gradient(115deg,#fff 0%,#f2f5f1 100%); border-radius:24px; padding:1.7rem 2rem 1.5rem; margin-bottom:1.2rem; border:1px solid #e8e7e1; }
        .hero h1 { font-family:'Playfair Display',serif; font-size:2.35rem; font-weight:500; margin:.2rem 0 .35rem; color:#25313b; }
        .eyebrow { text-transform:uppercase; letter-spacing:.16em; font-size:.68rem; color:#4c9f96; font-weight:700; }
        .sub { color:#75808a; margin:.1rem 0 .35rem; font-size:.96rem; }
        .panel { background:#fff; border:1px solid #e7e5df; border-radius:19px; padding:1rem 1.15rem .7rem; }
        .panel-title { font-size:1.02rem; font-weight:700; margin-bottom:.15rem; }
        .panel-note { color:#75808a; font-size:.78rem; margin-bottom:.5rem; }
        [data-testid="stTabs"] button { font-weight:650; }
        [data-testid="stTabs"] button[aria-selected="true"] { color:#4c9f96; border-bottom-color:#4c9f96; }
        [data-testid="stPlotlyChart"] { background:#fff; border-radius:16px; border:1px solid #e7e5df; padding:.25rem; }
        [data-testid="stMetric"] { background:#fff; border:1px solid #e7e5df; padding:1rem; border-radius:17px; }
        [data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color:#25313b !important; }
        [data-testid="stMetricValue"] { font-size:1.6rem; }
        [data-testid="stMetricDelta"] { color:#4c7771 !important; }
        .catalog-placeholder {
            display:flex; align-items:center; justify-content:center;
            aspect-ratio:1 / 1; width:100%; padding:1rem; text-align:center;
            color:#75808a; background:#f1f1ed; border:1px dashed #d9ded9;
            border-radius:14px;
        }
        [data-testid="stImage"] img {
            width:100%; max-height:340px; object-fit:contain;
            background:#fff; border-radius:12px;
        }
        [data-testid="stTextInput"] label, [data-testid="stSelectbox"] label,
        [data-testid="stMultiSelect"] label, [data-testid="stSlider"] label { color:#46545e !important; }
        [data-testid="stTextInput"] input {
            background:#fff !important; color:#25313b !important;
            border:1px solid #d9ded9 !important; border-radius:12px !important;
        }
        [data-baseweb="select"] > div { background:#fff !important; color:#25313b !important; }
        div[role="group"]:has(> input[role="combobox"]),
        div[role="group"]:has(> div[data-testid="stMultiSelectTagsContainer"]) {
            background:#fff !important; border:1px solid #d9ded9 !important;
            border-radius:12px !important;
        }
        div[role="group"]:has(> input[role="combobox"]) > button,
        div[role="group"]:has(> div[data-testid="stMultiSelectTagsContainer"]) > button {
            background:#fff !important; color:#46545e !important;
        }
        input[role="combobox"] { background:transparent !important; color:#25313b !important; }
        [data-testid="stMultiSelectTagsContainer"] {
            background:#fff !important; border:1px solid #d9ded9 !important;
            border-radius:12px !important;
        }
        [data-testid="stMultiSelectTagsContainer"] [data-tag] {
            background:#e4efed !important; color:#25313b !important;
        }
        [data-testid="stMultiSelectTagsContainer"] [data-tag] * { color:#25313b !important; }
        [data-testid="stSlider"] [role="group"] > div > div {
            background:#4c9f96 !important;
        }
        [data-testid="stRadioOption"][data-selected="true"] > div > div:first-child {
            background:#4c9f96 !important; border-color:#4c9f96 !important;
        }
        [data-testid="stAlert"] { border-radius:14px; background:#e9f2ef; }
        [data-testid="stAlert"] > div { background:#e9f2ef !important; color:#334b51 !important; }
        [data-testid="stAlert"] p { color:#334b51 !important; }
        [data-testid="stSidebar"] input[type="radio"] { accent-color:#4c9f96; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def fallback_category_color(category):
    """Return a stable, readable color for categories without a curated color."""
    digest = hashlib.sha256(str(category).strip().casefold().encode("utf-8")).digest()
    hue = int.from_bytes(digest[:2], "big") / 65535
    saturation = 0.56 + digest[2] / 2550
    lightness = 0.43 + digest[3] / 2550
    red, green, blue = colorsys.hls_to_rgb(hue, lightness, saturation)
    return "#{:02X}{:02X}{:02X}".format(
        round(red * 255), round(green * 255), round(blue * 255)
    )


def category_color_map(categories):
    """Map each category to one consistent curated or deterministic color."""
    color_map = {}
    for category in categories:
        category_name = str(category)
        color_map[category_name] = CATEGORY_COLORS.get(
            category_name.strip().casefold()
        ) or fallback_category_color(category_name)
    return color_map


def style_chart(
    figure,
    height,
    horizontal_bar=False,
    date_axis=False,
    show_legend=False,
):
    """Apply the dashboard's shared typography, spacing, axes, and backgrounds."""
    figure.update_layout(
        template="plotly_white",
        autosize=True,
        height=height,
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        showlegend=show_legend,
        font=dict(family=CHART_FONT, size=13, color=PALETTE["ink"]),
        title=dict(font=dict(family=CHART_FONT, size=18, color=PALETTE["ink"])),
        margin=dict(
            l=28 if horizontal_bar else 58,
            r=150 if show_legend else 28,
            t=58,
            b=54,
        ),
        legend=dict(
            orientation="v",
            x=1.02,
            y=1,
            xanchor="left",
            yanchor="top",
            font=dict(size=12, color=PALETTE["ink"]),
            title_font=dict(size=13, color=PALETTE["ink"]),
            bgcolor="rgba(255,255,255,0.82)",
            borderwidth=0,
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#D9DEDE",
            font=dict(family=CHART_FONT, size=12, color=PALETTE["ink"]),
        ),
    )
    figure.update_xaxes(
        showgrid=horizontal_bar,
        gridcolor=CHART_GRID,
        zeroline=False,
        automargin=True,
        tickfont=dict(size=12, color=PALETTE["ink"]),
        title_font=dict(size=13, color=PALETTE["ink"]),
        tickangle=0,
    )
    figure.update_yaxes(
        showgrid=not horizontal_bar,
        gridcolor=CHART_GRID,
        zeroline=False,
        automargin=True,
        tickfont=dict(size=12, color=PALETTE["ink"]),
        title_font=dict(size=13, color=PALETTE["ink"]),
    )
    if date_axis:
        figure.update_xaxes(
            type="date",
            dtick="M3",
            tickformat="%b<br>%Y",
            ticklabelmode="period",
        )
    figure.update_traces(
        marker_line_color="#68747C",
        marker_line_width=1.1,
    )
    return figure


@st.cache_data(ttl=300)
def load_hm_weekly_data():
    """Load real H&M weekly aggregates and exclude the known partial final week."""
    if not HM_WEEKLY_FILE.is_file():
        return pd.DataFrame(), {}, f"H&M weekly output not found: {HM_WEEKLY_FILE}"

    required_columns = {
        "week_start",
        "product_type_name",
        "product_group_name",
        "colour_group_name",
        "transaction_count",
    }
    try:
        data = pd.read_csv(HM_WEEKLY_FILE)
        missing_columns = required_columns - set(data.columns)
        if missing_columns:
            return (
                pd.DataFrame(),
                {},
                "H&M weekly output is missing columns: "
                + ", ".join(sorted(missing_columns)),
            )

        data = data.copy()
        data["week_start"] = pd.to_datetime(data["week_start"], errors="coerce")
        data["transaction_count"] = pd.to_numeric(
            data["transaction_count"], errors="coerce"
        )
        valid_rows = data.dropna(subset=["week_start", "transaction_count"]).copy()
        invalid_rows = len(data) - len(valid_rows)

        for column in HM_DIMENSIONS.values():
            valid_rows[column] = (
                valid_rows[column].fillna("Unknown").astype(str).str.strip()
            )
            valid_rows.loc[valid_rows[column] == "", column] = "Unknown"

        partial_week_start = DATASET_END_DATE - pd.Timedelta(
            days=DATASET_END_DATE.weekday()
        )
        partial_rows = valid_rows[valid_rows["week_start"] >= partial_week_start]
        excluded_transactions = int(partial_rows["transaction_count"].sum())
        complete_weeks = valid_rows[
            valid_rows["week_start"] < partial_week_start
        ].copy()
        if complete_weeks.empty:
            return (
                pd.DataFrame(),
                {},
                "No complete H&M weeks are available after excluding the final partial week.",
            )

        metadata = {
            "invalid_rows": invalid_rows,
            "partial_week_start": partial_week_start,
            "excluded_transactions": excluded_transactions,
        }
        return complete_weeks, metadata, None
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError, ValueError) as error:
        return pd.DataFrame(), {}, f"Could not read H&M weekly output: {error}"


@st.cache_data(ttl=300)
def load_hm_article_metadata():
    """Load article IDs and category labels used only for product-image matching."""
    required_columns = {
        "article_id",
        "product_group_name",
        "product_type_name",
    }
    if not HM_ARTICLES_FILE.is_file():
        return (
            pd.DataFrame(columns=sorted(required_columns)),
            0,
            f"H&M article metadata was not found: {HM_ARTICLES_FILE}",
        )

    try:
        articles = pd.read_csv(
            HM_ARTICLES_FILE,
            usecols=sorted(required_columns),
            dtype={"article_id": "string"},
            keep_default_na=False,
        )
        articles["article_id"] = articles["article_id"].astype("string").str.strip()
        valid_ids = articles["article_id"].str.fullmatch(r"\d{10}").fillna(False)
        invalid_id_rows = int((~valid_ids).sum())
        articles = articles.loc[valid_ids].copy()
        if articles.empty:
            return (
                pd.DataFrame(columns=sorted(required_columns)),
                invalid_id_rows,
                "H&M article metadata contains no valid 10-digit article IDs.",
            )

        if articles["article_id"].duplicated().any():
            return (
                pd.DataFrame(columns=sorted(required_columns)),
                invalid_id_rows,
                "H&M article metadata contains duplicate article IDs; "
                "image matching is disabled to avoid ambiguous categories.",
            )

        for column in ("product_group_name", "product_type_name"):
            articles[column] = articles[column].astype("string").str.strip()
            articles.loc[articles[column] == "", column] = "Unknown"
        return articles, invalid_id_rows, None
    except (
        OSError,
        UnicodeError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        ValueError,
    ) as error:
        return (
            pd.DataFrame(columns=sorted(required_columns)),
            0,
            f"Could not read H&M article metadata: {error}",
        )


@st.cache_data(ttl=60)
def load_extracted_hm_article_ids():
    """Index valid H&M article images extracted into the flat image directory."""
    if not HM_IMAGE_ROOT.is_dir():
        return (), None

    article_ids = set()
    try:
        for image_path in HM_IMAGE_ROOT.glob("*.jpg"):
            article_id = image_path.stem
            if len(article_id) == 10 and article_id.isdigit():
                article_ids.add(article_id)
    except OSError as error:
        return (), f"Could not inspect extracted H&M images: {error}"

    return tuple(sorted(article_ids)), None


def render_product_catalog_examples(articles, image_article_ids, dimension, categories):
    """Show deterministic catalog examples matched by article ID and category."""
    st.subheader("H&M catalog examples")
    st.caption(
        "Images are actual catalog items matched through article metadata. "
        "They are examples, not item-level transaction rankings."
    )
    metadata_ids = set(articles["article_id"]) if not articles.empty else set()
    image_id_set = set(image_article_ids) & metadata_ids
    st.caption(
        f"{len(image_id_set):,} matching image file(s) currently found in "
        "`dataset/hm_images/`."
    )

    columns = st.columns(3)
    for index, category in enumerate(categories):
        matching = articles[
            (articles[dimension] == category)
            & articles["article_id"].isin(image_id_set)
        ].sort_values("article_id")
        article_ids = matching["article_id"].tolist()

        with columns[index % len(columns)]:
            with st.container(border=True):
                st.markdown(f"**{category}**")
                if not article_ids:
                    st.markdown(
                        '<div class="catalog-placeholder">'
                        "No matching image has been extracted yet"
                        "</div>",
                        unsafe_allow_html=True,
                    )
                    continue

                if len(article_ids) > 1:
                    article_id = st.selectbox(
                        "Choose product image",
                        article_ids,
                        format_func=lambda value: f"Article ID: {value}",
                        key=f"hm_catalog_image_{dimension}_{category}",
                    )
                else:
                    article_id = article_ids[0]

                image_path = HM_IMAGE_ROOT / f"{article_id}.jpg"
                try:
                    with Image.open(image_path) as opened_image:
                        product_image = opened_image.convert("RGB")
                    st.image(
                        product_image,
                        caption=f"Article ID: {article_id}",
                        width="stretch",
                    )
                except (OSError, UnidentifiedImageError, ValueError):
                    st.markdown(
                        '<div class="catalog-placeholder">'
                        "Product image unavailable"
                        "</div>",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"Article ID: {article_id}")


def build_hm_trend_table(data, column, latest_week, previous_week):
    """Compare real aggregate counts for an H&M attribute across two weeks."""
    weekly = (
        data.groupby(["week_start", column], as_index=False)["transaction_count"]
        .sum()
    )
    latest = weekly[weekly["week_start"] == latest_week].set_index(column)[
        "transaction_count"
    ]
    previous = (
        weekly[weekly["week_start"] == previous_week].set_index(column)[
            "transaction_count"
        ]
        if previous_week is not None
        else pd.Series(dtype="float64")
    )

    rows = []
    for attribute in sorted(set(latest.index) | set(previous.index)):
        latest_count = float(latest.get(attribute, 0))
        if previous_week is None:
            previous_count = None
            absolute_change = None
            percentage_change = None
            trend = "Insufficient data"
        else:
            previous_count = float(previous.get(attribute, 0))
            absolute_change, percentage_change, trend = classify_change(
                latest_count, previous_count
            )
        rows.append(
            {
                column: attribute,
                "latest_week": latest_week.strftime("%Y-%m-%d"),
                "latest_count": latest_count,
                "previous_week": (
                    previous_week.strftime("%Y-%m-%d")
                    if previous_week is not None
                    else ""
                ),
                "previous_count": previous_count,
                "absolute_change": absolute_change,
                "percentage_change": percentage_change,
                "trend": trend,
            }
        )
    return pd.DataFrame(rows)


def complete_week_context(data):
    """Return the latest and immediately preceding complete H&M weeks."""
    weeks = sorted(data["week_start"].drop_duplicates())
    latest_week = weeks[-1]
    previous_week = weeks[-2] if len(weeks) > 1 else None
    return latest_week, previous_week, weeks


def render_hero(eyebrow, title, subtitle):
    """Render a consistent editorial-style page heading."""
    st.markdown(
        f'<section class="hero"><div class="eyebrow">{eyebrow}</div>'
        f"<h1>{title}</h1><div class=\"sub\">{subtitle}</div></section>",
        unsafe_allow_html=True,
    )


def render_hm_data_note(metadata):
    """Label the source and explain how incomplete weeks are handled."""
    st.caption(
        "H&M transaction records · Source: outputs/hm_weekly_trends.csv · "
        "Counts represent transaction rows, not revenue."
    )
    st.info(
        f"The source ends on {DATASET_END_DATE.date().isoformat()}. "
        f"The incomplete week beginning "
        f"{metadata['partial_week_start'].date().isoformat()} is excluded from "
        "week-to-week comparisons and weekly charts."
    )
    if metadata["invalid_rows"]:
        st.warning(
            f"Skipped {metadata['invalid_rows']:,} aggregate row(s) with invalid "
            "dates or transaction counts."
        )


def render_trend_cards(trends, dimension_label):
    """Show rising, falling and stable category totals calculated from H&M rows."""
    counts = trends["trend"].value_counts()
    columns = st.columns(3)
    for column, trend, accent in zip(
        columns,
        ("Rising", "Falling", "Stable"),
        (PALETTE["teal"], PALETTE["rose"], PALETTE["purple"]),
    ):
        column.metric(
            f"{trend} {dimension_label.lower()}",
            f"{int(counts.get(trend, 0)):,}",
        )
    st.caption(
        f"Trend labels compare the two latest complete weeks; Stable is within "
        f"±{STABLE_THRESHOLD_PERCENT:.0f}%."
    )


def latest_week_counts(data, dimension, latest_week):
    """Aggregate transaction-record counts for a dimension in one complete week."""
    return (
        data[data["week_start"] == latest_week]
        .groupby(dimension)["transaction_count"]
        .sum()
        .sort_values(ascending=False)
    )


def trend_table_view(trends, dimension, query=""):
    """Filter and order an actual H&M latest-versus-previous comparison table."""
    visible = trends.copy()
    if query:
        visible = visible[
            visible[dimension].astype(str).str.contains(
                query, case=False, regex=False
            )
        ]
    return visible.sort_values(
        ["trend", "absolute_change"], ascending=[True, False], na_position="last"
    )


def render_dimension_page(
    data,
    label,
    dimension,
    latest_week,
    previous_week,
    key,
    catalog_articles=None,
    image_article_ids=(),
    comparison_expander_title=None,
):
    """Render top attributes, week history, and optional detailed comparisons."""
    trends = build_hm_trend_table(data, dimension, latest_week, previous_week)
    if previous_week is None:
        st.warning("At least two complete H&M weeks are required for trend direction.")
        return

    render_trend_cards(trends, label)
    counts = latest_week_counts(data, dimension, latest_week)
    top_names = counts.head(5).index.tolist()
    latest_frame = (
        counts.head(5)
        .rename_axis(label)
        .reset_index(name="H&M transaction records")
    )
    history = (
        data[data[dimension].isin(top_names)]
        .groupby(["week_start", dimension], as_index=False)["transaction_count"]
        .sum()
    )

    left, right = st.columns([0.85, 1.5], gap="large")
    with left:
        st.markdown(
            f'<div class="panel"><div class="panel-title">Top 5 {label.lower()}</div>'
            '<div class="panel-note">Ranked by transaction records in the latest complete week.</div>',
            unsafe_allow_html=True,
        )
        bar = px.bar(
            latest_frame.sort_values("H&M transaction records"),
            x="H&M transaction records",
            y=label,
            orientation="h",
            color=label,
            color_discrete_map=category_color_map(latest_frame[label].unique()),
        )
        bar.update_layout(
            xaxis_title="H&M transactions",
            yaxis_title="",
        )
        bar.update_traces(
            hovertemplate="<b>%{y}</b><br>H&M transaction records: %{x:,.0f}<extra></extra>"
        )
        style_chart(bar, height=360, horizontal_bar=True)
        st.plotly_chart(
            bar,
            theme=None,
            width="stretch",
            config={"displayModeBar": False, "displaylogo": False, "responsive": True},
        )
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown(
            f'<div class="panel"><div class="panel-title">Weekly {label.lower()} movement</div>'
            '<div class="panel-note">Top five in the latest complete week, traced across complete weeks.</div>',
            unsafe_allow_html=True,
        )
        line = px.line(
            history,
            x="week_start",
            y="transaction_count",
            color=dimension,
            markers=True,
            color_discrete_map=category_color_map(history[dimension].unique()),
            category_orders={dimension: top_names},
        )
        line.update_layout(
            xaxis_title="Week starting Monday",
            yaxis_title="H&M transaction records",
            legend_title=label,
        )
        line.update_traces(
            hovertemplate="<b>%{fullData.name}</b><br>Week of %{x|%b %d, %Y}"
            "<br>H&M transaction records: %{y:,.0f}<extra></extra>"
        )
        style_chart(line, height=420, date_axis=True, show_legend=True)
        st.plotly_chart(
            line,
            theme=None,
            width="stretch",
            config={"displayModeBar": False, "displaylogo": False, "responsive": True},
        )
        st.markdown("</div>", unsafe_allow_html=True)

    if catalog_articles is not None:
        render_product_catalog_examples(
            catalog_articles, image_article_ids, dimension, top_names
        )

    expander_title = comparison_expander_title or (
        f"View detailed {label.lower()} comparison data"
    )
    with st.expander(expander_title):
        query = st.text_input(
            f"Filter {label.lower()}",
            placeholder=f"Search {label.lower()}",
            key=f"{key}_search",
        )
        visible = trend_table_view(trends, dimension, query)
        st.dataframe(visible, hide_index=True, width="stretch")
        st.caption(
            f"Latest complete week: {latest_week:%Y-%m-%d} · "
            f"Previous complete week: {previous_week:%Y-%m-%d} · "
            "Counts are H&M transaction records."
        )


def search_hm_attributes(data, query, latest_week, previous_week):
    """Find matching H&M colours, product groups, or product types."""
    rows = []
    for label, dimension in HM_DIMENSIONS.items():
        trends = build_hm_trend_table(data, dimension, latest_week, previous_week)
        matches = trends[
            trends[dimension].astype(str).str.contains(
                query, case=False, regex=False
            )
        ]
        for _, row in matches.iterrows():
            rows.append(
                {
                    "H&M dimension": label,
                    "Category": row[dimension],
                    "Latest week": row["latest_week"],
                    "Latest transaction records": row["latest_count"],
                    "Previous week": row["previous_week"],
                    "Previous transaction records": row["previous_count"],
                    "Trend": row["trend"],
                }
            )
    return pd.DataFrame(rows)


def render_home_dashboard(data, metadata):
    """Render the H&M-focused home page and search across its real dimensions."""
    latest_week, previous_week, weeks = complete_week_context(data)
    render_hero(
        "Fashion analytics · H&M transaction intelligence",
        "Welcome to Fashion Trend Detection",
        "A weekly view of colour and product movement, grounded in H&M transaction records.",
    )
    render_hm_data_note(metadata)

    query = st.text_input(
        "Search H&M colours, product groups, or product types",
        placeholder="Try Black, Garment Upper body, or Trousers",
        key="hm_home_search",
    ).strip()
    if query:
        results = search_hm_attributes(data, query, latest_week, previous_week)
        st.subheader(f"Search results for “{query}”")
        if results.empty:
            st.info("No matching H&M category was found.")
        else:
            st.dataframe(results, hide_index=True, width="stretch")

    latest_transactions = int(
        data.loc[data["week_start"] == latest_week, "transaction_count"].sum()
    )
    product_group_trends = build_hm_trend_table(
        data, "product_group_name", latest_week, previous_week
    )
    product_group_changes = product_group_trends["trend"].value_counts()
    metrics = st.columns(4)
    metrics[0].metric(
        "Latest H&M transactions", f"{latest_transactions:,}"
    )
    metrics[1].metric("Complete weeks", f"{len(weeks):,}")
    metrics[2].metric(
        "Groups rising",
        f"{int(product_group_changes.get('Rising', 0)):,}",
    )
    metrics[3].metric(
        "Groups falling",
        f"{int(product_group_changes.get('Falling', 0)):,}",
    )
    st.caption(
        f"Latest complete week: {latest_week:%Y-%m-%d}; comparison with "
        f"{previous_week:%Y-%m-%d}. Trend cards count product groups and use "
        "H&M transaction-count change."
    )

    latest_colours = latest_week_counts(data, "colour_group_name", latest_week)
    latest_groups = latest_week_counts(data, "product_group_name", latest_week)
    top_colours = (
        latest_colours.head(5)
        .rename_axis("Colour group")
        .reset_index(name="H&M transaction records")
    )
    top_groups = (
        latest_groups.head(5)
        .rename_axis("Product group")
        .reset_index(name="H&M transaction records")
    )
    colour_column, group_column = st.columns(2, gap="large")
    with colour_column:
        st.markdown(
            '<div class="panel"><div class="panel-title">Top 5 colours</div>'
            '<div class="panel-note">Latest complete week · H&M transaction records</div>',
            unsafe_allow_html=True,
        )
        colour_chart = px.bar(
            top_colours.sort_values("H&M transaction records"),
            x="H&M transaction records",
            y="Colour group",
            orientation="h",
            color="Colour group",
            color_discrete_map=category_color_map(top_colours["Colour group"]),
        )
        colour_chart.update_layout(
            xaxis_title="H&M transactions",
            yaxis_title="",
        )
        colour_chart.update_traces(
            hovertemplate="<b>%{y}</b><br>H&M transaction records: %{x:,.0f}<extra></extra>"
        )
        style_chart(colour_chart, height=360, horizontal_bar=True)
        st.plotly_chart(
            colour_chart,
            theme=None,
            width="stretch",
            config={"displayModeBar": False, "displaylogo": False, "responsive": True},
        )
        st.markdown("</div>", unsafe_allow_html=True)
    with group_column:
        st.markdown(
            '<div class="panel"><div class="panel-title">Top 5 product groups</div>'
            '<div class="panel-note">Latest complete week · H&M transaction records</div>',
            unsafe_allow_html=True,
        )
        group_chart = px.bar(
            top_groups.sort_values("H&M transaction records"),
            x="H&M transaction records",
            y="Product group",
            orientation="h",
            color="Product group",
            color_discrete_map=category_color_map(top_groups["Product group"]),
        )
        group_chart.update_layout(
            xaxis_title="H&M transactions",
            yaxis_title="",
        )
        group_chart.update_traces(
            hovertemplate="<b>%{y}</b><br>H&M transaction records: %{x:,.0f}<extra></extra>"
        )
        style_chart(group_chart, height=360, horizontal_bar=True)
        st.plotly_chart(
            group_chart,
            theme=None,
            width="stretch",
            config={"displayModeBar": False, "displaylogo": False, "responsive": True},
        )
        st.markdown("</div>", unsafe_allow_html=True)

    weekly_totals = (
        data.groupby("week_start", as_index=False)["transaction_count"]
        .sum()
        .sort_values("week_start")
    )
    weekly_chart = px.line(
        weekly_totals,
        x="week_start",
        y="transaction_count",
        markers=True,
        color_discrete_sequence=[PALETTE["teal"]],
        title="H&M transaction activity by complete week",
    )
    weekly_chart.update_layout(
        xaxis_title="Week starting Monday",
        yaxis_title="H&M transaction records",
    )
    weekly_chart.update_traces(
        hovertemplate="Week of %{x|%b %d, %Y}<br>"
        "H&M transaction records: %{y:,.0f}<extra></extra>"
    )
    style_chart(weekly_chart, height=420, date_axis=True)
    st.plotly_chart(
        weekly_chart,
        theme=None,
        width="stretch",
        config={"displayModeBar": False, "displaylogo": False, "responsive": True},
    )


def render_colour_trends(data, metadata):
    """Render colour-specific H&M counts and week-over-week movement."""
    latest_week, previous_week, _ = complete_week_context(data)
    render_hero(
        "H&M category intelligence",
        "Colour Trends",
        "Compare colour-group transaction counts across complete weeks.",
    )
    render_hm_data_note(metadata)
    render_dimension_page(
        data,
        "Colours",
        "colour_group_name",
        latest_week,
        previous_week,
        "colour_trends",
        comparison_expander_title="View detailed colour comparison data",
    )


def render_product_trends(data, metadata):
    """Render product-group and product-type trends from H&M transaction counts."""
    latest_week, previous_week, _ = complete_week_context(data)
    render_hero(
        "H&M category intelligence",
        "Product Trends",
        "Explore product groups and product types using transaction records.",
    )
    render_hm_data_note(metadata)
    articles, invalid_article_ids, article_error = load_hm_article_metadata()
    if article_error:
        st.warning(
            f"Product image matching is unavailable: {article_error} "
            "Trend analysis will continue using the weekly H&M data."
        )
    elif invalid_article_ids:
        st.warning(
            f"Skipped {invalid_article_ids:,} article metadata row(s) with "
            "invalid article IDs."
        )

    image_article_ids, image_error = load_extracted_hm_article_ids()
    if image_error:
        st.warning(image_error)

    group_tab, type_tab = st.tabs(["Product Groups", "Product Types"])
    with group_tab:
        render_dimension_page(
            data,
            "Product groups",
            "product_group_name",
            latest_week,
            previous_week,
            "product_group_trends",
            catalog_articles=articles,
            image_article_ids=image_article_ids,
        )
    with type_tab:
        render_dimension_page(
            data,
            "Product types",
            "product_type_name",
            latest_week,
            previous_week,
            "product_type_trends",
            catalog_articles=articles,
            image_article_ids=image_article_ids,
        )


def render_weekly_trend_tracker(data, metadata):
    """Plot selected H&M categories through every available complete week."""
    render_hero(
        "H&M time series",
        "Weekly Trend Tracker",
        "Follow transaction-count movement for colours, product groups, or product types.",
    )
    render_hm_data_note(metadata)

    left, right = st.columns([1, 2])
    with left:
        label = st.selectbox(
            "Track H&M dimension",
            list(HM_DIMENSIONS),
            key="weekly_tracker_dimension",
        )
        dimension = HM_DIMENSIONS[label]
        top_n = st.slider(
            "Suggested category count",
            min_value=3,
            max_value=10,
            value=5,
            key="weekly_tracker_top_n",
        )
    totals = data.groupby(dimension)["transaction_count"].sum().sort_values(
        ascending=False
    )
    options = totals.head(20).index.tolist()
    with right:
        selected = st.multiselect(
            "Categories to display",
            options=options,
            default=options[:top_n],
            key="weekly_tracker_categories",
        )

    if not selected:
        st.info("Select at least one H&M category to display its weekly counts.")
        return
    weekly = (
        data[data[dimension].isin(selected)]
        .groupby(["week_start", dimension], as_index=False)["transaction_count"]
        .sum()
    )
    figure = px.line(
        weekly,
        x="week_start",
        y="transaction_count",
        color=dimension,
        markers=True,
        color_discrete_map=category_color_map(weekly[dimension].unique()),
        category_orders={dimension: selected},
    )
    figure.update_layout(
        title=f"H&M weekly transaction records by {label.lower()}",
        xaxis_title="Week starting Monday",
        yaxis_title="H&M transaction records",
        legend_title=label,
    )
    figure.update_traces(
        hovertemplate="<b>%{fullData.name}</b><br>Week of %{x|%b %d, %Y}"
        "<br>H&M transaction records: %{y:,.0f}<extra></extra>"
    )
    style_chart(figure, height=480, date_axis=True, show_legend=True)
    st.plotly_chart(
        figure,
        theme=None,
        width="stretch",
        config={"displayModeBar": False, "displaylogo": False, "responsive": True},
    )
    st.caption(
        "Only weeks present in the H&M weekly aggregate are plotted; the incomplete "
        "final week is excluded."
    )


def render_trend_comparison(data, metadata):
    """Compare two selected H&M categories over time and between recent weeks."""
    latest_week, previous_week, _ = complete_week_context(data)
    render_hero(
        "H&M side-by-side analysis",
        "Trend Comparison",
        "Compare two categories using their weekly transaction records.",
    )
    render_hm_data_note(metadata)

    label = st.selectbox(
        "Compare within",
        list(HM_DIMENSIONS),
        key="comparison_dimension",
    )
    dimension = HM_DIMENSIONS[label]
    latest = latest_week_counts(data, dimension, latest_week)
    options = latest.index.tolist()
    if len(options) < 2:
        st.info("At least two H&M categories are required for comparison.")
        return
    first_column, second_column = st.columns(2)
    first = first_column.selectbox(
        "First category", options, index=0, key="comparison_first"
    )
    second_default = 1 if options[0] == first else 0
    second = second_column.selectbox(
        "Second category", options, index=second_default, key="comparison_second"
    )
    if first == second:
        st.warning("Choose two different categories to compare.")
        return

    history = (
        data[data[dimension].isin([first, second])]
        .groupby(["week_start", dimension], as_index=False)["transaction_count"]
        .sum()
    )
    figure = px.line(
        history,
        x="week_start",
        y="transaction_count",
        color=dimension,
        markers=True,
        color_discrete_map=category_color_map([first, second]),
        category_orders={dimension: [first, second]},
    )
    figure.update_layout(
        title=f"H&M weekly transaction records · {first} vs {second}",
        xaxis_title="Week starting Monday",
        yaxis_title="H&M transaction records",
        legend_title=label,
    )
    figure.update_traces(
        hovertemplate="<b>%{fullData.name}</b><br>Week of %{x|%b %d, %Y}"
        "<br>H&M transaction records: %{y:,.0f}<extra></extra>"
    )
    style_chart(figure, height=460, date_axis=True, show_legend=True)
    st.plotly_chart(
        figure,
        theme=None,
        width="stretch",
        config={"displayModeBar": False, "displaylogo": False, "responsive": True},
    )

    comparison = build_hm_trend_table(data, dimension, latest_week, previous_week)
    comparison = comparison[comparison[dimension].isin([first, second])]
    with st.expander("View detailed comparison data"):
        st.subheader("Latest complete-week comparison")
        st.dataframe(comparison, hide_index=True, width="stretch")
        if previous_week is not None:
            st.caption(
                f"Comparison: {latest_week:%Y-%m-%d} vs {previous_week:%Y-%m-%d}. "
                f"Stable means within ±{STABLE_THRESHOLD_PERCENT:.0f}%."
            )


def main():
    inject_styles()
    with st.sidebar:
        st.markdown(
            '<div class="brand">FASHION<br>INTELLIGENCE</div>',
            unsafe_allow_html=True,
        )
        st.caption("H&M TREND ANALYTICS")
        st.divider()
        page = st.radio(
            "NAVIGATION",
            [
                "Home Dashboard",
                "Colour Trends",
                "Product Trends",
                "Weekly Trend Tracker",
                "Trend Comparison",
            ],
            key="fashion_dashboard_page",
        )
        st.divider()
        st.caption("Primary source")
        st.markdown("**H&M weekly transaction counts**")
        st.caption("No Instagram caption data is connected.")

    data, metadata, error = load_hm_weekly_data()
    if error:
        st.error(error)
        st.info(
            "The H&M dashboard requires outputs/hm_weekly_trends.csv. "
            "No sample or placeholder trend results are displayed."
        )
        return

    if page == "Home Dashboard":
        render_home_dashboard(data, metadata)
    elif page == "Colour Trends":
        render_colour_trends(data, metadata)
    elif page == "Product Trends":
        render_product_trends(data, metadata)
    elif page == "Weekly Trend Tracker":
        render_weekly_trend_tracker(data, metadata)
    elif page == "Trend Comparison":
        render_trend_comparison(data, metadata)


if __name__ == "__main__":
    main()
