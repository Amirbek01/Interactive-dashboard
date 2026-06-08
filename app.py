import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd

# Загружаем и чистим данные
df = pd.read_excel('Asia-Pacific_aggregated_data_up_to-2026-02-28.xlsx')
df = df.dropna(subset=['CENTROID_LATITUDE', 'CENTROID_LONGITUDE'])
df['FATALITIES'] = pd.to_numeric(df['FATALITIES'], errors='coerce').fillna(0)

# Инициализируем приложение с темой FLATLY
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])
server = app.server

# Простая шапка
navbar = dbc.NavbarSimple(
    brand="AK | Conflict Analytics Dashboard",
    brand_style={'fontSize': '22px', 'fontWeight': 'bold'},
    color="primary",
    dark=True,
    className="mb-4"
)

# Вкладка 1: Основные графики и карта (4 интерактивных компонента)
tab1_content = dbc.Card(
    dbc.CardBody([
        # Компонент About / Help (закрывает требование ТЗ)
        html.Div([
            html.H5("About this Analytics Dashboard", className="alert-heading", style={'color': '#2c3e50', 'fontWeight': 'bold'}),
            html.P("This platform provides interactive monitoring and geospatial analysis of conflict events in the Asia-Pacific region. "
                   "Select a country from the dropdown below to update the entire dashboard. "
                   "The charts dynamically display conflict densities, distribution of disorder types, event frequencies, and historical fatality trends. "
                   "Use the second tab for advanced cross-filtering over granular event logs."),
            html.Hr()
        ], style={'marginBottom': '25px', 'padding': '10px', 'backgroundColor': '#f8f9fa', 'borderRadius': '5px'}),
        
        # Строка с фильтром
        dbc.Row([
            dbc.Col([
                html.Label("Filter dashboard by Country:", style={'fontWeight': 'bold', 'color': '#2c3e50'}),
                dcc.Dropdown(
                    id='country-filter',
                    options=[{'label': c, 'value': c} for c in sorted(df['COUNTRY'].unique())],
                    value=df['COUNTRY'].unique()[0],
                    clearable=False
                )
            ], width=4)
        ], className="mb-4"),
        
        # Строка с основными графиками
        dbc.Row([
            # Левая колонка: Карта
            dbc.Col(dcc.Graph(id='map-chart', style={'height': '730px'}), width=7),
            
            # Правая колонка: Три графика в столбик
            dbc.Col([
                html.Div([
                    dcc.Graph(id='pie-chart', style={'height': '230px'})
                ], className="mb-3"),
                html.Div([
                    dcc.Graph(id='line-chart', style={'height': '230px'})
                ], className="mb-3"),
                html.Div([
                    dcc.Graph(id='event-bar-chart', style={'height': '230px'})
                ])
            ], width=5)
        ])
    ]), className="mt-2"
)

# Вкладка 2: Таблица и глубокий анализ (2 интерактивных компонента)
tab2_content = dbc.Card(
    dbc.CardBody([
        html.H5("Select a row in the table to cross-filter the sub-event chart below by province", className="text-muted mb-3"),
        # Компонент 5: Интерактивная таблица данных
        dash_table.DataTable(
            id='data-table',
            columns=[{"name": i, "id": i} for i in ['WEEK', 'COUNTRY', 'ADMIN1', 'EVENT_TYPE', 'FATALITIES']],
            data=[],  # Данные теперь загружаются динамически через колбэк
            page_size=8,
            row_selectable="single",
            selected_rows=[0],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'left', 'padding': '10px'},
            style_header={'backgroundColor': '#2C3E50', 'color': 'white', 'fontWeight': 'bold'}
        ),
        html.Hr(className="my-4"),
        # Компонент 6: График подтипов конфликтов, зависимый от таблицы
        dbc.Row([
            dbc.Col(dcc.Graph(id='sub-event-chart'), width=12)
        ])
    ]), className="mt-2"
)

