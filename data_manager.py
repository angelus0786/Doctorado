import pandas as pd
import numpy as np
import sqlite3
import os
from sklearn import preprocessing
from kmodes.kprototypes import KPrototypes
from kmodes.kmodes import KModes


# --- Configuración de la Conexión a la Base de Datos ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'dashboard_data.db')

def db_connect():
    """Establece una conexión a la base de datos SQLite."""
    return sqlite3.connect(DB_PATH)

# --- Mapeos de Datos (Centralizados) ---
MAPS = {
    'semestre': {1: 'primero', 2: 'segundo', 3: 'tercero', 4: 'cuarto', 5: 'quinto', 6: 'sexto', 7: 'séptimo', 8: 'octavo', 9: 'noveno', 10: 'décimo'},
    'genero': {1: 'Masculino', 2: 'Femenino', 3: 'Otro'},
    'edad': {1: '18-20', 2: '21-22', 3: '23-25', 4: '26-28', 5: '29-30', 6: 'Más de 30'},
    'estado_civil': {1: 'Soltero', 2: 'Casado', 3: 'Divorciado', 4: 'Viudo'},
    'situacion_laboral': {1: 'Empleo_medio_tiempo', 2: 'Empleo_tiempo_completo', 3: 'Desempleado', 4: 'Trabajo_cuenta_propia', 5: 'Estudiante', 6: 'Retirado', 7: 'Sin_datos'},
    'relacion_amigos': {1: 'Excelente', 2: 'Muy_buena', 3: 'Regular', 4: 'Mala'},
    'grado_padre': {1: 'Primaria', 2: 'Secundaria', 3: 'Preparatoria', 4: 'Licenciatura', 5: 'Posgrado', 6: 'Doctorado', 7: 'Sin estudios'},
    'tener_pareja': {1: 'Si', 2: 'No'},
    'modalidad': {1: 'Presencial', 2: 'Mixta'}
}
MAPS['grado_madre'] = MAPS['grado_padre'] # Reutilizar el mismo mapeo

def apply_mappings(df):
    """Aplica los mapeos a las columnas del DataFrame."""
    for col, mapping in MAPS.items():
        if col in df.columns:
            df[col] = df[col].map(mapping)
    return df

# --- Función Principal de Procesamiento de Datos ---
def get_processed_student_data():
    """
    Función optimizada y centralizada para cargar y procesar los datos de los estudiantes.
    ACTUALIZADA para incluir la información del curso.
    """
    conn = db_connect()
    try:
        # 1. Cargar datos desde la BD
        survey = pd.read_sql_query("SELECT * FROM survey_02", conn)
        users = pd.read_sql_query("SELECT id, username FROM users", conn)
        # Se usan los nombres de tabla correctos: 'assignments_01' y 'assignments_02'
        assign24 = pd.read_sql_query("SELECT userna, grade FROM assignments_01", conn)
        assign25 = pd.read_sql_query("SELECT userna, grade FROM assignments_02", conn)
                
        # --- Cargar datos del curso desde survey_01 ---
        courses = pd.read_sql_query("SELECT DISTINCT userId, course FROM survey_02", conn)
        # Nos aseguramos de tener solo una entrada por estudiante
        courses = courses.drop_duplicates(subset=['userId'], keep='last')
        # ----------------------------------------------------

        # 2. Procesamiento de Encuestas (Survey)
        survey.columns = survey.columns.str.lower()
        survey_filtered = survey[['userid', 'item', 'value', 'period']]
        idx = survey_filtered.groupby(['userid', 'item'])['period'].idxmax()
        survey_latest = survey_filtered.loc[idx]
        survey_wider = survey_latest.pivot(index='userid', columns='item', values='value').reset_index()
        survey_wider.columns.name = None
        survey_wider[62] = 2

        # 3. Procesamiento de Calificaciones (Assignments)
        assign = pd.concat([assign24, assign25])
        assign['grade'] = assign['grade'].replace(-1, 0)
        assign_agg = assign.groupby('userna')['grade'].mean().reset_index()

        # 4. Unir (Join) los DataFrames
        merged_df = pd.merge(survey_wider, users, left_on='userid', right_on='id', how='inner')
        
        # --- ACTUALIZADO: Unir también con los datos del curso ---
        merged_df = pd.merge(merged_df, courses, left_on='userid', right_on='userId', how='left')
        # --------------------------------------------------------
        
        merged_df['username'] = merged_df['username'].astype(str)
        assign_agg['userna'] = assign_agg['userna'].astype(str)
        final_df = pd.merge(merged_df, assign_agg, left_on='username', right_on='userna', how='inner')

        # 5. Renombrar y seleccionar columnas finales
        final_df = final_df.rename(columns={
            60: 'semestre', 61: 'genero', 62: 'modalidad', 63: 'edad', 
            64: 'estado_civil', 65: 'situacion_laboral', 66: 'grado_padre', 
            67: 'grado_madre', 68: 'relacion_amigos', 69: 'tener_pareja'
        })
        
        final_cols = [
            'username', 'grade', 'semestre', 'genero', 'modalidad', 'edad', 
            'estado_civil', 'situacion_laboral', 'grado_padre', 'grado_madre', 
            'relacion_amigos', 'tener_pareja', 'course' # <-- Se añade 'course' a la lista final
        ]
        
        existing_cols = [col for col in final_cols if col in final_df.columns]
        final_df = final_df[existing_cols]

        # 6. Aplicar mapeos
        final_df = apply_mappings(final_df)
        
        return final_df

    finally:
        conn.close()

