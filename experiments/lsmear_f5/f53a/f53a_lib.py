"""F5-3a: definiciones compartidas (PREREG_F5-3a.md §3-§4). Sin datos de rendimiento: todo se fijó antes de
descargar cualquier modelo y antes de cualquier corrida.

Contenido:
- reglas de nombre de F5-3v (copiadas sin cambios de f53v/f53v_minlplib.py; f53a_families.py comprueba que
  reproducen la columna family_fine publicada);
- clase de cada referencia bibliográfica de MINLPLib citada por las candidatas (KEY_CLASS), leída de la cita
  completa (páginas de minlplib.org, CC-BY 4.0);
- conjuntos de prueba homogéneos que MINLPLib no identifica con una referencia propia (TESTSET);
- adjudicación, por lectura de los dos modelos, de cada señal de «mismo modelo» que no es mecánica (ADJ);
- grupos de reformulación, claves sha256 de orden y de reserva, y reglas de sensibilidad.
"""
import hashlib, re

CSV_SHA256 = '8df52de79f503bca9add58ad68105b27878c2ddbd80019e1a68292308b310d0c'   # instancedata.csv del equipo

# ---------------- reglas de nombre de F5-3v (sin cambios) ----------------
VARIANT = r'[_\-](exp|tanh|qcqp|pl|log|cent|fixedcc|varcc|full\d*|red\d*)$'
OWN = r'^(hs\d+|st_e\d+|qplib_\d+)$'


def fine_generic(n):
    m = re.match(r'^(ex\d+_\d+)_', n)
    if m: return m.group(1)
    if re.match(OWN, n): return n
    s, prev = n.lower(), None
    while s != prev:
        prev = s
        s = re.sub(VARIANT, '', s)
        s = re.sub(r'(\d+)(pq|stp|tp)$', r'\1', s)
        s = re.sub(r'[_\-]?\d+[a-z]?$', '', s)
        s = re.sub(r'[_\-][a-z]$', '', s)
        s = re.sub(r'[_\-]$', '', s)
    return s or n


def coarse(n):
    m = re.match(r'^(ex\d+)_', n)
    if m: return m.group(1)
    return re.split(r'[_\-\d]', n)[0] or n


