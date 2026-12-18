"""ElectroControl: prototipo académico local, sin dependencias externas."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import sqlite3, html, datetime, os
DB = Path(os.environ.get("ELECTRO_DB", Path(__file__).with_name("electrocontrol.db")))
STATES = ("Pendiente", "En proceso", "Completada")
PRIORITIES = ("Baja", "Media", "Alta")
def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c
def init(seed=True):
    with connect() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS activos(id INTEGER PRIMARY KEY, codigo TEXT UNIQUE NOT NULL, nombre TEXT NOT NULL, ubicacion TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ordenes(id INTEGER PRIMARY KEY, activo_id INTEGER NOT NULL REFERENCES activos(id), descripcion TEXT NOT NULL, fecha TEXT NOT NULL, prioridad TEXT NOT NULL CHECK(prioridad IN ('Baja','Media','Alta')), estado TEXT NOT NULL DEFAULT 'Pendiente' CHECK(estado IN ('Pendiente','En proceso','Completada')));""")
        if seed and not c.execute("SELECT 1 FROM activos LIMIT 1").fetchone():
            c.executemany("INSERT INTO activos(codigo,nombre,ubicacion) VALUES(?,?,?)",[("EL-001","Tablero principal","Edificio A"),("EL-002","Banco de capacitores","Edificio B"),("EL-003","Sistema de iluminación","Almacén")])
            ids={r["codigo"]:r["id"] for r in c.execute("SELECT * FROM activos")}
            c.executemany("INSERT INTO ordenes(activo_id,descripcion,fecha,prioridad,estado) VALUES(?,?,?,?,?)",[(ids["EL-001"],"Inspección programada","2026-12-16","Alta","Pendiente"),(ids["EL-002"],"Revisión visual","2026-12-19","Media","En proceso"),(ids["EL-003"],"Verificación de luminarias","2026-12-15","Baja","Completada")])
def value(data,key):
    s=data.get(key,"").strip()
    if not s or len(s)>180: raise ValueError("Completa los campos obligatorios (máximo 180 caracteres).")
    return s
def add_asset(data):
    with connect() as c:
        c.execute("INSERT INTO activos(codigo,nombre,ubicacion) VALUES(?,?,?)",(value(data,"codigo").upper(),value(data,"nombre"),value(data,"ubicacion")))
def add_order(data):
    date=value(data,"fecha"); datetime.date.fromisoformat(date)
    priority=value(data,"prioridad")
    if priority not in PRIORITIES: raise ValueError("Prioridad inválida.")
    with connect() as c:
        c.execute("INSERT INTO ordenes(activo_id,descripcion,fecha,prioridad) VALUES(?,?,?,?)",(int(value(data,"activo_id")),value(data,"descripcion"),date,priority))
def update_order(data):
    status=value(data,"estado")
    if status not in STATES: raise ValueError("Estado inválido.")
    with connect() as c:
        if c.execute("UPDATE ordenes SET estado=? WHERE id=?",(status,int(value(data,"id")))).rowcount!=1: raise ValueError("Orden inexistente.")
