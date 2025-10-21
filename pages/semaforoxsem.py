import dash
from dash import dcc, html, Input, Output, State, ctx
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import math
import warnings

# Importar las funciones necesarias de data_manager.py
from data_manager import get_advanced_clustered_data, db_connect

warnings.filterwarnings('ignore')
dash.register_page(__name__, path='/semaforoxsem', name='Semaforización')

# --- 1. Carga de Datos y Preparación ---
try:
    # Cargar los datos del clustering avanzado (ya contiene username, cluster, etc.)
    est_clust_1 = get_advanced_clustered_data()
    est_clust_1.rename(columns={'labels': 'cluster', 'mean_grade_assignment': 'grade', 'userna': 'username'}, inplace=True)
    est_clust_1['username'] = est_clust_1['username'].astype(str)

    # Cargar información adicional (semestre, curso) y perfiles
    conn = db_connect()
    query_extra = """
    SELECT u.username, s60.value as semestre_id, s_course.course as course_id
    FROM users u
    LEFT JOIN (SELECT userId, MAX(period) as max_p FROM survey_02 WHERE item = 60 GROUP BY userId) latest_s60 ON u.id = latest_s60.userId
    LEFT JOIN survey_02 s60 ON u.id = s60.userId AND s60.item = 60 AND s60.period = latest_s60.max_p
    LEFT JOIN (SELECT DISTINCT userId, course FROM survey_01) s_course ON u.id = s_course.userId
    """
    df_extra_info = pd.read_sql_query(query_extra, conn)
    # Cargar los perfiles y descripciones desde la BD
    df_perfiles_texto = pd.read_sql_query("SELECT perfil, descripcion FROM perfiles_moodle", conn)
    conn.close()

    MAPS_SEMESTRE = {1.0: 'primero', 2.0: 'segundo', 3.0: 'tercero', 4.0: 'cuarto', 5.0: 'quinto', 6.0: 'sexto'}
    df_extra_info['semestre'] = df_extra_info['semestre_id'].map(MAPS_SEMESTRE)
    df_extra_info['username'] = df_extra_info['username'].astype(str)

    est_clust_1 = pd.merge(
        est_clust_1,
        df_extra_info[['username', 'semestre', 'course_id']].drop_duplicates(subset=['username']),
        on='username', how='left'
    )
    est_clust_1.rename(columns={'course_id': 'course'}, inplace=True)
    est_clust_1.dropna(subset=['cluster'], inplace=True) # Eliminar filas si el cluster es nulo
    est_clust_1['cluster'] = est_clust_1['cluster'].astype(int)

except Exception as e:
    print(f"Error crítico cargando datos para semaforoxsem: {e}")
    est_clust_1 = pd.DataFrame(columns=['username', 'cluster', 'grade', 'situacion_laboral', 'relacion_amigos', 'semestre', 'course', 'priority'])
    df_perfiles_texto = pd.DataFrame({
        'perfil': ['Perfil Exitoso?', 'Perfil Participativo?', 'Perfil En Riesgo?'],
        'descripcion': ['Descripción no disponible.', 'Descripción no disponible.', 'Descripción no disponible.']
    })

# --- 2. Mapeos, Constantes y Opciones de Filtros ---
CURSOS_MAP = {
    132: 'Fundamentos de Investigación',
    118: 'Sistemas eléctricos para Informática',
    75: 'Tecnologías e interfaces para computadoras'
}
opciones_curso = [{'label': nombre, 'value': id_curso} for id_curso, nombre in CURSOS_MAP.items()]
opciones_curso.insert(0, {'label': 'Todos los Cursos', 'value': 'ALL'})

# Definición de Perfiles del Semáforo (estilo clusters.py)
# Asegúrate que el orden en df_perfiles_texto coincida: 0=Exitoso, 1=Participativo, 2=En Riesgo
SEMAPHORE_PROFILE_MAP = {
    # Cluster 0 = Rojo ("En Riesgo")
    0: {
        "perfil": df_perfiles_texto.iloc[0]['perfil'],
        "descripcion": df_perfiles_texto.iloc[0]['descripcion'],
        "icon": "bi bi-exclamation-triangle-fill", # Ícono solicitado para Rojo
        "color": "#dc3545" # Rojo
    },
    # Cluster 1 = Amarillo ("Participativo")
    1: {
        "perfil": df_perfiles_texto.iloc[2]['perfil'],
        "descripcion": df_perfiles_texto.iloc[2]['descripcion'],
        "icon": "bi bi-people-fill", # Ícono solicitado para Amarillo
        "color": "#ffc107" # Amarillo
    },
    # Cluster 2 = Verde ("Exitoso")
    2: {
        "perfil": df_perfiles_texto.iloc[1]['perfil'],
        "descripcion": df_perfiles_texto.iloc[1]['descripcion'],
        "icon": "bi bi-trophy-fill", # Ícono solicitado para Verde
        "color": "#28a745" # Verde
    }
}
# Orden de visualización de las tarjetas: Rojo(0), Amarillo(1), Verde(2)
DISPLAY_ORDER = [0, 1, 2]
# Mapeo de cluster a color (solo para la tabla)
CLUSTER_COLORS_TABLE = {0: "#dc3545", 1: "#ffc107", 2: "#28a745"}