# ---------------- clases de las referencias (lectura de la cita completa) ----------------
# H: recopilación heterogénea (libro, manual, libro de texto, colección de problemas de prueba, documentación de
#    software, tesis que reúne conjuntos de prueba de la literatura, artículo con ejemplos variados): NO crea vínculo
#    de familia; los problemas que contiene son, en principio, distintos (como HS en F5-2).
# T: publicación original de un modelo o de sus instancias, o conjunto de prueba homogéneo (una sola clase de
#    problema): todas las instancias que la citan forman una familia.
# Las claves no listadas se tratan como T (prudente: vincular ante la duda); f53a_families.py informa de cuáles.
KEY_CLASS = {
    # --- H ---
    'g00041': ('H', 'Floudas et al. (1999), Handbook of Test Problems: colección; sus secciones exC_S ya son familias por nombre'),
    'g00407': ('H', 'Tawarmalani y Sahinidis (2002), libro de BARON: recopila los modelos de su sitio (misc, iqp, input...)'),
    'g00242': ('H', 'Hock y Schittkowski (1981): colección de problemas de prueba'),
    'g00411': ('H', 'Stoecker (1971), Design of Thermal Systems: libro de texto'),
    'g00412': ('H', 'Liebman et al. (1986), Modeling and Optimization with GINO: manual'),
    'g00013': ('H', 'Edgar, Himmelblau y Lasdon (2001), Optimization of Chemical Processes: libro de texto'),
    'g00263': ('H', 'Reklaitis y Ragsdell (1983), Engineering Optimization: libro de texto'),
    'g00320': ('H', 'Dolan y Moré (2000), COPS: informe de benchmarking con modelos distintos'),
    'g00447': ('H', 'Pintér (2003), guía de usuario de LGO: ejemplos variados'),
    'g00448': ('H', 'MathOptimizer: documentación de software'),
    'g00449': ('H', 'Pintér (1996), Global Optimization in Action: libro'),
    'g00450': ('H', 'Pintér (2001), Computational Global Optimization in Nonlinear Systems: libro tutorial'),
    'g00462': ('H', 'Westerlund y Lundqvist, Alpha-ECP 5.01: informe con modelos de ejemplo del solver'),
    'g00435': ('H', 'Shectman (1999), tesis doctoral: reúne dos conjuntos de prueba de la literatura (programas cóncavos y QP generales)'),
    'g00185': ('H', 'Bracken y McCormick (1968), Selected Applications of Nonlinear Programming: libro'),
    'g00089': ('H', 'Bracken y McCormick (1968), Selected Applications of Nonlinear Programming: libro'),
    'g00195': ('H', 'Morari y Grossmann (1991), Chemical Engineering Optimization Models with GAMS: colección'),
    'g00126': ('H', 'Kutcher et al. (1988), Agriculture Sector and Policy Models: libro'),
    'g00430': ('H', 'Beck y Arnold (1977), Parameter Estimation in Engineering and Science: libro de texto'),
    'g00560': ('H', 'Pintér (2007), Nonlinear optimization with GAMS/LGO: ejemplos variados de un solver'),
    'g00418': ('H', 'Visweswaran y Floudas, GOP II: colección de problemas de prueba de un algoritmo'),
    'g00236': ('H', 'Colville (1970): estudio comparativo con problemas de prueba variados'),
    # --- T: artículos u otras publicaciones originales, o conjuntos de prueba homogéneos ---
    'AdhyaTawarmalaniSahinidis1999': ('T', 'artículo: problema de pooling (instancias adhya y haverly)'),
    'AlfakiHaugland2013': ('T', 'artículo: conjunto de prueba homogéneo del problema de pooling estándar'),
    'Anstreicher2009': ('T', 'artículo: instancias pointpack'),
    'AudetHansenJaumardSavard2000': ('T', 'artículo: instancias de pooling (rt)'),
    'CastroMatosNovais2007': ('T', 'artículo: diseño de sistemas de tratamiento de aguas residuales'),
    'CastroTelesNovais2009': ('T', 'artículo: diseño de sistemas de tratamiento de aguas residuales'),
    'CastroTeles2013': ('T', 'artículo: diseño de redes de uso de agua'),
    'TelesCastroMatos2012': ('T', 'artículo: diseño de redes de agua'),
    'TelesCastroNovais2008': ('T', 'artículo: redes de agua industriales'),
    'Davarnia2021': ('T', 'artículo: relajaciones por diagramas de decisión (pricing)'),
    'DavarniaHoeve2021': ('T', 'artículo: aproximación exterior por diagramas de decisión (pricing)'),
    'FouldsHauglandJoernsten1992': ('T', 'artículo: problema de pooling'),
    'HijaziCoffrinVanHentenryck2013': ('T', 'informe técnico: flujo de potencia (conjunto homogéneo)'),
    'Kallrath2009': ('T', 'artículo: corte de círculos y polígonos (conjunto homogéneo)'),
    'SchweidtmannBongartzGrotheKerkenhoffLinNajmanMitsos2021': ('T', 'artículo: modelos con kriging embebido'),
    'SchweidtmannMitsos2019': ('T', 'artículo: redes neuronales embebidas (conjunto homogéneo)'),
    'Toeplitz1911': ('T', 'problema del cuadrado inscrito'),
    'Haverly1978': ('T', 'artículo: problema de pooling de Haverly'),
    'g00001': ('T', 'Floudas y Paules (1988): modelo de síntesis de destilación'),
    'g00016': ('T', 'Wood y Wollenberg (1984), «Example Problem 4e»: un ejemplo concreto'),
    'g00053': ('T', 'Lewis y Robinson, cap. 11: un modelo económico concreto'),
    'g00077': ('T', 'Carlson y Nemhauser (1966): artículo'),
    'g00116': ('T', 'Wall, Greening y Woolsey (1987): artículo'),
    'g00192': ('T', 'Manne, ETA-MACRO: un modelo concreto'),
    'g00223': ('T', 'Goldstein y Price (1971): artículo'),
    'g00275': ('T', 'Manousiouthakis y Sourlas (1992): artículo'),
    'g00276': ('T', 'Maranas y Floudas (1997): artículo'),
    'g00302': ('T', 'Morris, Deaven y Ho (1996): cargas en la esfera'),
    'g00303': ('T', 'Saff y Kuijlaars (1997): puntos en la esfera'),
    'g00406': ('T', 'Konno y Kuno (1992): programación multiplicativa lineal'),
    'g00408': ('T', 'Thoai (1991): artículo'),
    'g00410': ('T', 'Sahinidis y Grossmann (1991): artículo'),
    'g00413': ('T', 'Swaney (1990): comunicación en congreso'),
    'g00414': ('T', 'Westerberg y Shah (1978): artículo'),
    'g00415': ('T', 'Stephanopoulos y Westerberg (1975): artículo'),
    'g00417': ('T', 'Floudas y Ciric (1989): artículo'),
    'g00420': ('T', 'Kalantari y Rosen (1987): artículo'),
    'g00421': ('T', 'Al-Khayyal y Falk (1983): artículo'),
    'g00422': ('T', 'Thakur (1990): artículo'),
    'g00425': ('T', 'Marin (1998): comunicación personal'),
    'g00432': ('T', 'Kim (1998): comunicación personal'),
    'g00433': ('T', 'Tawarmalani y Ahmed (1997): informe de proyecto'),
    'g00434': ('T', 'Shectman y Sahinidis (1998): conjunto de prueba homogéneo de programas cóncavos separables'),
    'g00436': ('T', 'Falk y Polocsay (1994): artículo'),
    'g00437': ('T', 'Konno, Kuno y Yajima (1994): artículo'),
    'g00438': ('T', 'Schaible y Sodini (1995): artículo'),
    'g00443': ('T', 'Tsai y Morgan (1985): cinemática de manipuladores'),
    'g00452': ('T', 'Stinstra et al. (2003): artículo'),
    'g00455': ('T', 'Greenberg, Lasdon y Plummer (2006): artículo'),
    'g00510': ('T', 'Kucherenko et al. (2007): problema del número de contacto'),
    # --- claves citadas solo por instancias ya usadas o no candidatas que comparten componente con alguna
    #     candidata; su clase no cambia ninguna exclusión (f53a_families.py lo comprueba) ---
    'BenTalEigerGershovitz1994': ('T', 'artículo: pooling (pooling_bental, ex5_2_4, ex5_2_5)'),
    'g00026': ('T', 'Aggarwal y Floudas (1990): artículo'),
    'g00098': ('H', 'Bracken y McCormick (1968), capítulo 4: libro'),
    'g00218': ('T', 'Wingo (1985): artículo'),
    'g00219': ('H', 'Moore (1979), Methods and Applications of Interval Analysis: libro'),
    'g00220': ('H', 'Wilkinson (1963), Rounding Errors in Algebraic Processes: libro'),
    'g00221': ('H', 'actas de un taller (Cagliari): contribuciones variadas'),
    'g00225': ('T', 'Dixon (1990): artículo'),
    'g00226': ('T', 'Maranas y Floudas (1994): artículo'),
    'g00227': ('T', 'Soland (1974): artículo'),
    'g00228': ('T', 'Adjiman, Dallwig, Floudas y Neumaier (1998): artículo'),
    'g00229': ('T', 'Bullard y Biegler (1991): artículo'),
    'g00230': ('T', 'Ferraris y Tronconi (1986): artículo'),
    'g00231': ('T', 'Ben-Saad (1989): artículo'),
    'g00238': ('H', 'Murtagh y Saunders, guía de usuario de MINOS 5.4: documentación de software'),
    'g00239': ('T', 'Hesse (1973): artículo'),
    'g00240': ('T', 'Ryoo y Sahinidis (1995): artículo'),
    'g00244': ('T', 'Avriel y Williams (1971): artículo'),
    'g00257': ('T', 'Visweswaran y Floudas (1993): artículo'),
    'g00258': ('H', 'actas de un simposio (Floudas y Ciric, eds.): contribuciones variadas'),
    'g00262': ('H', 'Smith (1985), Chemical Engineering Kinetics: libro de texto'),
    'g00266': ('T', 'Kubíček et al. (1980): artículo'),
    'g00271': ('T', 'Meintjes y Morgan (1990): artículo'),
    'g00272': ('H', 'Kearfott y Novoa (1990), INTBIS: paquete de software con su colección de problemas de prueba'),
    'g00277': ('H', 'Dembo (1976): colección de problemas de prueba de programación geométrica'),
    'g00281': ('T', 'Ratschek y Rokne (1993): artículo'),
    'g00295': ('T', 'Schweiger y Floudas (1998): artículo'),
    'g00451': ('H', 'Trefethen (2002), Hundred-dollar, Hundred-digit Challenge: colección de 10 problemas'),
}


