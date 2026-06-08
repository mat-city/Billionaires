"""
Forbes Billionaires 1997–2024 — Dash Interactive App
Run: python3 billionaires_app.py  → öffnet http://127.0.0.1:8050
"""

import re
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output

# ── 1. Daten laden & aufbereiten ─────────────────────────────────────────────

import os
_BASE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(_BASE, "all_billionaires_1997_2024.csv")
DB  = os.path.join(_BASE, "billionaires.db")
df = pd.read_csv(CSV, low_memory=False)

def parse_networth(v):
    if pd.isna(v):
        return None
    v = str(v).strip()
    m = re.match(r"([\d.]+)\s*B", v)
    if m:
        return float(m.group(1))
    m = re.match(r"([\d.]+)\s*M", v)
    if m:
        return float(m.group(1)) / 1000
    try:
        return float(v)
    except ValueError:
        return None

df["net_worth_b"] = df["net_worth"].apply(parse_networth)

CONTINENT_MAP = {
    "Algeria": "Africa", "Angola": "Africa", "Egypt": "Africa",
    "Morocco": "Africa", "Nigeria": "Africa", "South Africa": "Africa",
    "Tanzania": "Africa", "Uganda": "Africa", "Zimbabwe": "Africa",
    "Eswatini (Swaziland)": "Africa", "Swaziland": "Africa",
    "Argentina": "South America", "Barbados": "North America",
    "Belize": "North America", "Brazil": "South America",
    "Canada": "North America", "Chile": "South America",
    "Colombia": "South America", "Guatemala": "North America",
    "Mexico": "North America", "Panama": "North America",
    "Peru": "South America", "St. Kitts and Nevis": "North America",
    "United States": "North America", "Uruguay": "South America",
    "Venezuela": "South America",
    "Armenia": "Asia", "Bangladesh": "Asia", "China": "Asia",
    "Georgia": "Asia", "Hong Kong": "Asia", "India": "Asia",
    "Indonesia": "Asia", "Israel": "Asia", "Japan": "Asia",
    "Kazakhstan": "Asia", "Kuwait": "Asia", "Lebanon": "Asia",
    "Macao": "Asia", "Macau": "Asia", "Malaysia": "Asia",
    "Nepal": "Asia", "Oman": "Asia", "Pakistan": "Asia",
    "Philippines": "Asia", "Qatar": "Asia", "Saudi Arabia": "Asia",
    "Singapore": "Asia", "South Korea": "Asia", "Taiwan": "Asia",
    "Thailand": "Asia", "Turkey": "Asia",
    "United Arab Emirates": "Asia", "Vietnam": "Asia",
    "Australia": "Oceania", "New Zealand": "Oceania",
    "Austria": "Europe", "Belgium": "Europe", "Bulgaria": "Europe",
    "Croatia": "Europe", "Cyprus": "Europe",
    "Czech Republic": "Europe", "Czechia": "Europe",
    "Denmark": "Europe", "Estonia": "Europe", "Finland": "Europe",
    "France": "Europe", "Germany": "Europe", "Greece": "Europe",
    "Guernsey": "Europe", "Hungary": "Europe", "Iceland": "Europe",
    "Ireland": "Europe", "Italy": "Europe", "Liechtenstein": "Europe",
    "Lithuania": "Europe", "Luxembourg": "Europe", "Monaco": "Europe",
    "Netherlands": "Europe", "Norway": "Europe", "Poland": "Europe",
    "Portugal": "Europe", "Romania": "Europe", "Russia": "Europe",
    "Slovakia": "Europe", "Spain": "Europe", "Sweden": "Europe",
    "Switzerland": "Europe", "Ukraine": "Europe",
    "United Kingdom": "Europe",
}
df["continent"] = df["country_of_citizenship"].map(CONTINENT_MAP).fillna("Other")

# ── 2. In SQLite speichern ───────────────────────────────────────────────────

with sqlite3.connect(DB) as con:
    df.to_sql("billionaires", con, if_exists="replace", index=False)

# ── 3. Aggregierte Tabellen ──────────────────────────────────────────────────

years = [int(y) for y in sorted(df["year"].unique())]
latest_year = max(years)

top_industries = (
    df.groupby("business_category")["net_worth_b"]
    .sum().nlargest(10).index.tolist()
)

yearly = (
    df.groupby("year")
    .agg(count=("full_name", "count"), total_wealth=("net_worth_b", "sum"))
    .reset_index()
)

