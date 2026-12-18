import unittest, tempfile, pathlib, sqlite3
import app
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); app.DB=pathlib.Path(self.tmp.name)/"test.db"; app.init(False)
        self.asset={"codigo":"EL-010","nombre":"Tablero","ubicacion":"Nave A"}
        self.order={"activo_id":"1","descripcion":"Inspección","fecha":"2026-12-18","prioridad":"Alta"}
    def tearDown(self): self.tmp.cleanup()
    def test_01_registro_activo(self):
        app.add_asset(self.asset); self.assertIn("EL-010",app.dashboard())
    def test_02_duplicado(self):
        app.add_asset(self.asset)
        with self.assertRaises(sqlite3.IntegrityError): app.add_asset(self.asset)
    def test_03_campo_vacio(self):
        with self.assertRaises(ValueError): app.add_asset(dict(self.asset,nombre=" "))
    def test_04_crear_orden(self):
        app.add_asset(self.asset); app.add_order(self.order)
        self.assertIn("Inspección",app.dashboard())
    def test_05_activo_inexistente(self):
        with self.assertRaises(sqlite3.IntegrityError): app.add_order(self.order)
    def test_06_fecha_invalida(self):
        app.add_asset(self.asset)
        with self.assertRaises(ValueError): app.add_order(dict(self.order,fecha="2026-02-30"))
    def test_07_actualizar(self):
        app.add_asset(self.asset); app.add_order(self.order); app.update_order({"id":"1","estado":"Completada"})
        with app.connect() as c: self.assertEqual(c.execute("SELECT estado FROM ordenes").fetchone()[0],"Completada")
    def test_08_filtrar(self):
        app.add_asset(self.asset); app.add_order(self.order)
        self.assertIn("No hay órdenes",app.dashboard(state="Completada")); self.assertIn("Inspección",app.dashboard(q="tablero"))
    def test_09_persistencia(self):
        app.add_asset(self.asset); app.add_order(self.order); app.init(False)
        with app.connect() as c: self.assertEqual(c.execute("SELECT COUNT(*) FROM ordenes").fetchone()[0],1)
    def test_10_escape(self):
        app.add_asset(dict(self.asset,nombre="<script>alert(1)</script>"))
        self.assertIn("&lt;script&gt;",app.dashboard()); self.assertNotIn("<script>",app.dashboard())
    def test_11_estado_invalido(self):
        app.add_asset(self.asset); app.add_order(self.order)
        with self.assertRaises(ValueError): app.update_order({"id":"1","estado":"Otro"})
    def test_12_vencidas(self):
        app.add_asset(self.asset); app.add_order(dict(self.order,fecha="2000-01-01"))
        self.assertIn("Vencidas<b>1</b>",app.dashboard())
if __name__=="__main__": unittest.main(verbosity=2)