def key_class(k):
    return KEY_CLASS.get(k, ('T', 'sin clasificar: se vincula por prudencia'))[0]


# ---------------- conjuntos de prueba homogéneos sin referencia propia en MINLPLib ----------------
def testset(name, source):
    """Subconjuntos del libro de BARON cuya clase de problema es única (todas QP con restricciones lineales):
    iqp (columna source del CSV «BARONBOOK(iqp/...)») y glmp (programas multiplicativos lineales, st_glmp_*)."""
    if source.startswith('BARONBOOK(iqp/'): return 'st_iqp'
    if name.startswith('st_glmp_'): return 'st_glmp'
    return None


# nombres legibles de algunos componentes (solo etiqueta; no cambia la partición)
NODE_LABEL = {'SET:st_iqp': 'st_iqp', 'SET:st_glmp': 'st_glmp', 'REF:g00434': 'st_concave',
              'REF:AlfakiHaugland2013': 'pooling', 'REF:Kallrath2009': 'kall', 'REF:SchweidtmannMitsos2019': 'ann',
              'REF:HijaziCoffrinVanHentenryck2013': 'powerflow'}

# ---------------- adjudicación de señales de «mismo modelo» (leyendo los dos modelos) ----------------
# Señales (f53a_families.py): 'optimo' = primalbound de MINLPLib (≠ 0) dentro del intervalo de referencia de una
# instancia usada (tolerancia relativa 1e-6, sin límite de tamaño); 'constantes' = índice de Jaccard ≥ 0,25 y ≥ 5
# constantes distintivas comunes entre el modelo GAMS de la candidata y el archivo usado (.nl de COCONUT o .bch).
# 'vincular' une la candidata a las instancias señaladas; 'no' descarta la señal. Toda señal debe estar aquí.
ADJ = {
    ('alkylation', 'optimo'): ('vincular', 'proceso de alquilación de HS114 (Bracken-McCormick): mismas 10 variables, mismas ecuaciones con tolerancias 0,99/1,0101 y el mismo objetivo, en forma de maximización'),
    ('alkylation', 'constantes'): ('vincular', 'mismo modelo de alquilación que hs114, process y alkyl/alkylbis (32 de 42 constantes comunes con hs114)'),
    ('st_e05', 'optimo'): ('vincular', 'red de tres intercambiadores de HS106 (ex3_1_1, ex7_2_3) con variables eliminadas: mismas ecuaciones de balance y el mismo óptimo 7049,2493'),
    ('st_fp8', 'optimo'): ('vincular', 'problema de prueba 8 de Floudas y Pardalos = ex2_1_8: mismo óptimo 15639 y 31 de 31 constantes comunes'),
    ('st_fp8', 'constantes'): ('vincular', 'ex2_1_8: 31 de 31 constantes comunes'),
    ('st_fp7e', 'constantes'): ('vincular', 'misma matriz de restricciones que ex2_1_7 (también lo detecta la comparación de texto)'),
    ('st_e34', 'constantes'): ('vincular', 'HS95 (hs095 en COCONUT): las mismas 46 constantes, las mismas cotas y el mismo óptimo 0,0156195'),
    ('st_robot', 'constantes'): ('vincular', 'cinemática del robot de Tsai y Morgan = ex14_1_6 (mismas ecuaciones; ex14_1_6 minimiza la holgura)'),
    ('knp4-24', 'optimo'): ('no', 'óptimo 1 (entero pequeño); número de contacto frente a problemas de autovalores y binivel: modelos distintos'),
    ('pointpack04', 'optimo'): ('no', 'óptimo 1 (entero pequeño); empaquetamiento de puntos frente a problemas de autovalores y binivel'),
    ('st_bpk1', 'optimo'): ('no', 'óptimo -13: programa bilineal disjunto de 4 variables; ex9_1_1 es un binivel distinto (Clark y Westerberg) con otras restricciones'),
    ('st_glmp_kk90', 'optimo'): ('no', 'óptimo 3: programa multiplicativo lineal; ex8_1_3 es Goldstein-Price y exbaron otro problema de 2 variables'),
    ('st_glmp_ss2', 'optimo'): ('no', 'óptimo 3: programa multiplicativo lineal; ex8_1_3 es Goldstein-Price y exbaron otro problema de 2 variables'),
}