# Общий макет с вкладками
app.layout = dbc.Container([
    navbar,
    dbc.Tabs([
        dbc.Tab(tab1_content, label="Geospatial & Main Trends", tab_id="tab-1"),
        dbc.Tab(tab2_content, label="Detailed Logs & Cross-Filtering", tab_id="tab-2"),
    ], id="tabs", active_tab="tab-1")
], fluid=True)


# Колбэк для первой вкладки (обновляет сразу 4 графика при смене страны)
@app.callback(
    [Output('map-chart', 'figure'),
     Output('pie-chart', 'figure'),
     Output('line-chart', 'figure'),
     Output('event-bar-chart', 'figure')],
    [Input('country-filter', 'value')]
)
def update_tab1(selected_country):
    dff = df[df['COUNTRY'] == selected_country]
    
    # 1. Карта
    fig_map = px.scatter_mapbox(dff, lat="CENTROID_LATITUDE", lon="CENTROID_LONGITUDE", 
                                color="EVENT_TYPE", size="FATALITIES", zoom=3, 
                                height=710, title=f"Conflict Map: {selected_country}")
    fig_map.update_layout(mapbox_style="open-street-map", margin={"r":0,"t":40,"l":0,"b":0})
    
    # 2. Круговая диаграмма типов нарушений
    fig_pie = px.pie(dff, names='DISORDER_TYPE', title="Disorder Types Distribution")
    fig_pie.update_layout(margin={"r":0,"t":40,"l":0,"b":0})
    
    # 3. Линейный график динамики жертв
    fig_line = px.line(dff.groupby('WEEK')['FATALITIES'].sum().reset_index(), 
                       x='WEEK', y='FATALITIES', title="Fatalities Timeline")
    fig_line.update_layout(margin={"r":0,"t":40,"l":0,"b":0})
    
    # 4. Столбчатый график основных типов событий
    event_counts = dff['EVENT_TYPE'].value_counts().reset_index()
    event_counts.columns = ['EVENT_TYPE', 'count']
    fig_event = px.bar(event_counts, x='EVENT_TYPE', y='count', title="Event Type Frequency", color='EVENT_TYPE')
    fig_event.update_layout(margin={"r":0,"t":40,"l":0,"b":0}, showlegend=False)
    
    return fig_map, fig_pie, fig_line, fig_event


# Дополнительный колбэк для обновления данных в таблице при смене страны
@app.callback(
    Output('data-table', 'data'),
    [Input('country-filter', 'value')]
)
def update_table_data(selected_country):
    dff = df[df['COUNTRY'] == selected_country]
    return dff.to_dict('records')


# Исправленный колбэк для второй вкладки (кросс-фильтрация по конкретной провинции из строки)
@app.callback(
    Output('sub-event-chart', 'figure'),
    [Input('data-table', 'derived_virtual_data'),
     Input('data-table', 'derived_virtual_selected_rows')]
)
def update_sub_event_chart(rows, selected_rows):
    if not rows or not selected_rows or selected_rows[0] >= len(rows):
        return px.bar(title="Select a row in the table above to visualize specific data")
    
    # Берем конкретную провинцию из выделенной пользователем строки таблицы
    selected_row = rows[selected_rows[0]]
    country_name = selected_row['COUNTRY']
    province_name = selected_row['ADMIN1']
    
    # Фильтруем глобальный датасет именно по этой провинции текущей страны
    dff_province = df[(df['COUNTRY'] == country_name) & (df['ADMIN1'] == province_name)]
    sub_events = dff_province.groupby('SUB_EVENT_TYPE')['FATALITIES'].sum().reset_index()
    
    fig = px.bar(sub_events, x='SUB_EVENT_TYPE', y='FATALITIES', color='FATALITIES',
                 title=f"Sub-Event Types Total Fatalities in {province_name} ({country_name})")
    fig.update_layout(margin={"r":0,"t":40,"l":0,"b":0})
    return fig

if __name__ == '__main__':
    app.run(debug=True)