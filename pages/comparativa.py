import dash
from dash import dcc, html, Input, Output, ctx
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import math

# Importar la función que unifica los datos desde data_manager.py
from data_manager import get_comparison_data

# Registrar la página en la aplicación Dash
dash.register_page(__name__, path='/comparativa', name='Comparativa de Perfiles')

# --- 1. Carga de Datos y Preparación ---
df_comparison = get_comparison_data()

# Mapeo para convertir los IDs de los cursos a nombres legibles
CURSOS_MAP = {
    132: 'Fundamentos de investigación',
    118: 'Sistemas eléctricos',
    75: 'Tecnologías e interfaces de computadoras'
}

# Diccionario unificado para los colores de los perfiles.
PROFILE_COLORS = {
    'Motivación Alta': '#28a745', 'Motivación Media': '#ffc107', 'Motivación Baja': '#dc3545',
    'Alta Motivación Autónoma': '#28a745', 'Motivación Moderada': '#ffc107', 'Motivación Controlada / Baja': '#dc3545',
    'Verde': '#28a745', 'Amarillo': '#ffc107', 'Rojo': '#dc3545',
    'No Aplica': '#6c757d', 'Sin Perfil': '#ced4da'
}

# Crear las opciones para el menú desplegable (dropdown) de cursos
opciones_curso = [{'label': nombre, 'value': id_curso} for id_curso, nombre in CURSOS_MAP.items()]
opciones_curso.insert(0, {'label': 'Todos los Cursos', 'value': 'ALL'})

# --- 2. Funciones Auxiliares para crear componentes ---
def create_summary_card(title, value_id, icon):
    """Crea una tarjeta de resumen pequeña para la fila de filtros."""
    return dbc.Card(dbc.CardBody([
        html.Div([
            html.Div(html.I(className=f"{icon} fs-3")),
            html.Div([
                html.P(title, className="mb-0 text-secondary small"),
                html.H5(id=value_id, className="mb-0 fw-bold")
            ], className="ms-3")
        ], className="d-flex align-items-center")
    ]), className="shadow-sm border-0")

def create_kpi_card(title, count, icon, color):
    """Crea una tarjeta de KPI con ícono y color para los perfiles de motivación."""
    return dbc.Card(dbc.CardBody([
        html.Div([
            html.Div(html.I(className=f"bi {icon} fs-1", style={'color': color})),
            html.Div([
                html.P(title, className="mb-0 text-secondary fw-bold"),
                html.H3(f"{count}", className="mb-0 fw-bolder")
            ], className="ms-3")
        ], className="d-flex align-items-center")
    ]), className="shadow-sm border-0 mb-4")

STUDENTS_PER_PAGE = 5  # Número de estudiantes a mostrar por página en la tabla

# --- 3. Layout de la Página ---
# Aquí se define la estructura visual de la página con todos sus componentes.
layout = dbc.Container([
    html.H2("Percepción de la Motivación", className="text-center my-4 fw-bold"),
    
    # Fila 1: Filtro de curso y tarjetas de resumen
    dbc.Row([
        dbc.Col([
            html.H5("Filtro por Curso", className="fw-bold"),
            dcc.Dropdown(id='curso-dropdown-comp', options=opciones_curso, value='ALL', clearable=False)
        ], md=6),
        dbc.Col(create_summary_card("Total Estudiantes", "total-students-card", "bi bi-people-fill"), md=3),
        dbc.Col(create_summary_card("Modalidad", "modality-card", "bi bi-display"), md=3),
    ], align="center", className="mb-4"),

    # Fila 2: Gráfico de distribución (centrado y más pequeño)
    dbc.Row([
        dbc.Col(dcc.Graph(id='semester-bar-chart'), md=10) # Reducido a 10 columnas
    ], justify="center", className="mb-4"),

    html.H4("Comparativa de perfiles", className="text-center mt-4 mb-3"),
    html.Hr(),

    # Fila 3: Tarjetas KPI LADHE (Contenedor con ID)
    html.H4("Perfiles LADHE (Learning Analytics Dashboard in Higher Education)", className="text-center mt-3 mb-3"), #"text-center mt-4 mb-3"
    dbc.Row(id='kpi-container-ladhe', className="mb-3 g-3"),    #"mb-4 g-3"

    # --- NUEVO: Fila 4: Tarjetas KPI AMS ---
    html.H4("Perfiles AMS (Academic Motivation Scale)", className="text-center mt-3 mb-3"),
    dbc.Row(id='kpi-container-ams', className="mb-3 g-3"),

    # --- NUEVO: Fila 5: Tarjetas KPI IMI ---
    html.H4("Perfiles IMI (Intrinsic Motivation Inventory)", className="text-center mt-3 mb-3"),
    dbc.Row(id='kpi-container-imi', className="mb-3 g-3"),
    
    # Fila 4: Tabla de estudiantes y controles de paginación
    html.Hr(),
    html.H4("Comparativa de Perfiles por Estudiante", className="mt-4"),
    html.Div(id='table-container-comp'),
    html.Div(
        dbc.Pagination(
            id='pagination-component',
            active_page=1, max_value=10,
            fully_expanded=False, first_last=True, previous_next=True,
            style={'display': 'none'}
        ),
        className="d-flex justify-content-center mt-4"
    )
    
], fluid=True)


