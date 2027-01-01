# -*- coding: utf-8 -*-
"""Lance un ou plusieurs scripts dans venv_ankadivory, en arriere-plan (appel depuis QGIS)."""
import os, subprocess
P = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI"
def run(log, *scripts):
    V = os.path.join(P, '23_Python_Scripts'); py = os.path.join(V, 'venv_ankadivory', 'Scripts', 'python.exe')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('PYTHON', 'GDAL', 'PROJ', 'QGIS', 'QT', 'SSL'))}; env['PYTHONUTF8'] = '1'
    cmd = ' && '.join(f'"{py}" "{V}\\{s}"' for s in scripts)
    subprocess.Popen(f'cmd /c "{cmd} & echo FIN"', env=env, stdout=open(os.path.join(P, '24_Processing_Parameters', log), 'w'), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=0x08000000)
