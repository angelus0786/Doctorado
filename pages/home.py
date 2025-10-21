import dash
from dash import Dash, html, dcc,Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.graph_objects as go
import sqlite3
import os

dash.register_page(__name__, path='/')

# --- Lógica de Datos Optimizada ---
# Conectar a la base de datos centralizada
# Se asume que este archivo está en /pages, por lo que subimos un nivel para encontrar la BD
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'dashboard_data.db')

try:
    conn = sqlite3.connect(DB_PATH)
    # Cargar datos necesarios para esta página
    df = pd.read_sql_query("SELECT userId, course, item, value FROM survey_01", conn)
finally:
    conn.close()

# Homologar 'item' como en el script original para mantener la consistencia
df['item'] = df['item'].replace([81,82,83,84,85,86,87,88,89,90,91],[59,60,61,62,63,64,65,66,67,68,69])
df['item'] = df['item'].replace([48,49,50,51,52,53,54,55,56,57,58],[59,60,61,62,63,64,65,66,67,68,69])

# --- 2. Mapeos y Opciones para Filtros ---
# NUEVO: Mapeo de cursos para mostrar nombres en lugar de IDs
cursos_mapa = {
    132: 'Fundamentos de Investigación',
    75: 'Tecnologia e Interfaces de Computadoras',
    118: 'Sistemas Eléctricos'
}

#Crear opciones para el dropdown, incluyendo la opción "TODOS"
opciones_cursos = [{'label': nombre, 'value': id_curso} for id_curso, nombre in cursos_mapa.items()]
opciones_cursos.insert(0, {'label': 'TODOS LOS CURSOS', 'value': 'ALL'})

# --- 3. Cálculos Iniciales (Estado por Defecto) ---
# Los cálculos iniciales se basan en el DataFrame completo (todos los cursos)
df_pivote_inicial = df.pivot_table(index='userId', columns='item', values='value')
total_estudiantes_inicial = df['userId'].nunique()
total_cursos_inicial = df['course'].nunique()
total_semestres_inicial = df_pivote_inicial[60].nunique() if 60 in df_pivote_inicial else 0
modalidad_counts_inicial = df_pivote_inicial[62].value_counts() if 62 in df_pivote_inicial else pd.Series()
modalidad_1_inicial = modalidad_counts_inicial.get(1.0, 0)
modalidad_2_inicial = modalidad_counts_inicial.get(2.0, 0)
genero_counts_inicial = df_pivote_inicial[61].value_counts().sort_index() if 61 in df_pivote_inicial else pd.Series()
total_hombres_inicial = genero_counts_inicial.get(1.0, 0)
total_mujeres_inicial = genero_counts_inicial.get(2.0, 0)


# --- 4. Definición de Componentes Visuales ---

# Función para crear medidores de género dinámicamente
def crear_gauge_genero(valor_genero, total_estudiantes, color_principal, titulo):
    """
    Crea un indicador de KPI de género con un estilo moderno y texto de alto contraste.
    """
    # Calcula el porcentaje, asegurando no dividir por cero
    porcentaje = (valor_genero / total_estudiantes) * 100 if total_estudiantes > 0 else 0

    fig = go.Figure()

    # Añade la barra de fondo (el 100%) 
    fig.add_trace(go.Indicator(
        mode='gauge',
        value=100,
        domain={'x': [0, 1], 'y': [0, 1]},
        gauge={
            'shape': 'bullet',
            'axis': {'range': [None, 100], 'visible': False},
            'bar': {'color': "#dfe6e9", 'thickness': 0.8},
        }
    ))

    # Añade la barra principal que muestra el porcentaje 
    fig.add_trace(go.Indicator(
        mode='gauge',
        value=porcentaje,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={
            'text': f"<span style='font-size:1.2em;color:white;'><b>{titulo}</b></span><br><span style='font-size:0.8em;color:white;'>{valor_genero} de {total_estudiantes} estudiantes</span>",
            'font': {'size': 20}
        },
        gauge={
            'shape': 'bullet',
            'axis': {'range': [None, 100], 'visible': False},
            'bar': {'color': color_principal, 'thickness': 0.8},
        }
    ))

 
    # Añade el número del porcentaje con un fondo para mejorar el contraste
    fig.add_annotation(
        x=0.5, y=0.45,
        text=f"<b>{porcentaje:.1f}%</b>",
        showarrow=False,
        font=dict(
            size=38,  # Ligeramente más pequeño para el fondo
            color="white"
        ),
        align="center",
        # --- Estas líneas crean la placa de fondo ---
        bgcolor="rgba(0, 0, 0, 0.35)",  # Fondo negro semi-transparente
        borderpad=6,                     # Espacio entre el texto y el borde
        borderwidth=0,                   # Sin borde
    )
    # --------------------------------

    fig.update_layout(
        height=200,
        margin=dict(l=10, r=10, t=50, b=20),
        paper_bgcolor="rgba(0,0,0,0)", # Fondo transparente
        font={'color': 'white'}
    )

    return fig

