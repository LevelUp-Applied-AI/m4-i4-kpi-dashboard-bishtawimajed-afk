import sys
import os
"""this is majd"""
# This tells Python to look one folder up for analysis.py
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import dash
from dash import dcc, html, Input, Output
import plotly.express as px
import plotly.graph_objects as go
from analysis import connect_db, extract_data, compute_kpis
import pandas as pd

app = dash.Dash(__name__, suppress_callback_exceptions=True)
server = app.server

engine = connect_db()
data = extract_data(engine)
kpis = compute_kpis(data)
df = kpis["df"]

app.layout = html.Div([
    dcc.Location(id='url', refresh=False),
    
    html.Div([
        html.H1("Amman Market Analytics Dashboard", style={'textAlign': 'center', 'color': '#2c3e50'}),
        html.Nav([
            dcc.Link('Page 1: Overview | ', href='/'),
            dcc.Link('Page 2: Time-Series | ', href='/page-2'),
            dcc.Link('Page 3: Cohort Analysis', href='/page-3'),
        ], style={'textAlign': 'center', 'marginBottom': '20px'})
    ], style={'padding': '20px', 'backgroundColor': '#f8f9fa'}),
    
    html.Div(id='page-content', style={'padding': '20px'})
])

@app.callback(Output('page-content', 'children'), [Input('url', 'pathname')])
def display_page(pathname):
    if pathname == '/page-2':
        return html.Div([
            html.H3("Page 2: Time-Series Deep Dive"),
            dcc.DatePickerRange(
                id='date-picker',
                start_date=df['order_date'].min(),
                end_date=df['order_date'].max(),
                display_format='YYYY-MM-DD'
            ),
            dcc.Graph(id='time-series-chart')
        ])
    elif pathname == '/page-3':
        fig_cohort = px.bar(df, x="city", y="revenue", color="category", barmode="group", title="Cohort Comparison by City")
        return html.Div([
            html.H3("Page 3: Cohort & Drill-down"),
            dcc.Graph(id='cohort-chart', figure=fig_cohort)
        ])
    else:
        return html.Div([
            html.H3("Page 1: KPI Overview"),
            dcc.Dropdown(
                id='city-filter',
                options=[{'label': c, 'value': c} for c in df['city'].unique()],
                value=None,
                placeholder="Select City"
            ),
            html.Div(id='gauge-container')
        ])

@app.callback(
    Output('time-series-chart', 'figure'),
    [Input('date-picker', 'start_date'), Input('date-picker', 'end_date')]
)
def update_timeseries(start, end):
    # تحويل التواريخ من نصوص إلى صيغة تواريخ يفهمها بايثون
    start_dt = pd.to_datetime(start)
    end_dt = pd.to_datetime(end)
    df['order_date'] = pd.to_datetime(df['order_date'])
    
    # الفلترة باستخدام التواريخ المحولة
    filtered_df = df[(df['order_date'] >= start_dt) & (df['order_date'] <= end_dt)]
    
    # تجميع البيانات للرسم
    daily_data = filtered_df.groupby('order_date')['revenue'].sum().reset_index()
    fig = px.line(daily_data, x='order_date', y='revenue', title="Revenue Trend")
    return fig

@app.callback(
    Output('gauge-container', 'children'),
    [Input('city-filter', 'value')]
)
def update_gauges(selected_city):
    filtered_df = df if not selected_city else df[df['city'] == selected_city]
    rev = filtered_df['revenue'].sum()
    
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = rev,
        title = {'text': f"Revenue for {selected_city if selected_city else 'All Cities'}"},
        gauge = {'axis': {'range': [None, 20000]}, 'bar': {'color': "darkblue"}}
    ))
    return dcc.Graph(figure=fig)

if __name__ == '__main__':
    # Change app.run_server to app.run
    app.run(debug=True, port=8050)