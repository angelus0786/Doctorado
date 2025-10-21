import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd

# Importar la función centralizada desde nuestro gestor de datos
from data_manager import get_processed_student_data

dash.register_page(__name__, path='/analisisxestudiante', name='Miradas')

# --- Carga de Datos Centralizada ---
# ¡Todo el código de carga y limpieza se reemplaza con esta línea!
# Renombramos 'username' a 'matricula' para que coincida con los IDs del layout original.
est_clust1 = get_processed_student_data().rename(columns={'username': 'matricula'})

# --- Layout de la Página ---
# Este es el bloque de código que faltaba.
layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("Análisis Individual de Estudiantes",
                        className='text-center text-primary mb-4'), width=12)
    ]),
    dbc.Row([
        dbc.Col([
            dbc.Label("Ingrese Matrícula del Estudiante:"),
            dbc.Input(id='input-matricula', type='text', placeholder='Ej. 22050003', debounce=True)
        ], width=4)
    ], className='mb-4'),
    dbc.Row(id='kpi-container', className="mb-4 g-3"),

    dbc.Row([
        dbc.Col(dcc.Graph(id='grafico-edad-estado'), width=6),
        dbc.Col(dcc.Graph(id='grafico-grado-pareja'), width=6),
    ], className='mb-4'),

    dbc.Row([
        dbc.Col(dcc.Graph(id='grafico-laboral-pareja'), width=6),
        dbc.Col(dcc.Graph(id='grafico-amigos-modalidad'), width=6),
    ])
], fluid=True)

# --- Callback de la Página ---
# Este es el callback que interactúa con el layout.
@dash.callback(
    Output('grafico-edad-estado', 'figure'),
    Output('grafico-grado-pareja', 'figure'),
    Output('grafico-laboral-pareja', 'figure'),
    Output('grafico-amigos-modalidad', 'figure'),
    Output('kpi-container', 'children'),
    Input('input-matricula', 'value')
)
def actualizar_dashboard(matricula):
    # Si la matrícula está vacía, mostrar los gráficos con todos los datos
    if not matricula:
        fig1 = px.bar(est_clust1.groupby(['edad', 'estado_civil'])['matricula'].count().reset_index(name='Total'),
                      x='edad', y='Total', color='estado_civil', title='Edad vs Estado Civil (Global)')

        fig2 = px.bar(est_clust1.groupby(['grado_padre', 'situacion_laboral'])['matricula'].count().reset_index(name='Total'),
                      x='grado_padre', y='Total', color='situacion_laboral', title='Grado Padre vs Situación Laboral (Global)')

        fig3 = px.bar(est_clust1.groupby(['situacion_laboral', 'estado_civil'])['matricula'].count().reset_index(name='Total'),
                      x='situacion_laboral', y='Total', color='estado_civil', title='Situación Laboral vs Estado Civil (Global)')
        
        fig4 = px.bar(est_clust1.groupby(['relacion_amigos', 'modalidad'])['matricula'].count().reset_index(name='Total'),
                      x='relacion_amigos', y='Total', color='modalidad', title='Relación Amigos vs Modalidad (Global)')

        kpi_alerta = dbc.Alert("Mostrando datos globales. Ingrese una matrícula para ver detalles.", color="info")
        return fig1, fig2, fig3, fig4, kpi_alerta

    # Validación si la matrícula existe en el DataFrame
    if 'matricula' not in est_clust1.columns or not est_clust1['matricula'].astype(str).isin([str(matricula)]).any():
        mensaje_error = dbc.Alert("⚠️ Matrícula no encontrada.", color="danger")
        placeholder = go.Figure().update_layout(title_text="Sin datos")
        return placeholder, placeholder, placeholder, placeholder, mensaje_error

    # Filtro por matrícula
    estudiante = est_clust1[est_clust1['matricula'].astype(str) == str(matricula)].iloc[0]
    
    # Crear gráficas personalizadas
    fig1 = px.bar(est_clust1.groupby(['edad', 'estado_civil'])['matricula'].count().reset_index(name='Cantidad'),
                  x='edad', y='Cantidad', color='estado_civil', title="Edad vs Estado Civil")
    fig1.add_vline(x=estudiante['edad'], line_dash="dot", line_color="red", annotation_text="Estudiante")

    fig2 = px.bar(est_clust1.groupby(['grado_padre', 'situacion_laboral'])['matricula'].count().reset_index(name='Cantidad'),
                  x='grado_padre', y='Cantidad', color='situacion_laboral', title="Grado del Padre vs Situación Laboral")
    fig2.add_vline(x=estudiante['grado_padre'], line_dash="dot", line_color="red", annotation_text="Estudiante")

    fig3 = px.bar(est_clust1.groupby(['situacion_laboral', 'estado_civil'])['matricula'].count().reset_index(name='Cantidad'),
                  x='situacion_laboral', y='Cantidad', color='estado_civil', title="Situación Laboral vs Estado Civil")
    fig3.add_vline(x=estudiante['situacion_laboral'], line_dash="dot", line_color="red", annotation_text="Estudiante")

    fig4 = px.bar(est_clust1.groupby(['relacion_amigos', 'modalidad'])['matricula'].count().reset_index(name='Cantidad'),
                  x='relacion_amigos', y='Cantidad', color='modalidad', title="Relación con Amigos vs Modalidad")
    fig4.add_vline(x=estudiante['relacion_amigos'], line_dash="dot", line_color="red", annotation_text="Estudiante")
    
    # KPI Cards
    kpi_cards = dbc.Row([
        dbc.Col(dbc.Card([dbc.CardBody([html.H5("Calificación", className="card-title"), html.P(f"{float(estudiante['grade']):.2f}", className="card-text")])], color="info", inverse=True), width=2),
        dbc.Col(dbc.Card([dbc.CardBody([html.H5("Edad", className="card-title"), html.P(estudiante['edad'], className="card-text")])], color="primary", inverse=True), width=2),
        dbc.Col(dbc.Card([dbc.CardBody([html.H5("Estado Civil", className="card-title"), html.P(estudiante['estado_civil'], className="card-text")])], color="secondary", inverse=True), width=2),
        dbc.Col(dbc.Card([dbc.CardBody([html.H5("Situación Laboral", className="card-title"), html.P(estudiante['situacion_laboral'], className="card-text")])], color="dark", inverse=True), width=2),
        dbc.Col(dbc.Card([dbc.CardBody([html.H5("Modalidad", className="card-title"), html.P(estudiante['modalidad'], className="card-text")])], color="success", inverse=True), width=2),
        dbc.Col(dbc.Card([dbc.CardBody([html.H5("Relación Amigos", className="card-title"), html.P(estudiante['relacion_amigos'], className="card-text")])], color="warning", inverse=True), width=2),
    ])

    return fig1, fig2, fig3, fig4, kpi_cards