# Columna 'priority' para ordenar la tabla (Rojo -> Amarillo -> Verde)
est_clust_1['priority'] = est_clust_1['cluster'].map({0: 0, 1: 1, 2: 2})
STUDENTS_PER_PAGE = 5

# --- 3. Funciones Auxiliares ---
def create_profile_card(title, count, icon, color, card_id):
    """Crea una tarjeta de perfil que incluye el número de estudiantes."""
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Div(html.I(className=f"{icon} fs-2", style={'color': color})),
                html.Div([
                    html.H5(title, className="card-title mb-0 fw-bold"),
                    html.P(f"{count} Estudiantes", className="mb-0 text-secondary")
                ], className="ms-3")
            ], className="d-flex align-items-center")
        ]),
        id=card_id,
        className="shadow-sm border-0 h-100"
    )

def create_summary_card(title, value_id, icon):
    """Crea una tarjeta de resumen pequeña para el total de estudiantes."""
    return dbc.Card(dbc.CardBody([
        html.Div([
            html.Div(html.I(className=f"{icon} fs-3")),
            html.Div([
                html.P(title, className="mb-0 text-secondary small"),
                html.H5(id=value_id, children="0", className="mb-0 fw-bold") # Valor inicial
            ], className="ms-3")
        ], className="d-flex align-items-center")
    ]), className="shadow-sm border-0")

def create_html_table(data, start_idx=0):
    """Crea la tabla de estudiantes, numerando las filas correctamente."""
    table_header = [html.Thead(html.Tr([
        html.Th("#"), html.Th("Usuario"), html.Th("Nota"),
        html.Th("Tiempo Ent."), html.Th("Ing. Foros"),
        html.Th("Sit. Laboral"), html.Th("Rel. Amigos"), html.Th("Perfil")
        ]))]
    table_rows = []
    for i, (_, row) in enumerate(data.iterrows(), start=start_idx + 1):
        color = CLUSTER_COLORS_TABLE.get(row['cluster'], "#808080")
        username = row.get('username', 'N/A')
        grade = row.get('grade', 0)
        situacion = row.get('situacion_laboral', 'N/A')
        amigos = row.get('relacion_amigos', 'N/A')
        tiempo_entrega = row.get('mean_tiempo_entrega_act', 0)
        tiempo_entrega_str = f"{tiempo_entrega:.2f}" if pd.notna(tiempo_entrega) else "0.00"
        ingresos_foro = row.get('mean_ingresos_foro', 0)
        ingresos_foro_str = f"{ingresos_foro:.0f}" if pd.notna(ingresos_foro) and ingresos_foro == int(ingresos_foro) else f"{ingresos_foro:.2f}" if pd.notna(ingresos_foro) else "0.00"

        table_rows.append(html.Tr([
            html.Td(i, className="align-middle fw-bold"),
            html.Td(username, className="align-middle"),
            html.Td(f"{grade:.2f}", className="align-middle"),
            html.Td(tiempo_entrega_str, className="align-middle"),
            html.Td(ingresos_foro_str, className="align-middle"),
            html.Td(situacion, className="align-middle"),
            html.Td(amigos, className="align-middle"),
            html.Td(html.Div(style={'height': '25px', 'width': '25px', 'borderRadius': '50%', 'backgroundColor': color, 'margin': 'auto'}), className="align-middle")
        ]))
    table_body = [html.Tbody(table_rows)]
    return dbc.Table(table_header + table_body, bordered=True, hover=True, responsive=True, striped=True, className="mt-3 text-center shadow-sm")

# --- 4. Layout de la Página ---
layout = dbc.Container([
    html.H2("📊 Perfiles de Estudiantes", className="text-center my-4 fw-bold"),
    dbc.Row([
        dbc.Col([
            html.H5("Filtro por Curso", className="fw-bold"),
            dcc.Dropdown(id='curso-dropdown-semaforo', options=opciones_curso, value='ALL', clearable=False)
        ], md=6),
        dbc.Col(create_summary_card("Total Estudiantes", "total-students-card-semaforo", "bi bi-people-fill"), md=3)
    ], align="center", justify="center", className="mb-4"),
    dbc.Row([dbc.Col(dcc.Graph(id='semester-bar-chart-semaforo'), md=10)], justify="center", className="mb-4"),

    # Fila 3: Tarjetas de perfiles (se llenará dinámicamente)
    dbc.Row(id="kpi-container-semaforo", className="mb-4 g-3"),

    # Fila 4: Tabla y paginación
    html.Div(id="table-container-semaforo"),
    html.Div(
        dbc.Pagination(id='pagination-component-semaforo', active_page=1, max_value=1, style={'display': 'none'}),
        className="d-flex justify-content-center mt-4"
    )
], fluid=True)


