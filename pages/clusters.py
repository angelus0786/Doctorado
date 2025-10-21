import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd

# Importar las funciones necesarias desde el gestor de datos
from data_manager import get_advanced_clustered_data, db_connect

# Registrar la página en la aplicación
dash.register_page(__name__, path='/clusters', name='Clusters de Comportamiento')

# --- 1. Carga de Datos y Preparación ---
# Se carga el DataFrame principal con los clústeres ya asignados
labeledStud = get_advanced_clustered_data()
# Se calcula el total de estudiantes para el contador principal
total_students = labeledStud['userna'].nunique()
# Se cuentan los estudiantes por cada clúster
cluster_counts = labeledStud['labels'].value_counts()

# Se cargan los perfiles y descripciones desde la base de datos
try:
    conn = db_connect()
    df_perfiles_texto = pd.read_sql_query("SELECT perfil, descripcion FROM perfiles_moodle", conn)
    conn.close()
except Exception as e:
    print(f"Advertencia: No se pudo cargar la tabla 'perfiles_moodle'. {e}")
    df_perfiles_texto = pd.DataFrame({
        'perfil': ['Perfil 1', 'Perfil 2', 'Perfil 3'],
        'descripcion': ['Descripción no disponible.', 'Descripción no disponible.', 'Descripción no disponible.']
    })

# --- 2. Definición de Perfiles y Orden Visual ---
# Se mapean los labels de los clústeres a sus perfiles y propiedades visuales
# Esto nos permite controlar el orden y la apariencia de cada tarjeta.
PROFILE_MAP = {
    # Clúster 0 = Perfil "En Riesgo"
    0: {
        "perfil": df_perfiles_texto.iloc[0]['perfil'],
        "descripcion": df_perfiles_texto.iloc[0]['descripcion'],
        "icon": "bi bi-exclamation-triangle-fill",
        "color": "#dc3545" # Rojo
    },
    # Clúster 2 = Perfil "Participativo"
    1: {
        "perfil": df_perfiles_texto.iloc[2]['perfil'],
        "descripcion": df_perfiles_texto.iloc[2]['descripcion'],
        "icon": "bi bi-people-fill",
        "color": "#ffc107" # Amarillo
    },
    # Clúster 1 = Perfil "Exitoso"
    2: {
        "perfil": df_perfiles_texto.iloc[1]['perfil'],
        "descripcion": df_perfiles_texto.iloc[1]['descripcion'],
        "icon": "bi bi-trophy-fill",
        "color": "#28a745" # Verde
    }
}
# Se define el orden en el que se mostrarán las tarjetas: Rojo (0), Amarillo (2), Verde (1)
DISPLAY_ORDER = [0, 1, 2]

# --- 3. Funciones Auxiliares ---
def create_profile_card(title, count, icon, color, card_id):
    """Crea una tarjeta de perfil que ahora incluye el número de estudiantes."""
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Div(html.I(className=f"{icon} fs-2", style={'color': color})),
                html.Div([
                    html.H5(title, className="card-title mb-0 fw-bold"),
                    # Se añade el contador de estudiantes
                    html.P(f"{count} Estudiantes", className="mb-0 text-secondary")
                ], className="ms-3")
            ], className="d-flex align-items-center")
        ]),
        id=card_id,
        className="shadow-sm border-0 h-100"
    )

# --- 4. Construcción del Layout ---
# Se crean las tarjetas y sus tooltips en el orden especificado
profile_cards_with_tooltips = []
for cluster_label in DISPLAY_ORDER:
    profile = PROFILE_MAP[cluster_label]
    card_id = f"profile-card-{cluster_label}"
    # Se obtiene el conteo para el clúster actual
    student_count = cluster_counts.get(cluster_label, 0)
    
    card = create_profile_card(
        title=profile['perfil'],
        count=student_count,
        icon=profile['icon'],
        color=profile['color'],
        card_id=card_id
    )
    tooltip = dbc.Tooltip(
        profile['descripcion'],
        target=card_id,
        placement="bottom"
    )
    profile_cards_with_tooltips.append(dbc.Col([card, tooltip], md=4))

# Definir variables para el dropdown del gráfico
categorical_vars = ['situacion_laboral', 'relacion_amigos']
numerical_vars = ['mean_grade_assignment', 'mean_ingresos_foro']
all_vars = categorical_vars + numerical_vars

# Layout final de la página
layout = dbc.Container([
    html.H2("Análisis de Clústeres", className="my-4 text-center"),

    # Fila 1: Filtro y Contador de Estudiantes
    dbc.Row([
        dbc.Col([
            html.Label("Selecciona una variable para visualizar:", className="fw-bold"),
            dcc.Dropdown(
                id='variable-dropdown-cluster',
                options=[{'label': var.replace("_", " ").title(), 'value': var} for var in all_vars],
                value='situacion_laboral',
                clearable=False
            )
        ], md=8, lg=6),
        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.Div([
                    html.Div(html.I(className="bi bi-people-fill fs-3")),
                    html.Div([
                        html.P("Total Estudiantes en Clúster", className="mb-0 text-secondary small"),
                        html.H5(f"{total_students}", className="mb-0 fw-bold")
                    ], className="ms-3")
                ], className="d-flex align-items-center")
            ]), className="shadow-sm border-0"),
            md=4, lg=3
        )
    ], justify="center", align="center", className="mb-4"),

    # Fila 3: Gráfico Principal
    dcc.Graph(id='graph-cluster'),
    
    # Fila titulo perfiles
    dbc.Row([
        dbc.Col(html.H4("Perfiles de Estudiantes", className="text-center my-2 fw-bold"), width=12)
    ]),
    
    # Fila 2: Tarjetas de Perfil con Tooltips (ahora ordenadas)
    dbc.Row(profile_cards_with_tooltips, className="mb-4 g-3")
], fluid=True)


# --- 5. Callback para el Gráfico Principal ---
# Este callback no necesita cambios.
@dash.callback(
    Output('graph-cluster', 'figure'),
    Input('variable-dropdown-cluster', 'value')
)
def update_cluster_graph(variable):
    # Lógica para mostrar gráfico de barras para variables categóricas
    if variable in categorical_vars:
        count_data = labeledStud.groupby(['labels', variable]).size().reset_index(name='count')
        fig = px.bar(
            count_data, x='labels', y='count', color=variable,
            barmode='group', labels={'labels': 'Clúster', 'count': 'Cantidad de Estudiantes'},
            title=f'Distribución de {variable.replace("_", " ").title()} por Clúster'
        )
    # Lógica para mostrar box plot para variables numéricas
    else:
        fig = px.box(
            labeledStud, x='labels', y=variable, color='labels',
            labels={'labels': 'Clúster', variable: variable.replace("_", " ").title()},
            title=f'Distribución de {variable.replace("_", " ").title()} por Clúster'
        )
        fig.update_layout(showlegend=False)
    
    fig.update_layout(title_x=0.5, height=350) # Centrar el título del gráfico
    return fig