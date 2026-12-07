# Metro CDMX: simulación por escenarios y MDS

```
python simular.py --R 300 --seed 2026 --out salida   # 3 horarios: matrices deterministas y estocásticas + red.json
python verificar.py salida                           # D = S + K, MDS de S (SMACOF y clásico), asimetría, figuras
```

- `config.json`: todos los supuestos (velocidad, parada, penalizaciones convexas, lluvia, intervalos, periodos).
- `simular.py`: escenarios (periodo, demanda, lluvia, sigma por línea, cierres); modo determinista y estocástico.
  Nodo = (estación, línea, sentido de marcha). c = qué tan lleno llega el tren.
- `superficie.py`: tipo de trazo por tramo (subterráneo, superficie, elevado) para la lluvia; por verificar.
- `interestaciones_stc.py`, `afluencia_estacion_stc.py`, `afluencia_stc.py`: datos oficiales del STC.
- `web/`: página interactiva (`index.html`, `motor.js`, `red.json`). `motor.js` replica el modo determinista;
  verificado contra Python con diferencia máxima ~1e-14 min en 7 escenarios.
