# ElectroControl
Prototipo académico ficticio de Clemente Eduardo Cardiel Ramírez.
## Ejecutar
1. Instala Python 3.10 o superior.
2. Abre una terminal en la carpeta ElectroControl y ejecuta `python app.py` (en Windows también funciona `py app.py`).
3. Abre http://127.0.0.1:8000 en el navegador.
4. Registra un activo, crea una orden, cambia su estado y filtra la lista.
5. Para finalizar, presiona Ctrl+C en la terminal.
La base SQLite se genera al iniciar con datos ficticios. No requiere instalación de bibliotecas.
## Pruebas
Ejecuta `python -m unittest -v`. El archivo pruebas.txt conserva los resultados de la ejecución.
## Alcance
Uso local de un solo operador. No incluye autenticación, acceso remoto ni integración con sistemas eléctricos reales. No debe usarse como sistema de producción.