# --- 4. Callback Principal ---
# Este callback controla toda la interactividad de la página.
@dash.callback(
    Output('total-students-card', 'children'),
    Output('modality-card', 'children'),
    Output('semester-bar-chart', 'figure'),
    Output('kpi-container-ladhe', 'children'), # ID actualizado
    Output('table-container-comp', 'children'),
    Output('pagination-component', 'max_value'),
    Output('pagination-component', 'active_page'),
    Output('pagination-component', 'style'),
    # --- NUEVO: Salidas para las nuevas filas de KPIs ---
    Output('kpi-container-ams', 'children'),
    Output('kpi-container-imi', 'children'),
    Input('curso-dropdown-comp', 'value'),
    Input('pagination-component', 'active_page')
)
def update_comparativa_page(curso, active_page):
    triggered_id = ctx.triggered_id
    current_page = 1
    if triggered_id == 'pagination-component' and active_page is not None:
        current_page = active_page

    # 1. Filtrar DataFrame
    df_filtrado = df_comparison.copy()
    if curso != 'ALL':
        df_filtrado = df_filtrado[df_filtrado['Curso'] == curso]

    # 2. Calcular KPIs de resumen
    total_estudiantes = len(df_filtrado)
    modalidad_str = df_filtrado['Modalidad'].mode()[0] if not df_filtrado.empty and not df_filtrado['Modalidad'].mode().empty else "N/A"
        
    # 3. Crear Gráfico de Semestres (con apariencia mejorada)
    fig_semestres = go.Figure()
    if not df_filtrado.empty:
        orden_semestres = ['primero', 'segundo', 'tercero', 'cuarto', 'quinto', 'sexto', 'séptimo', 'octavo', 'noveno', 'décimo']
        semestre_counts = df_filtrado['Semestre'].value_counts().reindex(orden_semestres).dropna()
        if not semestre_counts.empty:
            fig_semestres = px.bar(
                semestre_counts,
                x=semestre_counts.index,
                y=semestre_counts.values,
                title="Distribución de Estudiantes por Semestre",
                labels={'index': 'Semestre', 'value': 'Número de Estudiantes'},
                text=semestre_counts.values,
                color=semestre_counts.index, # Asigna un color por cada semestre
                color_discrete_sequence=px.colors.qualitative.Pastel # Paleta de colores suaves
            )
    # Mejoras visuales
    fig_semestres.update_layout(
        height=250, title_x=0.5, showlegend=False,
        yaxis_title=None, xaxis_title=None, bargap=0.2,
        margin=dict(t=50, b=20, l=20, r=20)
    )
    fig_semestres.update_traces(
        textposition='outside',
        marker_line_color='rgb(8,48,107)', # Borde de las barras
        marker_line_width=1.5, opacity=0.8
    )

    # 4. Calcular KPIs de perfil (basado en LADHE)
    counts_ladhe = df_filtrado['Perfil_LADHE'].value_counts()
    kpi_cards_ladhe = dbc.Row([
        dbc.Col(create_kpi_card("Motivación Baja (LADHE)", counts_ladhe.get('Rojo', 0), "bi bi-exclamation-triangle-fill", "#dc3545"), md=4),
        dbc.Col(create_kpi_card("Motivación Media (LADHE)", counts_ladhe.get('Amarillo', 0), "bi bi-people-fill", "#ffc107"), md=4),
        dbc.Col(create_kpi_card("Motivación Alta (LADHE)", counts_ladhe.get('Verde', 0), "bi bi-trophy-fill", "#28a745"), md=4),
    ])

    # --- NUEVO: Crear Tarjetas KPI AMS ---
    counts_ams = df_filtrado['Perfil_AMS'].value_counts()
    kpi_cards_ams = dbc.Row([
        dbc.Col(create_kpi_card("Motivación Baja (AMS)", counts_ams.get('Motivación Baja', 0), "bi-emoji-frown-fill", "#dc3545"), md=4), # Ícono ajustado
        dbc.Col(create_kpi_card("Motivación Media (AMS)", counts_ams.get('Motivación Media', 0), "bi-emoji-neutral-fill", "#ffc107"), md=4),
        dbc.Col(create_kpi_card("Motivación Alta (AMS)", counts_ams.get('Motivación Alta', 0), "bi-emoji-smile-fill", "#28a745"), md=4),
    ])

    # --- NUEVO: Crear Tarjetas KPI IMI ---
    counts_imi = df_filtrado['Perfil_IMI'].value_counts()
    kpi_cards_imi = dbc.Row([
        dbc.Col(create_kpi_card("Motivación Controlada / Baja (IMI)", counts_imi.get('Motivación Controlada / Baja', 0), "bi-emoji-frown-fill", "#dc3545"), md=4),
        dbc.Col(create_kpi_card("Motivación Moderada (IMI)", counts_imi.get('Motivación Moderada', 0), "bi-emoji-neutral-fill", "#ffc107"), md=4),
        dbc.Col(create_kpi_card("Alta Motivación Autónoma (IMI)", counts_imi.get('Alta Motivación Autónoma', 0), "bi-emoji-smile-fill", "#28a745"), md=4),
    ])

    # 5. Aplicar paginación a la tabla
    total_pages = math.ceil(total_estudiantes / STUDENTS_PER_PAGE) if total_estudiantes > 0 else 1
    current_page = min(current_page, total_pages)
    start_idx = (current_page - 1) * STUDENTS_PER_PAGE
    end_idx = start_idx + STUDENTS_PER_PAGE
    df_paginado = df_filtrado.iloc[start_idx:end_idx]

    # 6. Crear la tabla de estudiantes con círculos de colores
    table_header = [html.Thead(html.Tr([html.Th("#"), html.Th("Matrícula"), html.Th("AMS"), html.Th("IMI"), html.Th("LADHE")]))]
    table_rows = []
    for i, (_, row) in enumerate(df_paginado.iterrows()):
        table_rows.append(html.Tr([
            html.Td(start_idx + i + 1, className="align-middle"),
            html.Td(row['Matricula'], className="align-middle"),
            html.Td(html.Div(style={'height': '25px', 'width': '25px', 'backgroundColor': PROFILE_COLORS.get(row['Perfil_AMS']), 'borderRadius': '50%', 'margin': 'auto'}), style={'textAlign': 'center'}),
            html.Td(html.Div(style={'height': '25px', 'width': '25px', 'backgroundColor': PROFILE_COLORS.get(row['Perfil_IMI']), 'borderRadius': '50%', 'margin': 'auto'}), style={'textAlign': 'center'}),
            html.Td(html.Div(style={'height': '25px', 'width': '25px', 'backgroundColor': PROFILE_COLORS.get(row['Perfil_LADHE']), 'borderRadius': '50%', 'margin': 'auto'}), style={'textAlign': 'center'}),
        ]))
    table_body = [html.Tbody(table_rows)]
    tabla = dbc.Table(table_header + table_body, bordered=True, striped=True, hover=True, className="mt-4")
    
    # 7. Determinar la visibilidad del componente de paginación
    pagination_style = {'display': 'flex'} if total_pages > 1 else {'display': 'none'}
    
    # 8. Devolver todos los componentes y propiedades actualizados
    return (total_estudiantes, modalidad_str, fig_semestres, kpi_cards_ladhe, tabla,
            total_pages, current_page, pagination_style,
            kpi_cards_ams, kpi_cards_imi)