def e(v): return html.escape(str(v),quote=True)
def dashboard(q="", state="", error=""):
    with connect() as c:
        assets=c.execute("SELECT * FROM activos ORDER BY codigo").fetchall()
        all_orders=c.execute("SELECT o.*,a.codigo,a.nombre FROM ordenes o JOIN activos a ON a.id=o.activo_id ORDER BY fecha,id").fetchall()
    orders=[r for r in all_orders if (not state or r["estado"]==state) and q.lower() in (" ".join(str(r[k]) for k in ("codigo","nombre","descripcion"))).lower()]
    today=datetime.date.today().isoformat()
    overdue=sum(r["fecha"]<today and r["estado"]!="Completada" for r in all_orders)
    status_counts=[sum(r["estado"]==s for r in all_orders) for s in STATES]
    opts=lambda items,selected="": "".join(f'<option {"selected" if x==selected else ""}>{e(x)}</option>' for x in items)
    assetopts="".join(f'<option value="{r["id"]}">{e(r["codigo"])} · {e(r["nombre"])}</option>' for r in assets)
    rows="".join(f'<tr><td><strong>OM-{r["id"]:03}</strong><small>{e(r["codigo"])} · {e(r["nombre"])}</small></td><td>{e(r["descripcion"])}</td><td>{e(r["fecha"])}</td><td><span class="priority {e(r["prioridad"])}">{e(r["prioridad"])}</span></td><td><form class="inline" action="/estado" method="post"><input type="hidden" name="id" value="{r["id"]}"><select name="estado">{opts(STATES,r["estado"])}</select><button>Guardar</button></form></td></tr>' for r in orders)
    assets_html="".join(f'<tr><td>{e(r["codigo"])}</td><td>{e(r["nombre"])}</td><td>{e(r["ubicacion"])}</td></tr>' for r in assets)
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ElectroControl</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f6f9;color:#183346;font:15px Arial,sans-serif}}header{{background:#102c3d;color:white;padding:20px 6%;display:flex;justify-content:space-between;align-items:center}}header strong{{font-size:24px}}header span{{color:#bfe8e1}}main{{max-width:1200px;margin:auto;padding:30px 24px}}h1{{font-size:30px;margin:0 0 8px}}h2{{font-size:19px;margin:0 0 16px}}p{{color:#536575}}.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:24px 0}}.stat,section{{background:white;border:1px solid #dbe4eb;border-radius:12px;padding:20px}}.stat b{{display:block;font-size:32px;margin:9px 0 0;color:#126b68}}.stat:last-child b{{color:#ac3d36}}.forms{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:18px 0}}label{{display:block;font-size:13px;font-weight:bold;margin:8px 0 4px}}input,select,button{{padding:9px 10px;font:inherit;border:1px solid #b7c7d1;border-radius:6px;background:white;color:#183346}}input,select{{width:100%}}button{{background:#126b68;color:white;border:none;cursor:pointer;font-weight:bold}}form button{{margin-top:10px}}.inline,.filter{{display:flex;gap:8px;align-items:center}}.inline button,.filter button{{margin:0}}.filter{{margin-bottom:14px}}.filter input{{flex:1}}.filter select{{width:170px}}table{{border-collapse:collapse;width:100%;text-align:left}}td,th{{border-bottom:1px solid #e3e9ee;padding:12px 8px}}th{{font-size:12px;text-transform:uppercase;color:#596d7c}}small{{display:block;color:#627380;margin-top:5px}}.priority{{border-radius:5px;padding:4px 8px;background:#e6f2f0}}.Alta{{background:#fbe2de;color:#9b342c}}.Media{{background:#fff1cf;color:#795211}}.error{{background:#ffe7e4;padding:14px;border-radius:6px;color:#8e2921}}.scroll{{overflow:auto}}footer{{padding:12px;text-align:center;color:#687a88}}@media(max-width:700px){{.stats,.forms{{grid-template-columns:1fr 1fr}}.forms{{grid-template-columns:1fr}}header span{{display:none}}}}
</style></head><body><header><strong>⚡ ElectroControl</strong><span>Gestión de mantenimiento eléctrico</span></header><main>
<h1>Panel de mantenimiento</h1><p>Consulta activos y administra órdenes preventivas. Datos de demostración ficticios.</p>{f'<div class="error">{e(error)}</div>' if error else ''}
<div class="stats">{''.join(f'<div class="stat">{e(s)}<b>{n}</b></div>' for s,n in zip((*STATES,"Vencidas"),(*status_counts,overdue)))}</div>
<section><h2>Órdenes de mantenimiento</h2><form class="filter" action="/" method="get"><input name="q" value="{e(q)}" placeholder="Buscar activo u orden" aria-label="Buscar"><select name="estado" aria-label="Filtrar estado"><option value="">Todos los estados</option>{opts(STATES,state)}</select><button>Filtrar</button></form><div class="scroll"><table><thead><tr><th>Orden / activo</th><th>Actividad</th><th>Fecha</th><th>Prioridad</th><th>Estado</th></tr></thead><tbody>{rows or '<tr><td colspan="5">No hay órdenes que coincidan.</td></tr>'}</tbody></table></div></section>
<div class="forms"><section><h2>Registrar activo</h2><form action="/activo" method="post"><label>Código<input name="codigo" required maxlength="180" placeholder="EL-004"></label><label>Nombre<input name="nombre" required maxlength="180"></label><label>Ubicación<input name="ubicacion" required maxlength="180"></label><button>Registrar activo</button></form></section>
<section><h2>Nueva orden</h2><form action="/orden" method="post"><label>Activo<select name="activo_id" required>{assetopts}</select></label><label>Descripción<input name="descripcion" required maxlength="180"></label><label>Fecha programada<input type="date" name="fecha" required></label><label>Prioridad<select name="prioridad">{opts(PRIORITIES,"Media")}</select></label><button>Crear orden</button></form></section></div>
<section><h2>Catálogo de activos</h2><div class="scroll"><table><thead><tr><th>Código</th><th>Nombre</th><th>Ubicación</th></tr></thead><tbody>{assets_html}</tbody></table></div></section></main><footer>Prototipo académico local · ElectroControl</footer></body></html>'''
class Handler(BaseHTTPRequestHandler):
    def send_page(self,body,status=200):
        self.send_response(status); self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body.encode())
    def do_GET(self):
        u=urlparse(self.path)
        if u.path!="/": return self.send_page("No encontrado",404)
        query=parse_qs(u.query); self.send_page(dashboard(query.get("q",[""])[0],query.get("estado",[""])[0]))
    def do_POST(self):
        actions={"/activo":add_asset,"/orden":add_order,"/estado":update_order}
        if self.path not in actions: return self.send_page("No encontrado",404)
        try:
            n=int(self.headers.get("Content-Length",0))
            if not 0<n<=8192: raise ValueError("Solicitud inválida.")
            data={k:v[0] for k,v in parse_qs(self.rfile.read(n).decode(),keep_blank_values=True).items()}
            actions[self.path](data)
        except (ValueError,sqlite3.IntegrityError) as ex:
            return self.send_page(dashboard(error="Datos inválidos, código duplicado o activo inexistente. Revisa los campos."),400)
        self.send_response(303); self.send_header("Location","/"); self.end_headers()
if __name__=="__main__":
    init(); print("Abre http://127.0.0.1:8000",flush=True)
    ThreadingHTTPServer(("127.0.0.1",8000),Handler).serve_forever()