def get_clustered_data(n_clusters=3):
    """
    Obtiene los datos procesados y les aplica el clustering K-Prototypes.
    """
    df = get_processed_student_data()
    
    # 1. Seleccionar características para el clustering
    features = ['grade', 'situacion_laboral', 'relacion_amigos', 'grado_padre', 'grado_madre']
    df_cluster = df[features].dropna() # Eliminar filas con nulos en estas columnas
    
    # 2. Normalizar datos numéricos
    df_norm = df_cluster.copy()
    scaler = preprocessing.MinMaxScaler()
    df_norm[['grade']] = scaler.fit_transform(df_norm[['grade']])
    
    # 3. Ejecutar K-Prototypes
    # Identificar las posiciones de las columnas categóricas
    categorical_indices = [df_norm.columns.get_loc(col) for col in features if col != 'grade']
    
    kproto = KPrototypes(n_clusters=n_clusters, init='Cao', n_init=10, verbose=0)
    clusters = kproto.fit_predict(df_norm.values, categorical=categorical_indices)
    
    # 4. Unir los resultados
    df_cluster['labels'] = clusters
    
    return df_cluster

def get_clustered_ams_data():
    """
    Carga los datos de la encuesta AMS, ejecuta el clustering K-Modes,
    y devuelve un DataFrame con el perfil motivacional asignado a cada estudiante.
    """
    conn = db_connect()
    try:
        # Cargar datos crudos desde la tabla '01 ams31may'
        df_raw = pd.read_sql_query("SELECT * FROM '01 ams31may'", conn)

        # 1. Preparación de Datos para K-Modes
        survey_cols = [
            'MER1', 'MIS1', 'MEI1', 'MIE1', 'D1', 'MIH1', 'MEY1', 'MER2', 'MIS2', 'MEI2',
            'MIE2', 'D2', 'MIH2', 'MEY2', 'MER3', 'MIS3', 'MEI3', 'MIE3', 'D3', 'MIH3',
            'MEY3', 'MER4', 'MIS4', 'MEI4', 'MIE4', 'D4', 'MIH4', 'MEY4'
        ]
        # Asegurarse que solo usamos filas con datos completos para el clustering
        df_survey = df_raw.dropna(subset=survey_cols)
        matrix_survey = df_survey[survey_cols].values

        # 2. Aplicación de K-Modes
        kmodes = KModes(n_clusters=3, init='Cao', n_init=10, random_state=42)
        clusters = kmodes.fit_predict(matrix_survey)
        
        # Añadir los resultados del clúster de vuelta al DataFrame
        df_survey['cluster'] = clusters

        # 3. Interpretación y Etiquetado de Clústeres
        df_survey['IM_TK'] = df_survey[['MIS1', 'MIS2', 'MIS3', 'MIS4']].mean(axis=1)
        df_survey['IM_TS'] = df_survey[['MIH1', 'MIH2', 'MIH3', 'MIH4']].mean(axis=1)
        df_survey['IM_TE'] = df_survey[['MIE1', 'MIE2', 'MIE3', 'MIE4']].mean(axis=1)
        df_survey['EM_ID'] = df_survey[['MEI1', 'MEI2', 'MEI3', 'MEI4']].mean(axis=1)
        df_survey['AM'] = df_survey[['D1', 'D2', 'D3', 'D4']].mean(axis=1)

        motivation_cols = ['IM_TK', 'IM_TS', 'IM_TE', 'EM_ID', 'AM']
        cluster_profiles = df_survey.groupby('cluster')[motivation_cols].mean()

        positive_motivation = ['IM_TK', 'IM_TS', 'IM_TE', 'EM_ID']
        cluster_scores = cluster_profiles[positive_motivation].sum(axis=1) - cluster_profiles['AM']

        high_motivation_cluster = cluster_scores.idxmax()
        low_motivation_cluster = cluster_scores.idxmin()
        median_cluster = cluster_scores.drop([high_motivation_cluster, low_motivation_cluster]).idxmax()

        labels = {
            high_motivation_cluster: 'Motivación Alta',
            low_motivation_cluster: 'Motivación Baja',
            median_cluster: 'Motivación Media'
        }
        df_survey['Perfil Motivacional'] = df_survey['cluster'].map(labels)

        # Unir los perfiles con el DataFrame original para no perder estudiantes
        # que pudieran tener valores nulos en las preguntas de la encuesta.
        df_final = pd.merge(df_raw, df_survey[['Matricula', 'Perfil Motivacional']], on='Matricula', how='left')
        df_final['Perfil Motivacional'].fillna('Sin Perfil', inplace=True)

        return df_final

    finally:
        conn.close()

