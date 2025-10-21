import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd
import plotly.graph_objects as go
import warnings

# Importar la función centralizada desde nuestro gestor de datos
from data_manager import get_processed_student_data

warnings.filterwarnings('ignore')

# Registrar la página
dash.register_page(__name__, path='/vistaxestudiante', name='Mirada')

# --- 1. Carga de Datos y Preparación ---
categorical_df = get_processed_student_data()
categorical_df = categorical_df.astype(str)

# Lógica para ordenar el dropdown de semestres
orden_semestres = ['primero', 'segundo', 'tercero', 'cuarto', 'quinto', 'sexto', 'séptimo', 'octavo', 'noveno', 'décimo']
semestres_disponibles = categorical_df['semestre'].dropna().unique()
try:
    semestres_ordenados = sorted(semestres_disponibles, key=lambda s: orden_semestres.index(s))
except ValueError:
    semestres_ordenados = sorted(semestres_disponibles)

opciones_semestre = [{'label': i.capitalize(), 'value': i} for i in semestres_ordenados]
opciones_semestre.insert(0, {'label': 'Todos los Semestres', 'value': 'ALL'})


# --- 2. Funciones Auxiliares ---
def generar_graficos_vacios(mensaje):
    """Genera figuras vacías y un mensaje de alerta."""
    fig_empty = go.Figure().update_layout(title_text=mensaje)
    alerta = dbc.Alert(mensaje, color="danger", dismissable=True, className="w-100 text-center")
    return fig_empty, fig_empty, fig_empty, fig_empty, alerta

def create_summary_card(title, value_id, icon):
    """Crea una tarjeta de resumen pequeña."""
    return dbc.Card(dbc.CardBody([
        html.Div([
            html.Div(html.I(className=f"{icon} fs-3")),
            html.Div([
                html.P(title, className="mb-0 text-secondary small"),
                html.H5(id=value_id, className="mb-0 fw-bold")
            ], className="ms-3")
        ], className="d-flex align-items-center")
    ]), className="shadow-sm border-0")

# --- 3. Layout de la Página ---
layout = dbc.Container([
    html.H2("Análisis de Asociaciones entre Variables Categóricas", className="my-4 text-center fw-bold"),
    
    dbc.Row([
        dbc.Col(dcc.Dropdown(id='filtro_genero', options=[{'label': i, 'value': i} for i in sorted(categorical_df['genero'].dropna().unique())], placeholder="Filtrar por género", multi=True, value=[]), md=3),
        dbc.Col(dcc.Dropdown(id='filtro_semestre', options=opciones_semestre, placeholder="Filtrar por semestre", value='ALL'), md=3),
        dbc.Col(dbc.Input(id='filtro_username', type='text', placeholder='Buscar Matrícula...'), md=3),
        dbc.Col(create_summary_card("Estudiantes en Selección", "student-count-card", "bi bi-people-fill"), md=3)
    ], className="mb-4 align-items-end"),

    dbc.Row(id='kpi_row', className="my-4", style={'min-height': '60px'}),

    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("📊 Edad vs Situación Laboral", className="mb-0"), className="bg-success text-white"),
            dbc.CardBody(dcc.Graph(id='grafico_edad_sitlab', config={'displayModeBar': False}))
        ], className="shadow rounded-3 border-0 mb-4"), md=6),
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("👥 Situación Laboral vs Estado Civil", className="mb-0"), className="bg-success text-white"),
            dbc.CardBody(dcc.Graph(id='grafico_sitlab_edocivil', config={'displayModeBar': False}))
        ], className="shadow-sm rounded-3 border-0 mb-4"), md=6),
    ]),
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("🤝 Situación Laboral vs Relación con Amigos", className="mb-0"), className="bg-success text-white"),
            dbc.CardBody(dcc.Graph(id='grafico_sitlab_amigos', config={'displayModeBar': False}))
        ], className="shadow-sm rounded-3 border-0 mb-4"), md=6),
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("🎓 Grado de Estudio: Padre vs Madre", className="mb-0"), className="bg-success text-white"),
            dbc.CardBody(dcc.Graph(id='grafico_padre_madre', config={'displayModeBar': False}))
        ], className="shadow-sm rounded-3 border-0 mb-4"), md=6),
    ])
], fluid=True)


