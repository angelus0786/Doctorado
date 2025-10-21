import dash_bootstrap_components as dbc
from dash import html

def create_header():
    """
    Creates the header component with a flexible layout
    that works correctly with a fixed sidebar.
    """
    # 1. Define logos (no changes here)
    logo_img = html.Img(src="/assets/logo_ladhe2.png", alt="Logo LADHE", style={'height': '120px'})
    logo_uv_img = html.Img(src="/assets/logo_uv1.png", alt="Logo UV", style={'height': '80px'})
    logo_perote_img = html.Img(src="/assets/logo_perote.png", alt="Logo ITS Perote", style={'height': '80px'})
    logo_cyt_img = html.Img(src="/assets/logo_secihti_vertical.png", alt="Logo SECIHTI", style={'height': '90px', 'marginLeft': '20px'})

    # 2. Simplified and corrected header structure
    header_layout = dbc.Row(
        [
            # Left column for the main logo (takes only the space it needs)
            dbc.Col(logo_img, width="auto"),

            # Center column for the title (expands to fill remaining space)
            dbc.Col(
                html.H1("Analíticas de Aprendizaje en Educación Superior", className="text-center my-auto"),
                width=True,
            ),

            # Right column for the other logos (takes only the space it needs)
            dbc.Col(
                html.Div([logo_uv_img, logo_perote_img, logo_cyt_img], className="d-flex align-items-center justify-content-end"),
                width="auto",
            ),
        ],
        align="center",  # Vertically aligns all items in the row
        className="my-3"
    )

    return header_layout