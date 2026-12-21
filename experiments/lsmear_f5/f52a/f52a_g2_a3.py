"""F5-2a, enmienda A3: clasificación de los resultados de G2 (PREREG_F5-2a.md, «Enmienda A3»).

No vuelve a correr nada ni modifica el registro original de G2 (g2_report.txt, g2.csv, g2_*_s1_t60.tsv). Lee:
- results/f52a/g2.csv: resultado original de G2 por instancia;
- results/f52a/validation.csv: V-a, V-b y V-c de las 4 compartidas (tolerancias sin cambios);
- results/f52a/g2_a3_cert.tsv: certificado del modelo fuente (f52a_source_cert.py) de las instancias que fallaron.

Clasifica cada instancia compartida:
- PASA: el criterio original de G2 se cumple (los intervalos se cortan).
- EC, error de conversión: la instancia no está VALIDADA (V-a, V-b o V-c). Detiene.
- DF, defecto demostrado del modelo fuente:
  - VALIDADA;
  - con certificado de infactibilidad obtenido solo del texto del .nl, con aritmética exacta;
  - y la corrida de V1 sobre el .bch convertido termina INFEASIBLE, coherente con el certificado.
  Se excluye y se documenta, sin corregir el modelo.
- IN, incompatibilidad no explicada: cualquier otro fallo. Detiene.

G2-A3 PASA si no hay EC ni IN y al menos 2 de las 4 cumplen el criterio original de G2 (validación de extremo a
extremo mínima). Escribe results/f52a/g2_a3_report.txt (primera línea 'G2-A3: PASA' o 'G2-A3: FALLA') y g2_a3.csv.

usage (from experiments/):  python3 -I lsmear_f5/f52a/f52a_g2_a3.py
"""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..', 'results', 'f52a')
MIN_PASS = 2

g2 = {r['inst']: r for r in csv.DictReader(open(os.path.join(R, 'g2.csv')))}
val = {r['inst']: r for r in csv.DictReader(open(os.path.join(R, 'validation.csv')))}
cert = {}
p = os.path.join(R, 'g2_a3_cert.tsv')
if os.path.exists(p):
    for r in csv.DictReader(open(p), delimiter='\t'):
        if not r['constraint']: cert[r['inst']] = r
assert len(g2) == 4

rows = []
for n in sorted(g2):
    r = g2[n]; ok = r['ok'] == 'True'
    validated = val[n]['validated'] == 'True'
    c = cert.get(n, {}).get('status', 'sin evaluar')
    if ok: cls, why = 'PASA', 'el criterio original de G2 se cumple'
    elif not validated: cls, why = 'EC', 'error de conversión: la instancia no está VALIDADA (V-a, V-b o V-c)'
    elif c == 'CERTIFICADO' and r['conv_status'] == 'INFEASIBLE':
        cls, why = 'DF', ('defecto demostrado del modelo fuente: certificado de infactibilidad del texto del .nl '
                          '(aritmética exacta) y V1 sobre el .bch convertido termina INFEASIBLE')
    else: cls, why = 'IN', f'incompatibilidad no explicada (certificado: {c}; estado convertido: {r["conv_status"]})'
    rows.append(dict(inst=n, g2_original='ok' if ok else 'FALLA', validated=validated, certificate=c,
                     conv_status=r['conv_status'], orig_status=r['orig_status'], clase=cls, motivo=why))
npass = sum(r['clase'] == 'PASA' for r in rows)
stop = [r for r in rows if r['clase'] in ('EC', 'IN')]
passed = not stop and npass >= MIN_PASS
with open(os.path.join(R, 'g2_a3.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
L = [f"G2-A3: {'PASA' if passed else 'FALLA'}",
     '# F5-2a G2 reclasificado con la enmienda A3. El registro original (g2_report.txt: G2: FALLA) se conserva.',
     f'# instancias que cumplen el criterio original: {npass} de 4 (mínimo {MIN_PASS}); EC o IN: {len(stop)}']
L += [f"{r['inst']}: {r['clase']}; {r['motivo']}" for r in rows]
L.append('DF se excluye de toda la población, con su certificado (g2_a3_cert.tsv); el modelo fuente no se corrige.')
open(os.path.join(R, 'g2_a3_report.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