ind_year = (
    df[df["business_category"].isin(top_industries)]
    .groupby(["year", "business_category"])
    .agg(count=("full_name", "count"), total_wealth=("net_worth_b", "sum"))
    .reset_index()
)

cont_year = (
    df.groupby(["year", "continent"])
    .agg(count=("full_name", "count"), total_wealth=("net_worth_b", "sum"))
    .reset_index()
)

gender_year = (
    df.groupby(["year", "gender"])
    .agg(count=("full_name", "count"))
    .reset_index()
)

selfmade_year = (
    df.groupby(["year", "self_made"])
    .agg(count=("full_name", "count"))
    .reset_index()
)
selfmade_year["label"] = selfmade_year["self_made"].map(
    lambda x: "Self-made" if x else "Inherited"
)

country_year = (
    df.groupby(["year", "country_of_citizenship"])
    .agg(count=("full_name", "count"), total_wealth=("net_worth_b", "sum"),
         avg_wealth=("net_worth_b", "mean"), avg_age=("age", "mean"))
    .reset_index()
    .rename(columns={"country_of_citizenship": "country"})
)
country_year["continent"] = country_year["country"].map(CONTINENT_MAP).fillna("Other")
country_year["avg_age"] = country_year["avg_age"].round(1)

# ── 4. Dash App ──────────────────────────────────────────────────────────────

TEMPLATE = "plotly_dark"
app = Dash(__name__, title="Forbes Billionaires 1997–2024")

app.layout = html.Div(
    style={"backgroundColor": "#111", "color": "#eee", "fontFamily": "sans-serif", "padding": "20px"},
    children=[
        html.H1("Forbes Billionaires 1997–2024", style={"textAlign": "center"}),

        dcc.Tabs(
            style={"marginBottom": "20px"},
            children=[

                # ── Tab 1: Überblick ─────────────────────────────────────────
                dcc.Tab(label="Überblick", style={"backgroundColor": "#222", "color": "#eee"},
                        selected_style={"backgroundColor": "#444", "color": "#fff"},
                        children=[
                    html.Div(style={"display": "flex", "gap": "10px"}, children=[
                        dcc.Graph(id="g-count", style={"flex": 1}),
                        dcc.Graph(id="g-wealth", style={"flex": 1}),
                    ]),
                    html.P("⚠ Vermögenswerte sind nicht inflationsbereinigt (nominale USD).",
                           style={"color": "#f0ad4e", "fontSize": "12px", "marginTop": "4px"}),
                    html.Div(style={"display": "flex", "gap": "10px"}, children=[
                        dcc.Graph(id="g-gender", style={"flex": 1}),
                        dcc.Graph(id="g-selfmade", style={"flex": 1}),
                    ]),
                ]),

                # ── Tab 2: Branchen ──────────────────────────────────────────
                dcc.Tab(label="Branchen", style={"backgroundColor": "#222", "color": "#eee"},
                        selected_style={"backgroundColor": "#444", "color": "#fff"},
                        children=[
                    html.Div(style={"display": "flex", "gap": "10px"}, children=[
                        dcc.Graph(id="g-ind-count", style={"flex": 1}),
                        dcc.Graph(id="g-ind-wealth", style={"flex": 1}),
                    ]),
                    html.P("⚠ Vermögenswerte sind nicht inflationsbereinigt (nominale USD).",
                           style={"color": "#f0ad4e", "fontSize": "12px", "marginTop": "4px"}),
                    html.Div(style={"marginTop": "10px"}, children=[
                        html.Label("Jahr für Top-10-Balken:", style={"marginRight": "10px"}),
                        dcc.Slider(
                            id="slider-year-ind",
                            min=min(years), max=max(years), step=1,
                            value=latest_year,
                            marks={y: str(y) for y in years[::4]},
                            tooltip={"placement": "bottom"},
                        ),
                    ]),
                    dcc.Graph(id="g-ind-bar"),
                ]),

                # ── Tab 3: Länder / Kontinente ───────────────────────────────
                dcc.Tab(label="Länder & Kontinente", style={"backgroundColor": "#222", "color": "#eee"},
                        selected_style={"backgroundColor": "#444", "color": "#fff"},
                        children=[
                    html.Div(style={"display": "flex", "gap": "10px"}, children=[
                        dcc.Graph(id="g-cont-count", style={"flex": 1}),
                        dcc.Graph(id="g-cont-wealth", style={"flex": 1}),
                    ]),
                    html.Div(style={"marginTop": "10px"}, children=[
                        html.Label("Jahr für Weltkarte:", style={"marginRight": "10px"}),
                        dcc.Slider(
                            id="slider-year-map",
                            min=min(years), max=max(years), step=1,
                            value=latest_year,
                            marks={y: str(y) for y in years[::4]},
                            tooltip={"placement": "bottom"},
                        ),
                    ]),
                    dcc.Graph(id="g-map"),
                    html.P("⚠ Vermögenswerte sind nicht inflationsbereinigt (nominale USD).",
                           style={"color": "#f0ad4e", "fontSize": "12px", "marginTop": "4px"}),
                ]),

                # ── Tab 4: Bubble Animated ───────────────────────────────────
                dcc.Tab(label="Animierter Bubble-Chart", style={"backgroundColor": "#222", "color": "#eee"},
                        selected_style={"backgroundColor": "#444", "color": "#fff"},
                        children=[
                    dcc.Graph(id="g-bubble", style={"height": "700px"}),
                    html.P("⚠ Vermögenswerte sind nicht inflationsbereinigt (nominale USD). "
                           "Die Kreisgröße entspricht der Anzahl der Milliardäre des jeweiligen Landes. "
                           "Länder können in einzelnen Jahren fehlen, wenn keine oder unvollständige Daten vorliegen.",
                           style={"color": "#f0ad4e", "fontSize": "12px", "marginTop": "4px"}),
                ]),

                # ── Tab 5: Top-Milliardäre ───────────────────────────────────
                dcc.Tab(label="Top-Milliardäre", style={"backgroundColor": "#222", "color": "#eee"},
                        selected_style={"backgroundColor": "#444", "color": "#fff"},
                        children=[
                    html.Div(style={"marginTop": "20px"}, children=[
                        html.Label("Jahr:", style={"marginRight": "10px"}),
                        dcc.Slider(
                            id="slider-year-top",
                            min=min(years), max=max(years), step=1,
                            value=latest_year,
                            marks={y: str(y) for y in years[::4]},
                            tooltip={"placement": "bottom"},
                        ),
                    ]),
                    dcc.Graph(id="g-top"),
                ]),
            ],
        ),
    ],
)