# Señales entre dos candidatas de componentes distintas (mismas reglas: óptimo ≠ 0 igual con tolerancia relativa
# 1e-6, o Jaccard ≥ 0,25 con ≥ 5 constantes comunes). Clave: par ordenado alfabéticamente.
ADJ_CC = {
    ('knp4-24', 'pointpack04'): ('no', 'óptimo 1 (entero pequeño): número de contacto en 4D frente a empaquetamiento de 4 puntos en el cuadrado'),
    ('st_bpv1', 'st_glmp_fp1'): ('no', 'óptimo 10: programa bilineal x1*x3+x2*x4 con 4 restricciones lineales frente a producto de dos formas lineales con otras 6 restricciones'),
}

# ---------------- grupos de reformulación de MINLPLib (un representante por grupo, como F5-2a) ----------------
def group(n):
    s = re.sub(r'[_\-](exp|tanh|pl)$', '', n)            # activación de las redes; formulación _pl de orth
    s = re.sub(r'^(pooling_.*\d)(pq|stp|tp)$', r'\1', s)  # formulaciones p-q, tp, stp del mismo pooling
    s = re.sub(r'-(full|red)(\d+)$', r'-\2', s)           # kriging completo o reducido
    s = re.sub(r'^(powerflow\d+)[pr]$', r'\1', s)         # coordenadas polares o rectangulares
    s = re.sub(r'^(wastewater\d+)m\d$', r'\1', s)         # modelos M1 y M2 del mismo ejemplo
    return s


