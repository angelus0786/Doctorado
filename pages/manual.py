import dash
from dash import dcc, html, Input, Output, ctx
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import math

# Importar AMBAS funciones de clustering desde el data_manager
from data_manager import get_clustered_ams_data, get_clustered_imi_data

dash.register_page(__name__, path='/manual', name='Análisis Manual')

# --- 1. Carga de Datos Inicial ---
df_ams = get_clustered_ams_data()
df_imi = get_clustered_imi_data()

# Preparar opciones de semestre
if 'Semestre' in df_ams.columns:
    # 1. Definir el orden correcto de los semestres
    orden_semestres = [
        'Primero', 'Segundo', 'Tercero', 'Cuarto', 'Quinto',
        'Sexto', 'Séptimo', 'Octavo', 'Noveno', 'Décimo'
    ]
    semestres_disponibles = df_ams['Semestre'].dropna().unique()
    
    # 2. Ordenar los semestres disponibles usando la lista de orden como referencia
    try:
        semestres_ordenados = sorted(
            semestres_disponibles,
            key=lambda s: orden_semestres.index(s.capitalize())
        )
    except ValueError:
        # Si un semestre no está en la lista, se usa el orden alfabético como respaldo
        semestres_ordenados = sorted(semestres_disponibles)
    
    # 3. Crear las opciones del dropdown usando el nombre del semestre directamente
    opciones_semestre = [{'label': f'Semestre {s}', 'value': s} for s in semestres_ordenados]
else:
    opciones_semestre = [{'label': 'No hay datos de semestre', 'value': 'ALL'}]
opciones_semestre.insert(0, {'label': 'Todos los Semestres', 'value': 'ALL'})
# ------


# --- 2. Funciones y Constantes ---
PROFILE_COLORS_AMS = {'Motivación Alta': '#28a745', 'Motivación Media': '#ffc107', 'Motivación Baja': '#dc3545', 'Sin Perfil': '#6c757d'}
PROFILE_COLORS_IMI = {'Alta Motivación Autónoma': '#28a745', 'Motivación Moderada': '#ffc107', 'Motivación Controlada / Baja': '#dc3545', 'Sin Perfil': '#6c757d'}
STUDENTS_PER_PAGE = 5

def create_profile_card(title, count, icon_name, icon_color):
    """Crea una tarjeta de KPI con un fondo blanco y un ícono coloreado."""
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Div(
                    html.I(className=f"bi {icon_name} fs-1", style={'color': icon_color}),
                    className="me-3"
                ),
                html.Div([
                    html.P(title, className="mb-0 text-secondary fw-bold"),
                    html.H3(f"{count}", className="mb-0 fw-bolder")
                ])
            ], className="d-flex align-items-center")
        ]),
        className="shadow-sm border-0 mb-4"
    )

# --- 3. Layout de la Página ---
layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H5("Selección de Instrumento", className="fw-bold"),
            dcc.Dropdown(
                id='instrumento-dropdown',
                options=[
                    {'label': 'Escala de Motivación Académica (AMS)', 'value': 'AMS'},
                    {'label': 'Inventario de Motivación Intrínseca (IMI)', 'value': 'IMI'}
                ],
                value='AMS', clearable=False
            ),
        ], md=6, className="mb-3"),
        dbc.Col([
            html.H5("Filtro por Semestre", className="fw-bold"),
            dcc.Dropdown(id='semestre-dropdown', options=opciones_semestre, value='ALL'),
        ], md=6, className="mb-3"),
    ], className="mb-4"),
    dbc.Row(id='graphs-container', className="mb-5"),
    dbc.Row(id='kpi-cards-container'),
    html.Hr(),
    html.H4("Lista de Estudiantes Filtrados", className="mt-4"),
    html.Div(id='tabla-estudiantes-container'),
    html.Div(id='paginacion-container', className="d-flex justify-content-center mt-4"),
], fluid=True)


# --- 4. Callbacks para la Interactividad ---