def get_clustered_imi_data():
    """
    Carga los datos de la encuesta IMI, ejecuta K-Modes clustering,
    y devuelve un DataFrame con el perfil IMI asignado a cada estudiante.
    """
    conn = db_connect()
    try:
        df_raw = pd.read_sql_query("SELECT * FROM imi05", conn)

        # Renombrar la columna de ID del estudiante a 'Matricula' para estandarizar.
        # ¡IMPORTANTE! Verifica que 'ID de Estudiante' sea el nombre correcto en tu archivo CSV.
        # Si tiene otro nombre como 'ID' o 'No. de Control', cámbialo aquí.
        if 'ID de Estudiante' in df_raw.columns:
            df_raw.rename(columns={'Matricula': 'Matricula'}, inplace=True)
        # ---------------------------

        # 1. Preparación de Datos
        interest_cols = [f'Interest_0{i}' for i in range(1, 8)]
        competence_cols = [f'competence_0{i}' for i in range(1, 6)]
        choice_cols = [f'choice_0{i}' for i in range(1, 6)]
        pressure_cols = [f'Pressure_0{i}' for i in range(1, 6)]
        survey_cols = interest_cols + competence_cols + choice_cols + pressure_cols
        
        # Se crea una copia para el clustering, eliminando filas con datos faltantes
        df_for_clustering = df_raw.dropna(subset=survey_cols)
        matrix_survey = df_for_clustering[survey_cols].values

        # 2. Aplicación de K-Modes
        kmodes = KModes(n_clusters=3, init='Cao', n_init=10, random_state=42)
        clusters = kmodes.fit_predict(matrix_survey)
        
        # --- CORRECCIÓN PRINCIPAL ---
        # Se asignan los clústeres de vuelta al DataFrame original ('df_raw')
        # usando el índice, que se ha conservado.
        df_raw.loc[df_for_clustering.index, 'cluster_imi'] = clusters
        # ---------------------------

        # 3. Interpretación y Etiquetado
        # Ahora trabajamos directamente con df_raw, que tiene los clusters y la 'Matricula'
        df_raw['Interés/Diversión'] = df_raw[interest_cols].mean(axis=1)
        df_raw['Competencia Percibida'] = df_raw[competence_cols].mean(axis=1)
        df_raw['Elección Percibida'] = df_raw[choice_cols].mean(axis=1)
        df_raw['Presión/Tensión'] = df_raw[pressure_cols].mean(axis=1)

        subscale_cols = ['Interés/Diversión', 'Competencia Percibida', 'Elección Percibida', 'Presión/Tensión']
        cluster_profiles = df_raw.groupby('cluster_imi')[subscale_cols].mean()

        autonomy_score = cluster_profiles['Interés/Diversión'] + cluster_profiles['Competencia Percibida'] - cluster_profiles['Presión/Tensión']

        high_autonomy_cluster = autonomy_score.idxmax()
        low_autonomy_cluster = autonomy_score.idxmin()
        median_cluster = autonomy_score.drop([high_autonomy_cluster, low_autonomy_cluster]).idxmax()

        labels = {
            high_autonomy_cluster: 'Alta Motivación Autónoma',
            low_autonomy_cluster: 'Motivación Controlada / Baja',
            median_cluster: 'Motivación Moderada'
        }
        df_raw['Perfil Motivacional'] = df_raw['cluster_imi'].map(labels)
        df_raw['Perfil Motivacional'].fillna('Sin Perfil', inplace=True)

        return df_raw

    finally:
        conn.close()