# ── 5. Callbacks ─────────────────────────────────────────────────────────────

@app.callback(
    Output("g-count", "figure"),
    Output("g-wealth", "figure"),
    Output("g-gender", "figure"),
    Output("g-selfmade", "figure"),
    Input("g-count", "id"),  # dummy trigger — static charts
)
def update_overview(_):
    fig_count = px.line(yearly, x="year", y="count", markers=True,
                        title="Anzahl Milliardäre pro Jahr",
                        labels={"count": "Anzahl", "year": "Jahr"},
                        template=TEMPLATE)

    fig_wealth = px.line(yearly, x="year", y="total_wealth", markers=True,
                         title="Gesamtvermögen pro Jahr (USD Mrd.)",
                         labels={"total_wealth": "USD Mrd.", "year": "Jahr"},
                         template=TEMPLATE)

    fig_gender = px.bar(gender_year, x="year", y="count", color="gender",
                        barmode="stack",
                        title="Geschlechterverteilung pro Jahr",
                        labels={"count": "Anzahl", "year": "Jahr", "gender": "Geschlecht"},
                        template=TEMPLATE)

    fig_selfmade = px.bar(selfmade_year, x="year", y="count", color="label",
                          barmode="stack",
                          title="Self-made vs. Geerbt pro Jahr",
                          labels={"count": "Anzahl", "year": "Jahr", "label": "Herkunft"},
                          template=TEMPLATE)

    return fig_count, fig_wealth, fig_gender, fig_selfmade


@app.callback(
    Output("g-ind-count", "figure"),
    Output("g-ind-wealth", "figure"),
    Input("g-ind-count", "id"),
)
def update_industry_lines(_):
    fig_ic = px.area(ind_year, x="year", y="count", color="business_category",
                     title="Milliardäre nach Branche (Anzahl)",
                     labels={"count": "Anzahl", "year": "Jahr",
                             "business_category": "Branche"},
                     template=TEMPLATE)

    fig_iw = px.area(ind_year, x="year", y="total_wealth", color="business_category",
                     title="Vermögen nach Branche (USD Mrd.)",
                     labels={"total_wealth": "USD Mrd.", "year": "Jahr",
                             "business_category": "Branche"},
                     template=TEMPLATE)
    return fig_ic, fig_iw