# Creación de tarjetas KPI (ACTUALIZADO con IDs para el callback)
card_estudiante = dbc.Card([
    dbc.CardHeader("Indicador Estudiantes", className="card-header text-center fw-bold"),
    dbc.CardBody([
        html.H5("Número de Estudiantes", className="card-title text-center"),
        html.P(f'{total_estudiantes_inicial}', id='kpi-estudiantes-valor', className="card-text text-center display-3 fw-bold", style={'font-size': '2rem'}),
    ]),
], className="card text-bg-success mb-3", style={'maxWidth': '18rem'})

card_curso = dbc.Card([
    dbc.CardHeader("Indicador Cursos", className="card-header text-center fw-bold"),
    dbc.CardBody([
        html.H5("Total Cursos", className="card-title text-center"),
        html.P(f'{total_cursos_inicial}', id='kpi-cursos-valor', className="card-text text-center display-3 fw-bold", style={'font-size': '2rem'}),
    ]),
], className="card text-bg-danger mb-3", style={'maxWidth': '18rem'})

card_semestre = dbc.Card([
    dbc.CardHeader("Indicador Semestres", className="card-header text-center fw-bold"),
    dbc.CardBody([
        html.H5("Total Semestres", className="card-title text-center"),
        html.P(f'{total_semestres_inicial}', id='kpi-semestres-valor', className="card-text text-center display-3 fw-bold", style={'font-size': '2rem'}),
    ]),
], className="card text-bg-warning mb-3", style={'maxWidth': '18rem'})

card_modalidad = dbc.Card([
    dbc.CardHeader("Indicador Modalidad", className="card-header text-center fw-bold"),
    dbc.CardBody([
        html.H5("Escolarizado / Sabatino", className="card-title text-center"),
        html.P(f'{modalidad_1_inicial} / {modalidad_2_inicial}', id='kpi-modalidad-valor', className="card-text text-center display-3 fw-bold", style={'font-size': '2rem'}),
    ]),
], className="card text-bg-info mb-3", style={'maxWidth': '18rem'})

# --- 5. Layout Final de la Página ---
layout = dbc.Container([
    # Cabecera (sin cambios)
    dbc.Row([
        dbc.Col(html.Div([
           html.Div([
                html.H1("Analíticas de Estudiantes", style={'fontSize': '30px', 'fontWeight': 'bold', 'margin': '0'}),
                html.H1("Instituto Tecnológico Superior de Perote (ITS Perote)", style={'fontSize': '20px', 'fontWeight': 'bold', 'margin': '0'}),
            ], style={'display': 'flex', 'flexDirection': 'column', 'justifyContent': 'center'})
        ], className="d-flex align-items-center justify-content-center", style={'width': '100%', 'padding': '10px 0'}), width=12)
    ], justify="center", className="my-1"),
    html.Hr(),

    # Tarjetas KPI (sin cambios)
    dbc.Row([
        dbc.Col(card_estudiante, width=3),
        dbc.Col(card_curso, width=3),
        dbc.Col(card_semestre, width=3),
        dbc.Col(card_modalidad, width=3),
    ]),
    
    # NUEVO: Fila con el Dropdown para filtrar por curso
    dbc.Row([
        dbc.Col([
            html.Label("Filtro por Curso:", style={'fontWeight': 'bold', 'marginBottom': '5px'}),
            dcc.Dropdown(id='filtro-curso', options=opciones_cursos, value='ALL', clearable=False)
        ], width=12, lg=6)
    ], justify="center", className="my-4"),

    # Indicadores de Género (sin cambios en el layout)
    dbc.Row([
        dbc.Col(html.H3("Indicadores de Género",
                         className="text-center my-1"), width=12)
    ]),
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H4("KPI Mujeres", className="card-title"),
            dcc.Graph(id='graph_mujeres') # Se carga vacío, el callback lo llena
        ]), className="mb-4 text-center", style={"background-color": "#FF7F50", "color": "white"}), width=6),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H4("KPI Hombres", className="card-title"),
            dcc.Graph(id='graph_hombres') # Se carga vacío, el callback lo llena
        ]), className="mb-4 text-center", style={"background-color": "#1E90FF", "color": "white"}), width=6),
    ])
], fluid=True)


