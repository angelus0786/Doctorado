import dash
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objs as go
import plotly.express as px  # <-- ESTA ES LA LÍNEA QUE FALTABA
import pandas as pd
import sqlite3
import os

dash.register_page(__name__, path="/miradas")

# --- Lógica de Datos Optimizada ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'dashboard_data.db')
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM survey_01", conn)
conn.close()

# Homologar 'item' como en el original
df.item = df.item.replace([81,82,83,84,85,86,87,88,89,90,91],[59,60,61,62,63,64,65,66,67,68,69])
df.item = df.item.replace([48,49,50,51,52,53,54,55,56,57,58],[59,60,61,62,63,64,65,66,67,68,69])

# --- Preparación de Datos para Gráficos (Lógica original de esta página) ---

# Mirada 1: Edad vs Estado civil
df_m1 = df[df['item'] == 63].copy()
df_m1['value'] = df_m1['value'].replace([1,2,3,4,5,6],['18 to 20 years','21 to 22 years','23 to 25 years','26 to 28 years','29 to 30 years','over 31'])
df_m1.rename(columns={'value':'Age'}, inplace=True)
df_m2 = df[df['item'] == 64].copy()
df_m2['value'] = df_m2['value'].replace([1,2,3,4], ['Single', 'Married', 'Divorced', 'Widowed'])
df_m2.rename(columns={'value':'Marital Status'}, inplace=True)
df_merge1 = pd.merge(df_m1, df_m2, on='userId')
df_merge1 = df_merge1.groupby(['Age','Marital Status'])['userId'].count().reset_index(name='Number of Students')

# Mirada 2: Grado Padre vs Pareja
df_m3 = df[df['item'] == 66].copy()
df_m3['value'] = df_m3['value'].replace([1,2,3,4,5,6,7], ['Elementary school','Middle school','High School','Bachelor\'s degree','Master\'s degree','Doctorate','No studies'])
df_m3.rename(columns={'value':'Maximum Degree of Father'}, inplace=True)
df_m4 = df[df['item'] == 69].copy()
df_m4['value'] = df_m4['value'].replace([1,2], ['Yes', 'NO'])
df_m4.rename(columns={'value':'partner'}, inplace=True)
df_merge2 = pd.merge(df_m3, df_m4, on='userId')
df_merge2 = df_merge2.groupby(['Maximum Degree of Father', 'partner'])['userId'].count().reset_index(name='Number of Students')

# Mirada 3: Situación Laboral vs Pareja
df_m5 = df[df['item'] == 65].copy()
df_m5['value'] = df_m5['value'].replace([1,2,3,4,5,6],['Part-time', 'Full-time', 'Unemployed', 'Self-employed', 'Student', 'Retired'])
df_m5.rename(columns={'value':'Employment Status'}, inplace=True)
df_merge3 = pd.merge(df_m5, df_m4, on='userId')
df_merge3 = df_merge3.groupby(['Employment Status', 'partner'])['userId'].count().reset_index(name='Number of Students')

# Mirada 4: Grado Padre vs Grado Madre
df_m6 = df[df['item'] == 67].copy()
df_m6['value'] = df_m6['value'].replace([1,2,3,4,5,6,7], ['Elementary school','Middle school','High School','Bachelor\'s degree','Master degree','Doctorate','No studies'])
df_m6.rename(columns={'value':'Maximum Degree of Mother'}, inplace=True)
df_merge4 = pd.merge(df_m3, df_m6, on='userId')
df_merge4 = df_merge4.groupby(['Maximum Degree of Father', 'Maximum Degree of Mother'])['userId'].count().reset_index(name='Number of Students')

# --- Figuras de Plotly (Lógica original) ---
fig1 = go.Figure()
for status in df_merge1['Marital Status'].unique():
    df_filtered = df_merge1[df_merge1['Marital Status'] == status]
    fig1.add_trace(go.Bar(x=df_filtered['Age'], y=df_filtered['Number of Students'], name=status))
fig1.update_layout(title='1: Distribution by Age vs Marital Status', xaxis_title='Age', yaxis_title='Number of Students', barmode='group')

fig2 = px.bar(df_merge2, x='Maximum Degree of Father', y='Number of Students', color='partner', title='2: Distribution by Father\'s Degree vs Partner', barmode='stack')

fig3 = px.bar(df_merge3, x='Employment Status', y='Number of Students', color='partner', title='3: Distribution by Employment Status vs Partner', barmode='group')

fig4 = go.Figure()
for status in df_merge4['Maximum Degree of Mother'].unique():
    df_filtered = df_merge4[df_merge4['Maximum Degree of Mother'] == status]
    fig4.add_trace(go.Bar(x=df_filtered['Maximum Degree of Father'], y=df_filtered['Number of Students'], name=status))
fig4.update_layout(title='4: Distribution by Parents\' Education Level', xaxis_title='Father\'s Degree', yaxis_title='Number of Students', legend_title='Mother\'s Degree', barmode='group')


# --- Layout de la Página (Requerido por Dash) ---
layout = dbc.Container([
    html.H1('Miradas hacia los estudiantes del ITS de Perote'),
    html.Hr(),
    dbc.Row([
        dbc.Col(dcc.Graph(figure=fig1), width=6),
        dbc.Col(dcc.Graph(figure=fig2), width=6)
    ]),
    dbc.Row([
        dbc.Col(dcc.Graph(figure=fig3), width=6),
        dbc.Col(dcc.Graph(figure=fig4), width=6)
    ])
], fluid=True)