def get_comparison_data():
    """
    Unifica los perfiles de los instrumentos AMS, IMI y LADHE,
    basándose en los estudiantes filtrados por get_advanced_clustered_data().
    """
    # 1. Cargar datos base: Los estudiantes filtrados y clusterizados de LADHE
    # Esta función ya contiene la lógica de filtros que resulta en 21 estudiantes.
    df_master = get_advanced_clustered_data()
    # Renombrar columnas para claridad y consistencia
    df_master.rename(columns={'labels': 'cluster_LADHE', 'userna': 'Matricula'}, inplace=True)
    df_master['Matricula'] = df_master['Matricula'].astype(str)

    # 2. Cargar perfiles AMS e IMI (solo matrícula y perfil)
    df_ams = get_clustered_ams_data()[['Matricula', 'Perfil Motivacional']].rename(columns={'Perfil Motivacional': 'Perfil_AMS'}).drop_duplicates(subset=['Matricula'])
    df_imi = get_clustered_imi_data()[['Matricula', 'Perfil Motivacional']].rename(columns={'Perfil Motivacional': 'Perfil_IMI'}).drop_duplicates(subset=['Matricula'])

    # Estandarizar tipo de Matricula para el merge
    df_ams['Matricula'] = df_ams['Matricula'].astype(str)
    df_imi['Matricula'] = df_imi['Matricula'].astype(str)

    # 3. Añadir perfiles AMS e IMI al DataFrame base usando LEFT JOIN
    # Esto mantiene solo los 21 estudiantes de df_master y añade sus perfiles AMS/IMI si existen.
    df_master = pd.merge(df_master, df_ams, on='Matricula', how='left')
    df_master = pd.merge(df_master, df_imi, on='Matricula', how='left')

    # 4. Mapear el cluster LADHE a su perfil de semáforo
    ladhe_labels = {0: 'Rojo', 1: 'Amarillo', 2: 'Verde'} # Asegúrate que este mapeo es correcto (0=Rojo, 1=Amarillo, 2=Verde)
    df_master['Perfil_LADHE'] = df_master['cluster_LADHE'].map(ladhe_labels)

    # 5. Cargar información de Curso y Semestre (usando una query más simple)
    # Ya que tenemos la Matricula, podemos buscar curso y semestre directamente.
    conn = db_connect()
    query_extra = """
    SELECT
        u.username AS Matricula,
        s60.value as semestre_id,
        s_course.course as Curso
    FROM users u
    LEFT JOIN (SELECT userId, MAX(period) as max_p FROM survey_02 WHERE item = 60 GROUP BY userId) latest_s60 ON u.id = latest_s60.userId
    LEFT JOIN survey_02 s60 ON u.id = s60.userId AND s60.item = 60 AND s60.period = latest_s60.max_p
    LEFT JOIN (SELECT DISTINCT userId, course FROM survey_01) s_course ON u.id = s_course.userId
    """
    df_extra_info = pd.read_sql_query(query_extra, conn)
    conn.close()

    MAPS_SEMESTRE = {1.0: 'primero', 2.0: 'segundo', 3.0: 'tercero', 4.0: 'cuarto', 5.0: 'quinto', 6.0: 'sexto'}
    df_extra_info['Semestre'] = df_extra_info['semestre_id'].map(MAPS_SEMESTRE)
    df_extra_info['Matricula'] = df_extra_info['Matricula'].astype(str)

    # 6. Añadir Curso y Semestre al DataFrame maestro
    # Seleccionar solo las columnas necesarias y eliminar duplicados antes del merge
    df_master = pd.merge(
        df_master,
        df_extra_info[['Matricula', 'Curso', 'Semestre']].drop_duplicates(subset=['Matricula']),
        on='Matricula',
        how='left'
    )
    
    # Cargar Modalidad de forma similar si es necesario
    # query_modalidad = "SELECT u.username AS Matricula, s62.value as modalidad_id FROM ..."
    # df_modalidad = pd.read_sql_query(query_modalidad, conn) ... merge ...
    # Placeholder para Modalidad si no se carga explícitamente
    if 'Modalidad' not in df_master.columns:
         df_master['Modalidad'] = 'Mixta' # O cargarla si es necesario


    # 7. Limpiar los datos finales
    df_master.fillna({'Perfil_AMS': 'No Aplica', 'Perfil_IMI': 'No Aplica', 'Perfil_LADHE': 'No Aplica'}, inplace=True)
    
    # Seleccionar y ordenar las columnas finales deseadas
    final_cols = ['Matricula', 'Curso', 'Semestre', 'Modalidad', 'Perfil_AMS', 'Perfil_IMI', 'Perfil_LADHE']
    # Mantener solo las columnas que realmente existen después de los merges
    existing_final_cols = [col for col in final_cols if col in df_master.columns]
    df_master = df_master[existing_final_cols]

    return df_master