# --- 5. Callback Principal ---
@dash.callback(
    Output('total-students-card-semaforo', 'children'),
    Output('semester-bar-chart-semaforo', 'figure'),
    Output('kpi-container-semaforo', 'children'), # Salida para las tarjetas de perfil
    Output('table-container-semaforo', 'children'),
    Output('pagination-component-semaforo', 'max_value'),
    Output('pagination-component-semaforo', 'active_page'),
    Output('pagination-component-semaforo', 'style'),
    Input('curso-dropdown-semaforo', 'value'),
    Input('pagination-component-semaforo', 'active_page')
)
def update_semaforo_dashboard(curso, active_page):
    triggered_id = ctx.triggered_id
    current_page = 1
    if triggered_id == 'pagination-component-semaforo' and active_page is not None:
        current_page = active_page

    # 1. Filtrar DataFrame
    df_filtrado = est_clust_1.copy()
    if curso != 'ALL':
        if 'course' in df_filtrado.columns:
             try:
                 curso_id = int(curso)
                 df_filtrado = df_filtrado[df_filtrado['course'].notna() & (df_filtrado['course'] == curso_id)]
             except ValueError: df_filtrado = pd.DataFrame() # Vaciar si el filtro es inválido
        else: df_filtrado = pd.DataFrame() # Vaciar si no se puede filtrar

    # 2. Calcular total de estudiantes
    total_estudiantes = len(df_filtrado)

    # 3. Crear gráfico de semestres
    fig_semestres = go.Figure().update_layout(title="Distribución por Semestre", title_x=0.5, height=350)
    if not df_filtrado.empty and 'semestre' in df_filtrado.columns:
        df_sem_counts = df_filtrado.dropna(subset=['semestre'])
        orden_semestres = ['primero', 'segundo', 'tercero', 'cuarto', 'quinto', 'sexto', 'séptimo', 'octavo', 'noveno', 'décimo']
        semestre_counts = df_sem_counts['semestre'].value_counts().reindex(orden_semestres).dropna()
        if not semestre_counts.empty:
            fig_semestres = px.bar(
                semestre_counts, x=semestre_counts.index, y=semestre_counts.values,
                labels={'index': 'Semestre', 'value': 'Núm. Estudiantes'}, text=semestre_counts.values,
                color=semestre_counts.index, color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_semestres.update_layout(height=300, title_x=0.5, showlegend=False, margin=dict(t=50, b=20, l=20, r=20), title="Distribución de Estudiantes por Semestre")
            fig_semestres.update_traces(textposition='outside', marker_line_color='rgb(8,48,107)', marker_line_width=1.5, opacity=0.8)
        else:
             fig_semestres.add_annotation(text="No hay datos de semestre para esta selección", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False)

    # 4. Crear las tarjetas de perfiles del semáforo dinámicamente
    counts_semaforo = df_filtrado['cluster'].value_counts()
    profile_cards_with_tooltips = []
    for cluster_label in DISPLAY_ORDER: # Usa el orden [0, 1, 2] -> Rojo, Amarillo, Verde
        profile = SEMAPHORE_PROFILE_MAP.get(cluster_label, {})
        card_id = f"semaforo-card-{cluster_label}"
        student_count = counts_semaforo.get(cluster_label, 0)

        card = create_profile_card(
            title=profile.get('perfil', f'Cluster {cluster_label}'),
            count=student_count,
            icon=profile.get('icon', 'bi-question-circle'),
            color=profile.get('color', '#6c757d'),
            card_id=card_id
        )
        tooltip = dbc.Tooltip(
            profile.get('descripcion', 'Descripción no disponible.'),
            target=card_id,
            placement="bottom"
        )
        profile_cards_with_tooltips.append(dbc.Col([card, tooltip], md=4))

    kpi_cards_row = dbc.Row(profile_cards_with_tooltips, className="mb-4 g-3")

    # 5. Paginación y tabla
    df_filtrado = df_filtrado.sort_values(by='priority').reset_index(drop=True)
    total_pages = math.ceil(total_estudiantes / STUDENTS_PER_PAGE) if total_estudiantes > 0 else 1
    current_page = min(current_page, total_pages)
    start_idx = (current_page - 1) * STUDENTS_PER_PAGE
    end_idx = start_idx + STUDENTS_PER_PAGE
    df_paginado = df_filtrado.iloc[start_idx:end_idx]

    tabla = create_html_table(df_paginado, start_idx=start_idx) if not df_paginado.empty else html.Div("No hay estudiantes para mostrar.", className="text-center text-muted mt-4")
    pagination_style = {'display': 'flex'} if total_pages > 1 else {'display': 'none'}

    # 7. Devolver resultados
    return total_estudiantes, fig_semestres, kpi_cards_row, tabla, total_pages, current_page, pagination_style