@app.callback(
    Output("g-ind-bar", "figure"),
    Input("slider-year-ind", "value"),
)
def update_industry_bar(year):
    sub = (
        df[df["year"] == year]
        .groupby("business_category")
        .agg(count=("full_name", "count"), total_wealth=("net_worth_b", "sum"))
        .reset_index()
        .nlargest(15, "count")
        .sort_values("count")
    )
    fig = px.bar(sub, x="count", y="business_category", orientation="h",
                 color="total_wealth",
                 color_continuous_scale="Viridis",
                 title=f"Top-15 Branchen {year} — Anzahl & Vermögen",
                 labels={"count": "Anzahl", "business_category": "Branche",
                         "total_wealth": "Gesamt (USD Mrd.)"},
                 template=TEMPLATE)
    return fig


@app.callback(
    Output("g-cont-count", "figure"),
    Output("g-cont-wealth", "figure"),
    Input("g-cont-count", "id"),
)
def update_continent_lines(_):
    fig_cc = px.area(cont_year, x="year", y="count", color="continent",
                     title="Milliardäre nach Kontinent (Anzahl)",
                     labels={"count": "Anzahl", "year": "Jahr", "continent": "Kontinent"},
                     template=TEMPLATE)

    fig_cw = px.area(cont_year, x="year", y="total_wealth", color="continent",
                     title="Vermögen nach Kontinent (USD Mrd.)",
                     labels={"total_wealth": "USD Mrd.", "year": "Jahr",
                             "continent": "Kontinent"},
                     template=TEMPLATE)
    return fig_cc, fig_cw


@app.callback(
    Output("g-map", "figure"),
    Input("slider-year-map", "value"),
)
def update_map(year):
    sub = (
        df[df["year"] == year]
        .groupby("country_of_citizenship")
        .agg(count=("full_name", "count"), total_wealth=("net_worth_b", "sum"))
        .reset_index()
        .rename(columns={"country_of_citizenship": "country"})
    )
    fig = px.choropleth(sub, locations="country", locationmode="country names",
                        color="count", hover_name="country",
                        hover_data={"total_wealth": ":.1f"},
                        color_continuous_scale="Viridis",
                        title=f"Weltkarte — Anzahl Milliardäre {year}",
                        labels={"count": "Anzahl", "total_wealth": "Vermögen (USD Mrd.)"},
                        template=TEMPLATE)
    fig.update_layout(height=500)
    return fig


@app.callback(
    Output("g-bubble", "figure"),
    Input("g-bubble", "id"),
)
def update_bubble(_):
    import numpy as np
    sub = country_year[country_year["count"] >= 2].copy()
    sub = sub.sort_values("count", ascending=False)

    # Normalisierung auf 1–20 über alle Jahre (globale min/max)
    c_min = np.sqrt(country_year["count"].min())
    c_max = np.sqrt(country_year["count"].max())
    sub["size_norm"] = 1 + 19 * (np.sqrt(sub["count"]) - c_min) / (c_max - c_min)

    fig = px.scatter(sub, x="avg_age", y="total_wealth",
                     size="size_norm", color="continent",
                     hover_name="country",
                     hover_data={"count": True, "size_norm": False,
                                 "avg_age": ":.1f", "total_wealth": ":.0f"},
                     animation_frame="year",
                     size_max=40,
                     range_x=[30, 95],
                     range_y=[0, 6200],
                     opacity=0.7,
                     title="Milliardäre nach Land — Animiert 1997–2024",
                     labels={"avg_age": "Ø Alter",
                             "total_wealth": "Gesamtvermögen (USD Mrd.)",
                             "count": "Anzahl Milliardäre",
                             "continent": "Kontinent"},
                     template=TEMPLATE)
    fig.update_layout(height=650)
    return fig


@app.callback(
    Output("g-top", "figure"),
    Input("slider-year-top", "value"),
)
def update_top(year):
    sub = (
        df[df["year"] == year]
        .nlargest(20, "net_worth_b")
        [["full_name", "net_worth_b", "business_category", "country_of_citizenship"]]
        .sort_values("net_worth_b")
    )
    fig = px.bar(sub, x="net_worth_b", y="full_name", orientation="h",
                 color="business_category",
                 title=f"Top-20 Milliardäre {year}",
                 labels={"net_worth_b": "Vermögen (USD Mrd.)",
                         "full_name": "",
                         "business_category": "Branche"},
                 template=TEMPLATE)
    fig.update_layout(height=650, showlegend=True)
    return fig


# ── 6. Start ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("App läuft auf http://127.0.0.1:8050")
    import webbrowser
    webbrowser.open("http://127.0.0.1:8050")
    app.run(debug=False)
