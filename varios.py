######################
# Pivotear la tabla para un análisis más fácil y eficiente
df_pivote = pd.pivot_table(df, index='userId', columns='item', values='value')

# --- Cálculos para KPIs y Gráficos ---
total_estudiantes = df['userId'].nunique()
total_cursos = df['course'].nunique()
total_semestres = df_pivote[60].nunique() if 60 in df_pivote else 0

modalidad_counts = df_pivote[62].value_counts() if 62 in df_pivote else pd.Series()
modalidad_1_count = modalidad_counts.get(1.0, 0)
modalidad_2_count = modalidad_counts.get(2.0, 0)

genero_counts = df_pivote[61].value_counts().sort_index() if 61 in df_pivote else pd.Series()
total_hombres = genero_counts.get(1.0, 0)
total_mujeres = genero_counts.get(2.0, 0)

# --- Definición de Componentes de Layout (Tarjetas y Gráficos) ---

card_estudiante = dbc.Card([
    dbc.CardHeader("Indicador Estudiantes", className="card-header text-center fw-bold"),
    dbc.CardBody(
        [
            html.H5("Número de Estudiantes", className="card-title text-center"),
            html.P(f'{total_estudiantes}',
                className="card-text text-center display-3 fw-bold",
                style={'font-size': '2rem'},
            ),
        ]
    ),
],className="card text-bg-success mb-3",
style={'maxWidth': '18rem'})

card_curso = dbc.Card([
    dbc.CardHeader("Indicador Curso", className="card-header text-center fw-bold"),
    dbc.CardBody(
        [
            html.H5("Total Cursos", className="card-title text-center"),
            html.P(f'{total_cursos}',
                className="card-text text-center display-3 fw-bold",
                style={'font-size': '2rem'},
            ),
        ]
    ),
],className="card text-bg-danger mb-3",
style={'maxWidth': '18rem'})

card_semestre = dbc.Card([
    dbc.CardHeader("Indicador Semestres" , className="card-header text-center fw-bold"),
    dbc.CardBody(
        [
            html.H5("Total Semestres", className="card-title text-center"),
            html.P(f'{total_semestres}',
                className="card-text text-center display-3 fw-bold",
                style={'font-size': '2rem'},
            ),
        ]
    ),
],className="card text-bg-warning mb-3",
style={'maxWidth': '18rem'})

card_modalidad = dbc.Card([
    dbc.CardHeader("Indicador Modalidad", className="card-header text-center fw-bold"),
    dbc.CardBody(
        [
            html.H5("Escolarizado / Sabatino", className="card-title text-center"),
            html.P(f'{modalidad_1_count} / {modalidad_2_count}',
             className="card-text text-center display-3 fw-bold",
                style={'font-size': '2rem'},
            )
        ]
    ),
],className="card text-bg-info mb-3",
style={'maxWidth': '18rem'})

# Gráfico gauge para mujeres
gauge_mujeres = go.Figure(
    data=[go.Indicator(
        mode="gauge+number",
        value=total_mujeres,
        gauge={
            'axis': {'range': [0, total_estudiantes]},
            'bar': {'color': "#FF7F50"},
            'steps': [
                {'range': [0, total_mujeres], 'color': "lightgreen"},
                {'range': [total_mujeres, total_estudiantes], 'color': "lightgrey"}
            ]
        }
    )],
    layout=go.Layout(
        height=300,
        margin=dict(l=20, r=20, t=40, b=20),
    )
)

# Gráfico gauge para hombres
gauge_hombres = go.Figure(
    data=[go.Indicator(
        mode="gauge+number",
        value=total_hombres,
        gauge={
            'axis': {'range': [0, total_estudiantes]},
            'bar': {'color': "#1E90FF"}, # Color azul para hombres
            'steps': [
                {'range': [0, total_hombres], 'color': "lightblue"},
                {'range': [total_hombres, total_estudiantes], 'color': "lightgrey"}
            ]
        }
    )],
    layout=go.Layout(
        height=300,
        margin=dict(l=20, r=20, t=40, b=20),
    )
)

# --- NUEVO: Definición del logo para la cabecera ---
logo_img = html.Img(src="/assets/logo_perote.png", alt="Logo Institucional",
                     style={'height': '95px', 'margin-right': '20px'})
# --- Layout Final de la Página ---

layout = dbc.Container(
    [
        # --- NUEVO: Cabecera con logo y títulos ---
        dbc.Row([
            dbc.Col(html.Div([
                    html.Div([
                    html.H1("Analíticas de Estudiantes", style={'fontSize': '30px', 'fontWeight': 'bold', 'margin': '0', 'lineHeight': '1.2'}),
                    # Texto adaptado a tu institución
                    html.H1("Instituto Tecnológico Superior de Perote (ITS Perote)", style={'fontSize': '20px', 'fontWeight': 'bold', 'margin': '0', 'lineHeight': '1.2'}),
                   # html.H1("Dashboard Principal", style={'fontSize': '20px', 'fontWeight': 'bold', 'margin': '0', 'lineHeight': '1.2'})
                ], style={'display': 'flex', 'flexDirection': 'column', 'justifyContent': 'center'})
            ],
            className="d-flex align-items-center justify-content-center",
            style={'width': '100%', 'padding': '10px 0'}), width=12)
        ], justify="center", className="my-1"),
        
        # --- Separador ---
        html.Hr(),

        # --- Contenido Original (KPIs y Gráficos) ---
        dbc.Row([
            dbc.Col(card_estudiante, width=3),
            dbc.Col(card_curso, width=3),
            dbc.Col(card_semestre, width=3),
            dbc.Col(card_modalidad, width=3),
        ]),
        dbc.Row([
            dbc.Col(
                html.H3("Indicadores de Género", className="text-center my-4"),
                width=12
            )
        ]),
        dbc.Row([
            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.H4("KPI Mujeres", className="card-title"),
                        dcc.Graph(id='graph_mujeres', figure=gauge_mujeres)
                    ]),
                    className="mb-4 text-center",
                    style={"background-color": "#FF7F50", "color": "white"}
                ), width=6
            ),
            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.H4("KPI Hombres", className="card-title"),
                        dcc.Graph(id='graph_hombres', figure=gauge_hombres)
                    ]),
                    className="mb-4 text-center",
                    style={"background-color": "#1E90FF", "color": "white"}
                ), width=6
            ),
        ])
    ],
    fluid=True
)


########################

def crear_gauge_genero(valor_genero, total_estudiantes, color_barra):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=valor_genero,
        gauge={
            'axis': {'range': [0, total_estudiantes if total_estudiantes > 0 else 1]}, # Evita error si el total es 0
            'bar': {'color': color_barra},
            'steps': [
                {'range': [0, valor_genero], 'color': "lightgray"},
            ]
        }
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20), paper_bgcolor="rgba(0,0,0,0)", font={'color': 'white'})
    return fig

###############
SIDEBAR_STYLE = {
    'position': 'fixed',
    'top': 0,
    'left': 0,
    'bottom': 0,
    'width': '18rem',  # Define un ancho fijo para el sidebar
    'padding': '2rem 1rem',
    'backgroundColor': '#2b2b2b',
    'color': '#cfcfcf',
    # Añade un scroll vertical si el contenido del sidebar es muy largo
    'overflowY': 'auto'
}

CONTENT_STYLE = {
    # El margen izquierdo debe ser igual al ancho del sidebar
    'marginLeft': '18rem',
    'padding': '2rem 1rem'
}