@dash.callback(
    Output('graphs-container', 'children'),
    Input('instrumento-dropdown', 'value'),
    Input('semestre-dropdown', 'value')
)
def update_charts(instrumento, semestre):
    df = df_ams if instrumento == 'AMS' else df_imi
    if semestre != 'ALL' and 'Semestre' in df.columns:
        df = df[df['Semestre'] == semestre]

    # Generar Gráfico de Dona
    total_students = len(df)
    counts = df['Perfil Motivacional'].value_counts().reset_index()
    counts.columns = ['Perfil Motivacional', 'count']
    colors_map = PROFILE_COLORS_AMS if instrumento == 'AMS' else PROFILE_COLORS_IMI
    
    fig_donut = go.Figure(go.Pie(
        labels=counts['Perfil Motivacional'], values=counts['count'], hole=.5,
        marker_colors=[colors_map.get(x, '#6c757d') for x in counts['Perfil Motivacional']],
        textinfo='label+percent', insidetextorientation='radial', hoverinfo='label+percent+value'
    ))
    fig_donut.update_layout(
        title_text='<b>Distribución de Perfiles</b>', title_x=0.5, showlegend=False,
        annotations=[dict(text=f'<b>{total_students}</b><br>Estudiantes', x=0.5, y=0.5, font_size=24, showarrow=False)]
    )

    # Generar Gráfico de Barras de Subescalas
    if instrumento == 'AMS':
        # --- DICCIONARIO CORREGIDO ---
        subscales_dict = {
            'M INTR: Conocer': ['MIS1', 'MIS2', 'MIS3', 'MIS4'],
            'M INTR: Superarse': ['MIH1', 'MIH2', 'MIH3', 'MIH4'],
            'M INTR: Experimentar': ['MIE1', 'MIE2', 'MIE3', 'MIE4'],
            'M EXTR: Identificada': ['MEI1', 'MEI2', 'MEI3', 'MEI4'],
            'M EXTR: Introyectada': ['MEY1', 'MEY2', 'MEY3', 'MEY4'],
            'M EXTR: Externa': ['MER1', 'MER2', 'MER3', 'MER4'],
            'Desmotivación': ['D1', 'D2', 'D3', 'D4']
        }
        title = '<b>Puntajes Promedio (AMS)</b>'
    else:  # IMI
        subscales_dict = {
            'Interés/Diversión': [f'Interest_0{i}' for i in range(1, 8)],
            'Competencia': [f'competence_0{i}' for i in range(1, 6)],
            'Elección': [f'choice_0{i}' for i in range(1, 6)],
            'Presión': [f'Pressure_0{i}' for i in range(1, 6)]
        }
        title = '<b>Puntajes Promedio (IMI)</b>'

    avg_scores = pd.DataFrame(
        [{'Subescala': name, 'Promedio': df[cols].mean(axis=1).mean()} for name, cols in subscales_dict.items()]
    ).sort_values(by='Promedio', ascending=True)

    fig_bar = px.bar(
        avg_scores, x='Promedio', y='Subescala', orientation='h', title=title,
        text=avg_scores['Promedio'].apply(lambda x: f'{x:.2f}'),
        color='Promedio', color_continuous_scale=px.colors.sequential.Viridis_r
    )
    fig_bar.update_layout(xaxis_title='Puntaje Promedio (1-7)', yaxis_title=None, coloraxis_showscale=False, title_x=0.5)
    fig_bar.update_traces(textposition='outside')
    
    return [dbc.Col(dcc.Graph(figure=fig_donut), md=6), dbc.Col(dcc.Graph(figure=fig_bar), md=6)]


@dash.callback(
    Output('kpi-cards-container', 'children'),
    Output('tabla-estudiantes-container', 'children'),
    Output('paginacion-container', 'children'),
    Input('instrumento-dropdown', 'value'),
    Input('semestre-dropdown', 'value'),
    Input({'type': 'page-btn', 'page': dash.ALL}, 'n_clicks')
)
def update_table_and_kpis(instrumento, semestre, page_clicks):
    triggered_id = ctx.triggered_id
    current_page = 1
    if isinstance(triggered_id, dict):
        current_page = triggered_id.get('page', 1)

    if instrumento == 'AMS':
        df = df_ams
        profile_names = ['Motivación Alta', 'Motivación Media', 'Motivación Baja']
        icons = ["bi-emoji-smile-fill", "bi-emoji-neutral-fill", "bi-emoji-frown-fill"]
        colors_map = PROFILE_COLORS_AMS
    else:  # IMI
        df = df_imi
        profile_names = ['Alta Motivación Autónoma', 'Motivación Moderada', 'Motivación Controlada / Baja']
        icons = ["bi-emoji-smile-fill", "bi-emoji-neutral-fill", "bi-emoji-frown-fill"]
        colors_map = PROFILE_COLORS_IMI

    if semestre != 'ALL' and 'Semestre' in df.columns:
        df = df[df['Semestre'] == semestre]

    # Crear Tarjetas KPI
    counts = df['Perfil Motivacional'].value_counts()
    kpi_cards = dbc.Row([
        dbc.Col(create_profile_card(profile_names[i], counts.get(profile_names[i], 0), icons[i], colors_map[profile_names[i]]), md=4)
        for i in range(len(profile_names))
    ])

    # Paginación y Tabla
    total_students = len(df)
    total_pages = math.ceil(total_students / STUDENTS_PER_PAGE) if total_students > 0 else 1
    start_idx = (current_page - 1) * STUDENTS_PER_PAGE
    end_idx = start_idx + STUDENTS_PER_PAGE
    df_paginado = df.iloc[start_idx:end_idx]

    table_header = [html.Thead(html.Tr([html.Th("#"), html.Th("Matrícula"), html.Th("Perfil Motivacional")]))]
    table_rows = []
    for i, (_, row) in enumerate(df_paginado.iterrows()):
        profile_color = colors_map.get(row['Perfil Motivacional'], '#6c757d')
        color_circle = html.Div(style={'height': '25px', 'width': '25px', 'backgroundColor': profile_color, 'borderRadius': '50%', 'margin': 'auto'})
        table_rows.append(html.Tr([
            html.Td(start_idx + i + 1, className="align-middle"),
            html.Td(row['Matricula'], className="align-middle"),
            html.Td(color_circle, style={'textAlign': 'center'})
        ]))
    table_body = [html.Tbody(table_rows)]
    tabla = dbc.Table(table_header + table_body, bordered=True, striped=True, hover=True, className="mt-4")

    paginacion = dbc.Pagination(
        max_value=total_pages, active_page=current_page,
        id={'type': 'page-btn', 'page': current_page},
        fully_expanded=False, first_last=True, previous_next=True
    ) if total_pages > 1 else None

    return kpi_cards, tabla, paginacion