def suffixed(n):
    return group(n) != n


def sha(n):
    return hashlib.sha256((n + '.nl').encode()).hexdigest()


def holdout_key(fam):
    return hashlib.sha256(('F5-3|holdout|' + fam).encode()).hexdigest()


def g2_key(n):
    return hashlib.sha256(('F5-3|g2|' + n).encode()).hexdigest()


# ---------------- análisis conjunto: vínculos entre fuentes dentro del E/H congelado de F5-2 ----------------
# Encontrados con la misma comparación de constantes (f53a_families.py, §E) y confirmados leyendo los modelos.
# Las listas F52_E/F52_H NO se modifican; solo cambia la etiqueta de familia en el cómputo conjunto.
JOINT_E_MERGE = {
    'process': ('hs114', 'process (GLOBALLib) y hs114 (COCONUT): el mismo proceso de alquilación, mismo objetivo; process con igualdades, HS114 con tolerancias ±1 %'),
    'hs102': ('hs101', 'HS101-HS103: la misma función con otro parámetro (variantes de datos)'),
    'hs103': ('hs101', 'HS101-HS103: la misma función con otro parámetro (variantes de datos)'),
}


def s1(n, fam):
    """«hs y st_e unidas» (análogo de la regla secundaria de F5-2, como en F5-3v)."""
    if re.match(r'^hs\d', n): return 'hs'
    if re.match(r'^st_e\d+$', n): return 'st_e'
    return fam