# --- 4. Callback Principal ---
@dash.callback(
    Output('student-count-card', 'children'),
    Output('grafico_edad_sitlab', 'figure'),
    Output('grafico_sitlab_edocivil', 'figure'),
    Output('grafico_sitlab_amigos', 'figure'),
    Output('grafico_padre_madre', 'figure'),
    Output('kpi_row', 'children'),
    Input('filtro_genero', 'value'),
    Input('filtro_semestre', 'value'),
    Input('filtro_username', 'value')
)
def actualizar_graficos(genero, semestre, username):
    # Aplicar filtros al DataFrame
    dff = categorical_df.copy()
    if genero:
        dff = dff[dff['genero'].isin(genero)]
    if semestre and semestre != 'ALL':
        dff = dff[dff['semestre'] == semestre]

    student_count = dff['username'].nunique()

    # Generar los 4 gráficos principales
    fig1 = px.histogram(dff, x="edad", color="situacion_laboral", barmode="stack", title="Edad vs Situación Laboral")
    tabla = pd.crosstab(dff['situacion_laboral'], dff['estado_civil']).reset_index().melt(id_vars='situacion_laboral', var_name='estado_civil', value_name='conteo')
    fig2 = px.density_heatmap(tabla, x='estado_civil', y='situacion_laboral', z='conteo', title="Situación Laboral vs Estado Civil")
    fig3 = px.violin(dff, x="situacion_laboral", y="relacion_amigos", box=True, points="all", title="Situación Laboral vs Relación con Amigos")
    fig4 = px.scatter(dff, x="grado_padre", y="grado_madre", title="Grado de Estudio: Padre vs Madre")

    kpi_content = None

    if username:
        estudiante_df = dff[dff['username'] == username]
        if not estudiante_df.empty:
            estudiante = estudiante_df.iloc[0]
            # Añadir marcadores a los gráficos
            fig1.add_vline(x=estudiante['edad'], line_dash="dash", line_color="black")
            fig2.add_trace(go.Scatter(x=[estudiante['estado_civil']], y=[estudiante['situacion_laboral']], mode='markers+text', marker=dict(color='black', size=10, symbol='x'), text=["Est."], name='Estudiante'))
            fig3.add_trace(go.Scatter(x=[estudiante['situacion_laboral']], y=[estudiante['relacion_amigos']], mode='markers', marker=dict(color='red', size=12, symbol='star'), name='Estudiante'))
            fig4.add_trace(go.Scatter(x=[estudiante['grado_padre']], y=[estudiante['grado_madre']], mode='markers', marker=dict(color='red', size=12, symbol='star'), name='Estudiante'))

            calificacion = round(float(estudiante['grade']), 2) if pd.notna(estudiante['grade']) and estudiante['grade'] != 'nan' else "N/A"
            
            # --- CORRECCIÓN AQUÍ ---
            # El argumento `md=3` se mueve de dbc.Card a dbc.Col
            kpi_cards_estudiante = [
                dbc.Col(dbc.Card([dbc.CardHeader(html.H5("📈 Calificación", className="text-white mb-0"), className="bg-primary"), dbc.CardBody(html.H3(calificacion, className="text-center fw-bold"))]), md=3),
                dbc.Col(dbc.Card([dbc.CardHeader(html.H5("🎂 Edad", className="text-white mb-0"), className="bg-primary"), dbc.CardBody(html.H3(estudiante['edad'], className="text-center fw-bold"))]), md=3),
                dbc.Col(dbc.Card([dbc.CardHeader(html.H5("💍 Estado Civil", className="text-white mb-0"), className="bg-primary"), dbc.CardBody(html.H3(estudiante['estado_civil'], className="text-center fw-bold"))]), md=3),
                dbc.Col(dbc.Card([dbc.CardHeader(html.H5("🤝 Relación con Amigos", className="text-white mb-0"), className="bg-primary"), dbc.CardBody(html.H3(estudiante['relacion_amigos'], className="text-center fw-bold"))]), md=3)
            ]
            kpi_content = dbc.Row(kpi_cards_estudiante)
        else:
            fig1, fig2, fig3, fig4, kpi_content = generar_graficos_vacios("⚠️ Matrícula no encontrada en el filtro actual.")
    else:
        kpi_content = dbc.Alert("✅ Mostrando datos de estudiantes filtrados. Ingrese una matrícula para ver detalles.", color="success", dismissable=True, className="w-100 text-center")

    return student_count, fig1, fig2, fig3, fig4, kpi_content