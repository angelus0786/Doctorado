import dash
from dash import Dash, html, dcc
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output, State
import warnings
warnings.filterwarnings("ignore")
import dash_auth 
import os
import flask
from components import create_header
import time

#Lista de usuarios
Lista_usuarios = [
    ['admin','admin'], #usuario y contraseña
    ['user','007']
]

#Estilos principales
SIDEBAR_STYLE = {
    'position': 'fixed',
    'top': 0,
    'left': 0,
    'bottom': 0,
    'width': '14rem',  # Define un ancho fijo para el sidebar
    'padding': '2rem 1rem',
    'backgroundColor': '#2b2b2b',
    'color': '#cfcfcf',
    # Añade un scroll vertical si el contenido del sidebar es muy largo
    'overflowY': 'auto'
}

CONTENT_STYLE = {
     # El margen izquierdo debe ser igual al ancho del sidebar
    'marginLeft': '14rem',
    'padding': '2rem 1rem'   
}

# Inicialización de la app
app = Dash(__name__,
           use_pages=True,
           external_stylesheets=[dbc.themes.BOOTSTRAP,"https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css"],
           suppress_callback_exceptions=True
           )

app.server.secret_key = 'my-super-secret-key-change-it'
#autenticacion
auth = dash_auth.BasicAuth(app,Lista_usuarios)

# Sidebar como offcanvas para móviles
offcanvas = html.Div([
    dbc.Button("☰ Menú", id="open-offcanvas", n_clicks=0, className="d-md-none mb-3", color="secondary"),
    dbc.Offcanvas(
        [
            html.H2('Dashboard', style={'fontWeight': 'bold'}),
            html.Hr(),
            dbc.Nav(
                [
                    dbc.NavLink("Inicio", href="/", active="exact"),
                    dbc.NavLink("Mirada", href="/vistaxestudiante", active="exact"),
                    dbc.NavLink("Clusters", href="/clusters", active="exact"),
                    dbc.NavLink("Analisis Automatico", href="/semaforoxsem", active="exact"),
                    dbc.NavLink("Analisis Manual", href="/manual", active="exact"),
                    dbc.NavLink("Motivación", href="/comparativa", active="exact"),
                ],
                vertical=True,
                pills=True,
            ),
        ],
        id="offcanvas",
        is_open=False,
        placement="start",
        style={"backgroundColor": "#2b2b2b", "color": "#cfcfcf"}
    )
])

# Sidebar fijo para pantallas medianas y grandes
sidebar = html.Div(
    [
        html.H2("Dashboard", style={'fontWeight': 'bold'}),
        html.Hr(),
        dbc.Nav(
            [
                dbc.NavLink("Inicio", href="/", active="exact"),
                dbc.NavLink("Mirada", href="/vistaxestudiante", active="exact"),
                dbc.NavLink("Clusters", href="/clusters", active="exact"),
                dbc.NavLink("Analisis Automatico", href="/semaforoxsem", active="exact"),
                dbc.NavLink("Analisis Manual", href="/manual", active="exact"),
                dbc.NavLink("Motivación", href="/comparativa", active="exact"),
            ],
            vertical=True,
            pills=True
        ),
    ],
    className="d-none d-md-block",
    style=SIDEBAR_STYLE
)

#contenido principal
content = html.Div([
    dcc.Location(id='url',refresh=False),
    dash.page_container
],style=CONTENT_STYLE)

# NUEVO: Componente del Loader de pantalla completa
loading_overlay = html.Div(
    id='loading-overlay',
    children=[
        # Esta estructura de Divs es lo que el CSS usará para crear la animación
        html.Div(className="dot-pulse-container", children=[
            html.Div(className="dot-pulse"),
            html.Div(className="dot-pulse"),
            html.Div(className="dot-pulse"),
        ])
    ],
    style={'opacity': '1'} # Empieza visible
)

#layout principal
app.layout = html.Div([
    loading_overlay,  # <-- El loader se pone al nivel principal
    
    # Este Div contendrá toda la aplicación y comenzará invisible
    html.Div(id='main-content', children=[
        # El sidebar y el offcanvas van aquí, fuera del contenedor de contenido
        sidebar,
        offcanvas,
        # El área de contenido principal, que recibe el margen izquierdo
        html.Div([
            create_header(),
            html.Hr(),
            dash.page_container
        ], style=CONTENT_STYLE)

    ], style={'opacity': '0'})
])

# --- Callbacks ---

# NUEVO: Callback para ocultar el loader y mostrar el contenido
@app.callback(
    Output('loading-overlay', 'style'),
    Output('main-content', 'style'),
    Input('main-content', 'children') # Se activa cuando el contenido se renderiza
)
def hide_loader(content):
    # Simula un tiempo de carga para que el spinner sea visible
    time.sleep(1.5)
    # Devuelve los nuevos estilos para hacer la transición
    return {'opacity': '0', 'display': 'none'}, {'opacity': '1'}


# Callback para el menú offcanvas (corregido para que alterne)
@app.callback(
    Output("offcanvas", "is_open"),
    Input("open-offcanvas", "n_clicks"),
    [State("offcanvas", "is_open")],
    prevent_initial_call=True,
)
def toggle_offcanvas(n1, is_open):
    if n1:
        return not is_open
    return is_open

if __name__ == '__main__':
    app.run(debug=True)     #comentar para subir al servidor
   #port = int(os.environ.get("PORT", 8080))
   #app.run(host="0.0.0.0", port=port, debug=True)