def get_advanced_clustered_data():
    """
    Ejecuta el pipeline completo de clustering avanzado, uniendo encuestas,
    calificaciones, entregas y participación en foros.
    """
    conn = db_connect()
    try:
        # 1. Cargar todas las tablas necesarias
        survey = pd.read_sql_query("SELECT * FROM survey_02", conn)
        mat = pd.read_sql_query("SELECT id, username FROM users", conn)
        assign2024_raw = pd.read_sql_query("SELECT * FROM assignments_01", conn)
        assign2025_raw = pd.read_sql_query("SELECT * FROM assignments_02", conn)
        foro1 = pd.read_sql_query("SELECT * FROM forums_01", conn)
        foro2 = pd.read_sql_query("SELECT * FROM forums_02", conn)

        # --- DIAGNÓSTICO ---
        # Esta línea imprimirá las columnas exactas de tu archivo de asignaciones.
        #print("--- Columnas encontradas en 'assignments_01' ---")
        #print(assign2024_raw.columns.tolist())
        #print("-------------------------------------------------")
        # --- FIN DEL DIAGNÓSTICO ---

        # 2. Procesar Encuesta
        survey_2 = survey[['userId','item','value','period']]
        survey_2.columns = survey_2.columns.str.lower()
        estudiantes = survey_2[(survey_2['item']==60) & (survey_2['value'].isin([2,3,4,5,6]))]['userid']
        survey_3 = survey_2[survey_2['userid'].isin(estudiantes)]
        idx = survey_3.groupby(['userid','item'])['period'].idxmax()
        survey_4 = survey_3.loc[idx].reset_index(drop=True)
        survey_4.drop('period', axis=1, inplace=True)
        survey4_wider = survey_4.pivot(index='userid', columns='item', values='value').reset_index()
        survey4_wider.columns.name = None
        survey4_wider[62] = 2
        survey5_wider = pd.merge(survey4_wider, mat[['id','username']], left_on='userid', right_on='id', how='inner')
           
        # 3. Procesar Asignaciones
        # Procesar el primer archivo (assignments_01), que usa timestamps de Unix
        df_a24 = assign2024_raw.rename(columns={'timedodified': 'fechaEntrega', 'duedate': 'fechaLimite'})
        # Se convierte a fecha usando 'unit=s' y se manejan posibles errores
        df_a24['fechaEntrega'] = pd.to_datetime(df_a24['fechaEntrega'],  errors='coerce')
        df_a24['fechaLimite'] = pd.to_datetime(df_a24['fechaLimite'],  errors='coerce')
        df_a24['tiempo_entrega_act'] = (df_a24['fechaLimite'] - df_a24['fechaEntrega']).dt.days

        # Procesar el segundo archivo (assignments_02), que usa formato de texto
        df_a25 = assign2025_raw.rename(columns={'duedate': 'fechaLimite'})
       # Se elimina dayfirst=True
        df_a25['fechaEntrega'] = pd.to_datetime(df_a25['fechaEntrega'],  errors='coerce')
        df_a25['fechaLimite'] = pd.to_datetime(df_a25['fechaLimite'],  errors='coerce')
        df_a25['tiempo_entrega_act'] = (df_a25['fechaLimite'] - df_a25['fechaEntrega']).dt.days

        # Concatenar solo las columnas que necesitamos de ambos archivos
        assign = pd.concat([
            df_a24[['userna', 'grade', 'tiempo_entrega_act']],
            df_a25[['userna', 'grade', 'tiempo_entrega_act']]
        ])
        # ------

        assign['grade'] = assign['grade'].replace(-1, 0)
        assign['tiempo_entrega_act'] = np.where(abs(assign['tiempo_entrega_act']) > 30, np.nan, assign['tiempo_entrega_act'])
        assign_agg = assign.groupby('userna').agg(mean_grade_assignment=('grade','median'), mean_tiempo_entrega_act=('tiempo_entrega_act','mean')).reset_index()

        # 4. Procesar Foros
        foro1_agg = foro1.groupby('username').size().reset_index(name='n')
        foro2_agg = foro2.groupby('username').size().reset_index(name='n')
        foro12_agg = pd.concat([foro1_agg, foro2_agg])
        foro_agg = foro12_agg.groupby('username')['n'].mean().reset_index(name='mean_ingresos_foro')

        # 5. Unir todos los datos
        sur_ass = pd.merge(survey5_wider, assign_agg, left_on='username', right_on='userna', how='inner')
        est = pd.merge(sur_ass, foro_agg, on='username', how='left')
        est['mean_ingresos_foro'] = est['mean_ingresos_foro'].fillna(0)
        est = est[est['mean_grade_assignment'] != 0].reset_index(drop=True)

        # 6. Preparar datos para Clustering
        
        est_clust = est[['mean_grade_assignment','mean_tiempo_entrega_act', 'mean_ingresos_foro', 65, 68, 'userna']].rename(columns={65: 'situacion_laboral', 68: 'relacion_amigos'})
        map_situacion_laboral = {1: 'Empleo_medio_tiempo', 2: 'Empleo_tiempo_completo', 3: 'Desempleado', 4: 'Trabajo_cuenta_propia', 5: 'Estudiante', 6: 'Retirado', 7: 'Sin_datos'}
        map_relacion_amigos = {1: 'Excelente', 2: 'Muy_buena', 3: 'Regular', 4: 'Mala'}
        est_clust['situacion_laboral'] = est_clust['situacion_laboral'].map(map_situacion_laboral)
        est_clust['relacion_amigos'] = est_clust['relacion_amigos'].map(map_relacion_amigos)
        
        # 7. Escalar y Clusterizar con K-Prototypes
        est_clust_norm = est_clust.copy().drop(columns=['userna'])
        
        # Se rellenan los valores nulos con 0 ANTES de escalar, en lugar de borrar las filas.
        cols_to_scale = ['mean_grade_assignment', 'mean_tiempo_entrega_act', 'mean_ingresos_foro']
        est_clust_norm[cols_to_scale] = est_clust_norm[cols_to_scale].fillna(0)
        
        # Se eliminan filas solo si las variables categóricas son nulas, lo cual es menos probable.
        est_clust_norm.dropna(subset=['situacion_laboral', 'relacion_amigos'], inplace=True)
        
        scaler = preprocessing.MinMaxScaler()
        est_clust_norm[cols_to_scale] = scaler.fit_transform(est_clust_norm[cols_to_scale])
        
        kproto = KPrototypes(n_clusters=3, init='Cao', n_init=10, random_state=123, gamma=0.5)
        
        valid_indices = est_clust_norm.index
        # Se obtienen los índices de las columnas categóricas de forma dinámica
        categorical_indices = [est_clust_norm.columns.get_loc(col) for col in ['situacion_laboral', 'relacion_amigos']]
        clusters = kproto.fit_predict(est_clust_norm.values, categorical=categorical_indices)
        
        est_clust.loc[valid_indices, 'labels'] = clusters
        # -----

        # --- DIAGNÓSTICO AÑADIDO ---
        # Imprimir las primeras 5 filas y la información del DataFrame final
        #print("\n" + "="*30 + " Contenido de est_clust " + "="*30)
        #print(est_clust.head())
        #print("\n" + "="*30 + " Información de est_clust " + "="*30)
        #est_clust.info()
        #print("="*80 + "\n")
        # --- FIN DEL DIAGNÓSTICO ---
        
        return est_clust

    finally:
        conn.close()