# --- 6. Callback para Actualización Dinámica ---
@dash.callback(
    # Salidas para los valores de las tarjetas KPI
    Output('kpi-estudiantes-valor', 'children'),
    Output('kpi-cursos-valor', 'children'),
    Output('kpi-semestres-valor', 'children'),
    Output('kpi-modalidad-valor', 'children'),
    # Salidas para las figuras de los medidores
    Output('graph_mujeres', 'figure'),
    Output('graph_hombres', 'figure'),
    # Entrada desde el dropdown
    Input('filtro-curso', 'value')
)
def actualizar_dashboard_por_curso(curso_seleccionado):
    # 1. Filtrar el DataFrame principal según la selección del dropdown
    if curso_seleccionado == 'ALL':
        df_filtrado = df
    else:
        df_filtrado = df[df['course'] == curso_seleccionado]

    # 2. Pivotear la tabla filtrada para facilitar el cálculo de datos demográficos
    if not df_filtrado.empty:
        df_pivote_filtrado = df_filtrado.pivot_table(index='userId', columns='item', values='value')
    else:
        # Si el filtro no devuelve resultados, crear un DataFrame vacío para evitar errores
        df_pivote_filtrado = pd.DataFrame(columns=[60, 61, 62])

    # 3. Recalcular todos los KPIs basados en los datos filtrados
    kpi_estudiantes = df_filtrado['userId'].nunique()
    kpi_cursos = df_filtrado['course'].nunique()
    kpi_semestres = df_pivote_filtrado[60].nunique() if 60 in df_pivote_filtrado and not df_pivote_filtrado.empty else 0
    
    modalidad_counts = df_pivote_filtrado[62].value_counts() if 62 in df_pivote_filtrado else pd.Series()
    modalidad_1 = modalidad_counts.get(1.0, 0)
    modalidad_2 = modalidad_counts.get(2.0, 0)
    kpi_modalidad_str = f'{int(modalidad_1)} / {int(modalidad_2)}'

    genero_counts = df_pivote_filtrado[61].value_counts() if 61 in df_pivote_filtrado else pd.Series()
    hombres_filtrados = genero_counts.get(1.0, 0)
    mujeres_filtradas = genero_counts.get(2.0, 0)

    # 4. Crear las nuevas figuras para los medidores de género
 #   gauge_mujeres_actualizado = crear_gauge_genero(mujeres_filtradas, kpi_estudiantes, "#FF7F50")
  #  gauge_hombres_actualizado = crear_gauge_genero(hombres_filtrados, kpi_estudiantes, "#1E90FF")
# 4. Crear las nuevas figuras para los medidores de género (LÍNEAS CORREGIDAS)
    gauge_mujeres_actualizado = crear_gauge_genero(mujeres_filtradas, kpi_estudiantes, "#FF7F50", "Mujeres")
    gauge_hombres_actualizado = crear_gauge_genero(hombres_filtrados, kpi_estudiantes, "#1E90FF", "Hombres")

    # 5. Devolver todos los valores actualizados para que el dashboard se redibuje
    return (kpi_estudiantes, kpi_cursos, kpi_semestres, kpi_modalidad_str, 
            gauge_mujeres_actualizado, gauge_hombres_actualizado)

