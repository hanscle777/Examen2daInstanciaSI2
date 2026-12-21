# -*- coding: utf-8 -*-
"""
Generador de diagramas ICONIX/UML 2.5.1 para CU43 (reuniones de obra) y
CU44 (planes de cuotas y cobros).

Emite, por cada CU y tipo (robustez, clases, secuencia, comunicacion):
  - <tipo>.puml
  - <tipo>.drawio

Las coordenadas draw.io son manuales y no se solapan; PlantUML usa auto-layout.
Los nombres de funciones de repositorio provienen del codigo real del backend.
"""
import os
import xml.etree.ElementTree as ET
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "diagramas")
CU43 = os.path.join(OUT, "cu43_reuniones_obra")
CU44 = os.path.join(OUT, "cu44_planes_pago")

# ----------------------------------------------------------------------------
# Estilos draw.io
# ----------------------------------------------------------------------------
S_ACTOR = ("shape=umlActor;whiteSpace=wrap;html=1;strokeColor=#167d91;"
           "fillColor=none;fontSize=14;verticalLabelPosition=bottom;"
           "verticalAlign=top;")
S_BOUND = ("shape=umlBoundary;fillColor=#C4E7E9;strokeColor=#345C72;"
           "strokeWidth=1.5;whiteSpace=wrap;html=1;")
S_CTRL = ("shape=umlControl;fillColor=#F8DDA4;strokeColor=#345C72;"
          "strokeWidth=1.5;whiteSpace=wrap;html=1;")
S_ENT = ("shape=umlEntity;fillColor=#D6E8D5;strokeColor=#345C72;"
         "strokeWidth=1.5;whiteSpace=wrap;html=1;")
S_TEXT = ("text;html=1;align=center;verticalAlign=top;fontSize=14;"
          "fontFamily=Arial;whiteSpace=wrap;spacing=8;")
S_COMM_BOUND = ("ellipse;whiteSpace=wrap;html=1;strokeColor=#167d91;"
                "strokeWidth=3;fillColor=#e7f8fa;fontSize=13;")
S_COMM_CTRL = ("ellipse;whiteSpace=wrap;html=1;strokeColor=#b45309;"
               "strokeWidth=3;fillColor=#fef3c7;fontSize=13;")
S_COMM_ENT = ("ellipse;whiteSpace=wrap;html=1;strokeColor=#047857;"
              "strokeWidth=3;fillColor=#d1fae5;fontSize=13;")
S_CLASS_B = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#d5e8d4;"
             "strokeColor=#82b366;align=left;verticalAlign=top;fontSize=12;")
S_CLASS_C = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#ffe6cc;"
             "strokeColor=#d79b00;align=left;verticalAlign=top;fontSize=12;")
S_CLASS_E = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#dae8fc;"
             "strokeColor=#6c8ebf;align=left;verticalAlign=top;fontSize=12;")
S_LINK = ("edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=none;"
          "strokeColor=#64748b;fontSize=12;labelBackgroundColor=#FFFFFF;")
S_ARROW = ("edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;"
           "endFill=1;strokeColor=#334155;fontSize=12;"
           "labelBackgroundColor=#FFFFFF;")
S_DASH = ("edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=open;"
          "dashed=1;strokeColor=#64748b;fontSize=12;labelBackgroundColor=#FFFFFF;")
S_LIFELINE = ("endArrow=none;dashed=1;html=1;strokeColor=#94a3b8;")
S_HEADER = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#e7f8fa;"
            "strokeColor=#167d91;fontSize=12;")
S_HIDDEN = "rounded=0;html=1;fillColor=none;strokeColor=none;opacity=0;"
S_TITLE = ("text;html=1;align=left;verticalAlign=middle;fontSize=22;"
           "fontStyle=1;strokeColor=none;fillColor=none;")
S_GROUP = ("text;html=1;align=left;verticalAlign=middle;fontSize=13;"
           "fontStyle=1;strokeColor=none;fillColor=none;fontColor=#334155;")


def _esc(value):
    return "" if value is None else str(value)


def write_drawio(path, diagram_id, name, nodes, edges, max_x, max_y):
    """nodes: dict(id,label,style,x,y,w,h); edges: dict(id,label,style,source,target)."""
    mxfile = ET.Element("mxfile", {
        "host": "app.diagrams.net", "type": "device"})
    diagram = ET.SubElement(mxfile, "diagram", {"id": diagram_id, "name": name})
    model = ET.SubElement(diagram, "mxGraphModel", {
        "dx": str(max_x + 100), "dy": str(max_y + 100),
        "grid": "1", "gridSize": "10", "page": "1", "pageScale": "1",
        "pageWidth": str(max_x + 120), "pageHeight": str(max_y + 120),
        "math": "0", "shadow": "0"})
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
    for n in nodes:
        kind = n.get("kind")
        if kind == "title":
            cell = ET.SubElement(root, "mxCell", {
                "id": n["id"], "value": _esc(n["label"]), "style": n["style"],
                "vertex": "1", "parent": "1"})
            ET.SubElement(cell, "mxGeometry", {
                "x": str(n["x"]), "y": str(n["y"]),
                "width": str(n["w"]), "height": str(n["h"]),
                "as": "geometry"})
        elif kind == "symbol":
            cell = ET.SubElement(root, "mxCell", {
                "id": n["id"], "value": "", "style": n["style"],
                "vertex": "1", "parent": "1"})
            ET.SubElement(cell, "mxGeometry", {
                "x": str(n["x"]), "y": str(n["y"]),
                "width": str(n["w"]), "height": str(n["h"]),
                "as": "geometry"})
            label_w = n.get("label_w", max(n["w"] + 120, 220))
            label_x = n["x"] - (label_w - n["w"]) // 2
            label_x = max(label_x, 10)
            label_y = n["y"] + n["h"] + 10
            label = ET.SubElement(root, "mxCell", {
                "id": n["id"] + "_label", "value": _esc(n["label"]),
                "style": S_TEXT, "vertex": "1", "parent": "1"})
            ET.SubElement(label, "mxGeometry", {
                "x": str(label_x), "y": str(label_y),
                "width": str(label_w), "height": "55",
                "as": "geometry"})
        else:
            cell = ET.SubElement(root, "mxCell", {
                "id": n["id"], "value": _esc(n["label"]), "style": n["style"],
                "vertex": "1", "parent": "1"})
            ET.SubElement(cell, "mxGeometry", {
                "x": str(n["x"]), "y": str(n["y"]),
                "width": str(n["w"]), "height": str(n["h"]),
                "as": "geometry"})
    for e in edges:
        cell = ET.SubElement(root, "mxCell", {
            "id": e["id"], "value": _esc(e.get("label", "")),
            "style": e["style"], "edge": "1", "parent": "1",
            "source": e["source"], "target": e["target"]})
        ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
    ET.indent(mxfile, space="  ")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("<?xml version='1.0' encoding='utf-8'?>\n")
        fh.write(ET.tostring(mxfile, encoding="unicode"))
        fh.write("\n")
    encoded_path = os.path.splitext(path)[0] + "_encoded.txt"
    encoded_model = ET.tostring(model, encoding="unicode")
    with open(encoded_path, "w", encoding="utf-8") as fh:
        fh.write(quote(encoded_model, safe=""))


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


DOCS = {}


def _record(key, kind, rows):
    """rows: (id, origen, destino, etiqueta, detalle)."""
    DOCS.setdefault(key, []).append((kind, rows))


def _csv(cols):
    out = []
    for value in cols:
        text = "" if value is None else str(value)
        if any(ch in text for ch in ',"\n'):
            text = '"' + text.replace('"', '""') + '"'
        out.append(text)
    return ",".join(out)


def write_docs(key, folder):
    entries = DOCS.get(key, [])
    matriz = ["tipo,id,origen,destino,etiqueta,detalle,grado"]
    messages = ["numero,origen,destino,mensaje,grado"]
    for kind, rows in entries:
        if kind == "comunicacion":
            for ident, origen, destino, etiqueta, _ in rows:
                messages.append(_csv([ident, origen, destino, etiqueta,
                                      "CONFIRMADO"]))
        else:
            for ident, origen, destino, etiqueta, detalle in rows:
                matriz.append(_csv([kind, ident, origen, destino, etiqueta,
                                    detalle, "CONFIRMADO"]))
    write_text(os.path.join(folder, "matriz.csv"), "\n".join(matriz) + "\n")
    write_text(os.path.join(folder, "messages.csv"),
               "\n".join(messages) + "\n")


# ============================================================================
# CU43 - ROBUSTEZ
# ============================================================================
def cu43_robustez():
    nodes = [
        {"id": "title", "label": "CU43 - Gestionar reuniones y minutas de obra | Robustez ICONIX",
         "style": S_TITLE, "kind": "title", "x": 30, "y": 20, "w": 1050, "h": 65},
        {"id": "a1", "label": "Jefe de Obra / Supervisor", "style": S_ACTOR,
         "kind": "symbol", "x": 70, "y": 430, "w": 65, "h": 103, "label_w": 260},
        {"id": "b1", "label": "Bandeja de reuniones", "style": S_BOUND,
         "kind": "symbol", "x": 390, "y": 180, "w": 70, "h": 70, "label_w": 300},
        {"id": "b2", "label": "Formulario de reunion", "style": S_BOUND,
         "kind": "symbol", "x": 390, "y": 390, "w": 70, "h": 70, "label_w": 300},
        {"id": "b3", "label": "Detalle de minuta", "style": S_BOUND,
         "kind": "symbol", "x": 390, "y": 600, "w": 70, "h": 70, "label_w": 300},
        {"id": "c1", "label": "Consulta de reuniones", "style": S_CTRL,
         "kind": "symbol", "x": 730, "y": 180, "w": 70, "h": 70, "label_w": 300},
        {"id": "c2", "label": "Gestion de reuniones", "style": S_CTRL,
         "kind": "symbol", "x": 730, "y": 500, "w": 70, "h": 70, "label_w": 300},
        {"id": "e1", "label": "Reunion de obra", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 130, "w": 70, "h": 70, "label_w": 300},
        {"id": "e2", "label": "Obra", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 310, "w": 70, "h": 70, "label_w": 300},
        {"id": "e3", "label": "Usuario", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 490, "w": 70, "h": 70, "label_w": 300},
        {"id": "e4", "label": "Bitacora", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 670, "w": 70, "h": 70, "label_w": 300},
    ]
    links = [
        ("l1", "Filtrar reuniones", "a1", "b1"),
        ("l2", "Registrar / editar", "a1", "b2"),
        ("l3", "Ver minuta", "a1", "b3"),
        ("l4", "listarReuniones(filtros)", "b1", "c1"),
        ("l5", "obtenerReunion(id)", "b3", "c1"),
        ("l6", "registrarReunion(datos)", "b2", "c2"),
        ("l7", "actualizarReunion(id, datos)", "b2", "c2"),
        ("l8", "cambiarEstado(id, estado)", "b3", "c2"),
        ("l9", "listar_reuniones()", "c1", "e1"),
        ("l10", "obtener_reunion_por_id()", "c1", "e1"),
        ("l11", "obtener_obra_con_empresa()", "c1", "e2"),
        ("l12", "obtener_obra_con_empresa()", "c2", "e2"),
        ("l13", "generar_codigo_reunion()", "c2", "e1"),
        ("l14", "crear_reunion()", "c2", "e1"),
        ("l15", "actualizar_reunion()", "c2", "e1"),
        ("l16", "cambiar_estado_reunion()", "c2", "e1"),
        ("l17", "obtener_reunion_por_id()", "c2", "e1"),
        ("l18", "validar_usuario_cierre()", "c2", "e3"),
        ("l19", "registrar_bitacora()", "c2", "e4"),
    ]
    edges = [{"id": i, "label": lab, "style": S_LINK, "source": s, "target": t}
             for i, lab, s, t in links]
    _record("cu43", "robustez", [(i, s, t, lab, "") for i, lab, s, t in links])
    write_drawio(os.path.join(CU43, "robustez.drawio"), "cu43-robustez",
                 "CU43 Robustez", nodes, edges, 1140, 800)

    puml = ["@startuml", "title CU43 - Gestionar reuniones y minutas de obra (robustez)",
            "left to right direction", "skinparam shadowing false",
            "skinparam linetype ortho", "skinparam backgroundColor white",
            "skinparam actorStyle stickman",
            'actor "Jefe de Obra / Supervisor" as a1',
            'boundary "Bandeja de reuniones" as b1',
            'boundary "Formulario de reunion" as b2',
            'boundary "Detalle de minuta" as b3',
            'control "Consulta de reuniones" as c1',
            'control "Gestion de reuniones" as c2',
            'entity "Reunion de obra" as e1',
            'entity "Obra" as e2',
            'entity "Usuario" as e3',
            'entity "Bitacora" as e4']
    for _, lab, s, t in links:
        puml.append(f"{s} -- {t} : {lab}")
    puml.append("@enduml")
    write_text(os.path.join(CU43, "robustez.puml"), "\n".join(puml) + "\n")


# ============================================================================
# CU43 - CLASES DE ANALISIS
# ============================================================================
def cu43_clases():
    classes = [
        {"id": "k1", "name": "BandejaReuniones", "st": "boundary",
         "style": S_CLASS_B, "x": 40, "y": 60,
         "attrs": [], "ops": ["+filtrar(filtros)", "+verDetalle(id)"]},
        {"id": "k2", "name": "FormularioReunion", "st": "boundary",
         "style": S_CLASS_B, "x": 40, "y": 300,
         "attrs": ["-id_obra", "-titulo", "-tipo_reunion"],
         "ops": ["+nuevaReunion()", "+editar(reunion)", "+guardar(datos)"]},
        {"id": "k3", "name": "DetalleMinuta", "st": "boundary",
         "style": S_CLASS_B, "x": 40, "y": 560,
         "attrs": [], "ops": ["+verAcuerdos()", "+cambiarEstado(estado)"]},
        {"id": "k4", "name": "ReunionConsultaControl", "st": "control",
         "style": S_CLASS_C, "x": 360, "y": 60,
         "attrs": [], "ops": ["+listarReuniones(token, filtros)",
                              "+obtenerReunion(id, token)"]},
        {"id": "k5", "name": "ReunionGestionControl", "st": "control",
         "style": S_CLASS_C, "x": 360, "y": 320,
         "attrs": [], "ops": ["+registrarReunion(datos, token)",
                              "+actualizarReunion(id, datos, token)",
                              "+cambiarEstadoReunion(id, estado, token)"]},
        {"id": "k6", "name": "ReunionObra", "st": "entity",
         "style": S_CLASS_E, "x": 720, "y": 40,
         "attrs": ["-id_reunion: int", "-codigo: String", "-titulo: String",
                   "-tipo_reunion: String", "-fecha_reunion: Date",
                   "-hora_inicio: String", "-participantes: String",
                   "-agenda: String", "-acuerdos: String", "-estado: String",
                   "-fecha_cierre: DateTime"],
         "ops": ["+esEditable(): boolean", "+permiteTransicion(estado): boolean"]},
        {"id": "k7", "name": "Obra", "st": "entity",
         "style": S_CLASS_E, "x": 720, "y": 430,
         "attrs": ["-id_obra: int", "-codigo: String", "-nombre: String",
                   "-estado_obra: String", "-id_empresa: int"], "ops": []},
        {"id": "k8", "name": "Usuario", "st": "entity",
         "style": S_CLASS_E, "x": 720, "y": 660,
         "attrs": ["-id_usuario: int", "-username: String",
                   "-nombre_completo: String", "-id_empresa: int"], "ops": []},
        {"id": "k9", "name": "Bitacora", "st": "entity",
         "style": S_CLASS_E, "x": 1010, "y": 660,
         "attrs": ["-id_bitacora: int", "-modulo: String", "-accion: String",
                   "-descripcion: String", "-ip: String", "-estado: String"],
         "ops": []},
    ]
    rels = [
        ("r0", "a1", "k1", "interactua", ""),
        ("r1", "k1", "k4", "solicita", ""),
        ("r2", "k2", "k5", "solicita", ""),
        ("r3", "k3", "k4", "consulta", ""),
        ("r4", "k3", "k5", "gestiona", ""),
        ("r5", "k4", "k6", "utiliza", ""),
        ("r6", "k4", "k7", "valida", ""),
        ("r7", "k5", "k6", "crea/actualiza", ""),
        ("r8", "k5", "k7", "valida", ""),
        ("r9", "k5", "k8", "resuelve", ""),
        ("r10", "k5", "k9", "audita", ""),
        ("r11", "k6", "k7", "pertenece", "0..*  1"),
    ]
    _record("cu43", "clases", [(rid, s, t, lab, mult)
                               for rid, s, t, lab, mult in rels])
    for c in classes:
        c["x"] += 140
    # drawio
    nodes = [{"id": "a1", "label": "Jefe de Obra / Supervisor",
              "style": S_ACTOR, "x": 20, "y": 200, "w": 110, "h": 100}]
    for c in classes:
        rows = [f"<b>{c['name']}</b>", f"<i>&#171;{c['st']}&#187;</i>"]
        if c["attrs"]:
            rows.append("<hr>")
            rows.extend(c["attrs"])
        if c["ops"]:
            rows.append("<hr>")
            rows.extend(c["ops"])
        label = "<br>".join([r.replace("<hr>", "<hr size=1>") for r in rows])
        h = 70 + 18 * (len(c["attrs"]) + len(c["ops"])) + (18 if c["attrs"] and c["ops"] else 0)
        nodes.append({"id": c["id"], "label": label, "style": c["style"],
                      "x": c["x"], "y": c["y"], "w": 250, "h": h})
    edges = []
    for rid, s, t, lab, mult in rels:
        edges.append({"id": rid, "label": lab, "style": S_LINK,
                      "source": s, "target": t})
    write_drawio(os.path.join(CU43, "analisis_clases.drawio"), "cu43-clases",
                 "CU43 Clases", nodes, edges, 1450, 900)
    # puml
    puml = ["@startuml", "title CU43 - Clases de analisis (reuniones de obra)",
            "left to right direction", "skinparam classAttributeIconSize 0",
            "hide empty members",
            'class "Jefe de Obra / Supervisor" as a1 <<actor>> {', '}']
    for c in classes:
        puml.append(f'class "{c["name"]}" as {c["id"]} <<{c["st"]}>> {{')
        for a in c["attrs"]:
            puml.append(f"  {a}")
        if c["attrs"] and c["ops"]:
            puml.append("  --")
        for o in c["ops"]:
            puml.append(f"  {o}")
        puml.append("}")
    for rid, s, t, lab, mult in rels:
        puml.append(f"{s} -- {t} : {lab}")
    puml.append("@enduml")
    write_text(os.path.join(CU43, "analisis_clases.puml"), "\n".join(puml) + "\n")


# ============================================================================
# CU43 - SECUENCIA
# ============================================================================
CU43_LIFELINES = [
    ("a1", "Jefe de Obra / Supervisor", "actor"),
    ("b1", "Bandeja de reuniones", "boundary"),
    ("b2", "Formulario de reunion", "boundary"),
    ("b3", "Detalle de minuta", "boundary"),
    ("c1", "Consulta de reuniones", "control"),
    ("c2", "Gestion de reuniones", "control"),
    ("e1", "Reunion de obra", "entity"),
    ("e2", "Obra", "entity"),
    ("e3", "Usuario", "entity"),
    ("e4", "Bitacora", "entity"),
]

CU43_GROUPS = [
    ("Listar y filtrar reuniones", [
        ("1", "a1", "b1", "filtrarReuniones(filtros)", "call"),
        ("2", "b1", "c1", "listarReuniones(filtros)", "call"),
        ("3", "c1", "e2", "obtener_obra_con_empresa(id_obra)", "call"),
        ("4", "c1", "e1", "listar_reuniones(filtros)", "call"),
        ("5", "c1", "b1", "", "ret"),
    ]),
    ("Ver minuta", [
        ("6", "a1", "b3", "verDetalle(id)", "call"),
        ("7", "b3", "c1", "obtenerReunion(id)", "call"),
        ("8", "c1", "e1", "obtener_reunion_por_id(id, empresa)", "call"),
        ("9", "c1", "b3", "", "ret"),
    ]),
    ("Registrar reunion", [
        ("10", "a1", "b2", "registrarReunion(datos)", "call"),
        ("11", "b2", "c2", "registrarReunion(datos)", "call"),
        ("12", "c2", "e2", "obtener_obra_con_empresa(id_obra)", "call"),
        ("13", "c2", "e1", "generar_codigo_reunion(id_obra)", "call"),
        ("14", "c2", "e1", "crear_reunion(...)", "call"),
        ("15", "c2", "e4", "registrar_bitacora(...)", "call"),
        ("16", "c2", "b2", "", "ret"),
    ]),
    ("Editar minuta", [
        ("17", "a1", "b2", "editarMinuta(reunion)", "call"),
        ("18", "b2", "c2", "actualizarReunion(id, datos)", "call"),
        ("19", "c2", "e1", "obtener_reunion_por_id(id, empresa)", "call"),
        ("20", "c2", "e1", "actualizar_reunion(...)", "call"),
        ("21", "c2", "e4", "registrar_bitacora(...)", "call"),
        ("22", "c2", "b2", "", "ret"),
    ]),
    ("Cambiar estado", [
        ("23", "a1", "b3", "cambiarEstado(estado)", "call"),
        ("24", "b3", "c2", "cambiarEstadoReunion(id, estado, acuerdos)", "call"),
        ("25", "c2", "e1", "obtener_reunion_por_id(id, empresa)", "call"),
        ("26", "c2", "e3", "validar_usuario_cierre()", "call"),
        ("27", "c2", "e1", "cambiar_estado_reunion(...)", "call"),
        ("28", "c2", "e4", "registrar_bitacora(...)", "call"),
        ("29", "c2", "b3", "", "ret"),
    ]),
]


def _seq_puml(title, lifelines, groups, guards=None):
    out = ["@startuml", f"title {title}", "skinparam shadowing false",
           "autonumber"]
    for lid, label, kind in lifelines:
        out.append(f'{kind} "{label}" as {lid}')
    for gname, msgs in groups:
        out.append(f"== {gname} ==")
        for num, s, t, label, kind in msgs:
            arrow = "->" if kind == "call" else "-->"
            if label:
                out.append(f"{s} {arrow} {t} : {label}")
            else:
                out.append(f"{s} {arrow} {t}")
    out.append("@enduml")
    return "\n".join(out) + "\n"


def _seq_drawio(path, diagram_id, name, lifelines, groups):
    gutter = 330
    colw = 250
    x = {lid: gutter + i * colw for i, (lid, _, _) in enumerate(lifelines)}
    nodes, edges = [], []
    y0 = 90
    # headers
    for lid, label, kind in lifelines:
        nodes.append({"id": f"h_{lid}", "label": label, "style": S_HEADER,
                      "x": x[lid] - 20, "y": y0, "w": 150, "h": 54})
    y = y0 + 100
    bottoms = {}
    mid = 0
    for gname, msgs in groups:
        # separador de operacion en el canaleta izquierdo
        nodes.append({"id": f"g_{mid}", "label": gname, "style": S_GROUP,
                      "x": 12, "y": y - 14, "w": 300, "h": 26})
        mid += 1
        y += 24
        for num, s, t, label, kind in msgs:
            ax = x[s] + 55
            bx = x[t] + 55
            an = f"as_{num}"
            bn = f"at_{num}"
            nodes.append({"id": an, "label": "", "style": S_HIDDEN,
                          "x": ax - 1, "y": y - 1, "w": 2, "h": 2})
            nodes.append({"id": bn, "label": "", "style": S_HIDDEN,
                          "x": bx - 1, "y": y - 1, "w": 2, "h": 2})
            style = S_ARROW if kind == "call" else S_DASH
            edges.append({"id": f"m_{num}", "label": f"{num}: {label}" if label else num,
                          "style": style, "source": an, "target": bn})
            y += 52
    y += 30
    for lid, _, _ in lifelines:
        nodes.append({"id": f"b_{lid}", "label": "", "style": S_HIDDEN,
                      "x": x[lid] + 54, "y": y, "w": 3, "h": 3})
        edges.append({"id": f"life_{lid}", "label": "", "style": S_LIFELINE,
                      "source": f"h_{lid}", "target": f"b_{lid}"})
    write_drawio(path, diagram_id, name, nodes, edges,
                 gutter + len(lifelines) * colw, y + 40)


def cu43_secuencia():
    _record("cu43", "secuencia", [(num, s, t, lab, kind)
                                  for _, msgs in CU43_GROUPS
                                  for num, s, t, lab, kind in msgs])
    write_text(os.path.join(CU43, "secuencia.puml"),
               _seq_puml("CU43 - Secuencia (reuniones de obra)",
                         CU43_LIFELINES, CU43_GROUPS))
    _seq_drawio(os.path.join(CU43, "secuencia.drawio"), "cu43-secuencia",
                "CU43 Secuencia", CU43_LIFELINES, CU43_GROUPS)


# ============================================================================
# CU43 - COMUNICACION
# ============================================================================
def _comm_puml(title, objects, links):
    out = ["@startuml", f"title {title}", "left to right direction",
           "skinparam shadowing false", "skinparam linetype ortho",
           "skinparam defaultFontName Arial", "skinparam circle {",
           " BackgroundColor #E7F8FA", " BorderColor #167D91", "}"]
    for oid, label, kind in objects:
        if kind == "actor":
            out.append(f'actor "{label}" as {oid}')
        else:
            out.append(f'circle "{label}\\n<<{kind}>>" as {oid}')
    for num, s, t, label in links:
        out.append(f"{s} --> {t} : {num}: {label}")
    out.append("@enduml")
    return "\n".join(out) + "\n"


def _comm_drawio(path, diagram_id, name, objects, links, positions):
    nodes = []
    for oid, label, kind in objects:
        px, py = positions[oid]
        style = S_ACTOR if kind == "actor" else S_COMM_BOUND
        if kind == "control":
            style = S_COMM_CTRL
        elif kind == "entity":
            style = S_COMM_ENT
        nodes.append({"id": oid, "label": label, "style": style,
                      "x": px, "y": py, "w": 150, "h": 100})
    from collections import defaultdict
    pair_count = defaultdict(int)
    pair_seen = defaultdict(int)
    for _, s, t, _ in links:
        pair_count[(s, t)] += 1
    edges = []
    for num, s, t, label in links:
        key = (s, t)
        total = pair_count[key]
        idx = pair_seen[key]
        pair_seen[key] += 1
        style = S_ARROW
        if total > 1:
            frac = round((idx + 1) / (total + 1), 3)
            style += (f"exitX=1;exitY={frac};exitDx=0;exitDy=0;"
                      f"entryX=0;entryY={frac};entryDx=0;entryDy=0;")
        edges.append({"id": f"c_{num}", "label": f"{num}: {label}",
                      "style": style, "source": s, "target": t})
    write_drawio(path, diagram_id, name, nodes, edges, 1500, 1000)


def cu43_comunicacion():
    objects = [
        ("a1", "Jefe de Obra / Supervisor", "actor"),
        ("b1", "Bandeja de reuniones", "boundary"),
        ("b2", "Formulario de reunion", "boundary"),
        ("b3", "Detalle de minuta", "boundary"),
        ("c1", "Consulta de reuniones", "control"),
        ("c2", "Gestion de reuniones", "control"),
        ("e1", "Reunion de obra", "entity"),
        ("e2", "Obra", "entity"),
        ("e3", "Usuario", "entity"),
        ("e4", "Bitacora", "entity"),
    ]
    positions = {
        "a1": (60, 430), "b1": (330, 150), "b2": (330, 430),
        "b3": (330, 710), "c1": (650, 180), "c2": (650, 560),
        "e1": (980, 120), "e2": (980, 340), "e3": (980, 560),
        "e4": (980, 780),
    }
    links = [
        ("1", "a1", "b1", "filtrar"),
        ("2", "a1", "b2", "registrar/editar"),
        ("3", "a1", "b3", "ver/cambiar estado"),
        ("4", "b1", "c1", "listarReuniones"),
        ("5", "b3", "c1", "obtenerReunion"),
        ("6", "b2", "c2", "registrarReunion"),
        ("7", "b2", "c2", "actualizarReunion"),
        ("8", "b3", "c2", "cambiarEstadoReunion"),
        ("9", "c1", "e1", "listar_reuniones"),
        ("10", "c1", "e1", "obtener_reunion_por_id"),
        ("11", "c1", "e2", "obtener_obra_con_empresa"),
        ("12", "c2", "e2", "obtener_obra_con_empresa"),
        ("13", "c2", "e1", "generar_codigo_reunion"),
        ("14", "c2", "e1", "crear_reunion"),
        ("15", "c2", "e1", "actualizar_reunion"),
        ("16", "c2", "e1", "cambiar_estado_reunion"),
        ("17", "c2", "e3", "validar_usuario_cierre"),
        ("18", "c2", "e4", "registrar_bitacora"),
    ]
    _record("cu43", "comunicacion", [(num, s, t, lab, "")
                                     for num, s, t, lab in links])
    write_text(os.path.join(CU43, "comunicacion.puml"),
               _comm_puml("CU43 - Comunicacion (reuniones de obra)",
                          objects, links))
    _comm_drawio(os.path.join(CU43, "comunicacion.drawio"), "cu43-comunicacion",
                 "CU43 Comunicacion", objects, links, positions)


# ============================================================================
# CU44 - ROBUSTEZ
# ============================================================================
def cu44_robustez():
    nodes = [
        {"id": "title", "label": "CU44 - Gestionar planes de cuotas y cobros | Robustez ICONIX",
         "style": S_TITLE, "kind": "title", "x": 30, "y": 20, "w": 1050, "h": 65},
        {"id": "a1", "label": "Administrador / Jefe de Obra", "style": S_ACTOR,
         "kind": "symbol", "x": 70, "y": 300, "w": 65, "h": 103, "label_w": 260},
        {"id": "a2", "label": "Cliente (consulta propia)", "style": S_ACTOR,
         "kind": "symbol", "x": 70, "y": 720, "w": 65, "h": 103, "label_w": 260},
        {"id": "b1", "label": "Panel de planes y cartera", "style": S_BOUND,
         "kind": "symbol", "x": 390, "y": 150, "w": 70, "h": 70, "label_w": 300},
        {"id": "b2", "label": "Formulario de plan", "style": S_BOUND,
         "kind": "symbol", "x": 390, "y": 400, "w": 70, "h": 70, "label_w": 300},
        {"id": "b3", "label": "Cronograma de cuotas", "style": S_BOUND,
         "kind": "symbol", "x": 390, "y": 650, "w": 70, "h": 70, "label_w": 300},
        {"id": "c1", "label": "Consulta de planes", "style": S_CTRL,
         "kind": "symbol", "x": 730, "y": 220, "w": 70, "h": 70, "label_w": 300},
        {"id": "c2", "label": "Gestion de planes", "style": S_CTRL,
         "kind": "symbol", "x": 730, "y": 600, "w": 70, "h": 70, "label_w": 300},
        {"id": "e1", "label": "Plan de pago", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 90, "w": 70, "h": 70, "label_w": 300},
        {"id": "e2", "label": "Cuota", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 260, "w": 70, "h": 70, "label_w": 300},
        {"id": "e3", "label": "Unidad inmobiliaria", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 430, "w": 70, "h": 70, "label_w": 300},
        {"id": "e4", "label": "Cliente CRM", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 600, "w": 70, "h": 70, "label_w": 300},
        {"id": "e5", "label": "Usuario", "style": S_ENT,
         "kind": "symbol", "x": 1040, "y": 770, "w": 70, "h": 70, "label_w": 180},
        {"id": "e6", "label": "Bitacora", "style": S_ENT,
         "kind": "symbol", "x": 1240, "y": 770, "w": 70, "h": 70, "label_w": 180},
    ]
    links = [
        ("l1", "Consultar cartera", "a1", "b1"),
        ("l2", "Crear plan", "a1", "b2"),
        ("l3", "Ver / cobrar / anular", "a1", "b3"),
        ("l4", "Consultar mis planes", "a2", "b1"),
        ("l5", "Ver mi cronograma", "a2", "b3"),
        ("l6", "listarPlanes(filtros)", "b1", "c1"),
        ("l7", "obtenerResumen(filtros)", "b1", "c1"),
        ("l8", "obtenerPlan(id)", "b3", "c1"),
        ("l9", "crearPlan(datos)", "b2", "c2"),
        ("l10", "registrarCobro(...)", "b3", "c2"),
        ("l11", "anularPlan(id, motivo)", "b3", "c2"),
        ("l12", "listar_planes()", "c1", "e1"),
        ("l13", "obtener_plan_por_id()", "c1", "e1"),
        ("l14", "obtener_id_cliente_por_usuario_empresa()", "c1", "e4"),
        ("l15", "obtener_unidad_con_empresa()", "c2", "e3"),
        ("l16", "obtener_cliente_con_empresa()", "c2", "e4"),
        ("l17", "existe_plan_activo_unidad()", "c2", "e1"),
        ("l18", "generar_codigo_plan()", "c2", "e1"),
        ("l19", "crear_plan_con_cuotas()", "c2", "e1"),
        ("l20", "generar_cronograma_cuotas()", "c2", "e2"),
        ("l21", "registrar_cobro_cuota_transaccional()", "c2", "e2"),
        ("l22", "anular_plan_transaccional()", "c2", "e1"),
        ("l23", "validar_usuario_cobro()", "c2", "e5"),
        ("l24", "registrar_bitacora()", "c2", "e6"),
    ]
    edges = [{"id": i, "label": lab, "style": S_LINK, "source": s, "target": t}
             for i, lab, s, t in links]
    _record("cu44", "robustez", [(i, s, t, lab, "") for i, lab, s, t in links])
    write_drawio(os.path.join(CU44, "robustez.drawio"), "cu44-robustez",
                 "CU44 Robustez", nodes, edges, 1420, 920)

    puml = ["@startuml", "title CU44 - Gestionar planes de cuotas y cobros (robustez)",
            "left to right direction", "skinparam shadowing false",
            "skinparam linetype ortho", "skinparam backgroundColor white",
            "skinparam actorStyle stickman",
            'actor "Administrador / Jefe de Obra" as a1',
            'actor "Cliente (consulta propia)" as a2',
            'boundary "Panel de planes y cartera" as b1',
            'boundary "Formulario de plan" as b2',
            'boundary "Cronograma de cuotas" as b3',
            'control "Consulta de planes" as c1',
            'control "Gestion de planes" as c2',
            'entity "Plan de pago" as e1',
            'entity "Cuota" as e2',
            'entity "Unidad inmobiliaria" as e3',
            'entity "Cliente CRM" as e4',
            'entity "Usuario" as e5',
            'entity "Bitacora" as e6']
    for _, lab, s, t in links:
        puml.append(f"{s} -- {t} : {lab}")
    puml.append("@enduml")
    write_text(os.path.join(CU44, "robustez.puml"), "\n".join(puml) + "\n")


# ============================================================================
# CU44 - CLASES DE ANALISIS
# ============================================================================
def cu44_clases():
    classes = [
        {"id": "k1", "name": "PanelPlanesPago", "st": "boundary",
         "style": S_CLASS_B, "x": 40, "y": 40,
         "attrs": [], "ops": ["+filtrar(filtros)", "+verResumen()", "+verCronograma(plan)"]},
        {"id": "k2", "name": "FormularioPlan", "st": "boundary",
         "style": S_CLASS_B, "x": 40, "y": 300,
         "attrs": ["-id_unidad", "-id_cliente", "-moneda"],
         "ops": ["+crearPlan(datos)"]},
        {"id": "k3", "name": "CronogramaCuotas", "st": "boundary",
         "style": S_CLASS_B, "x": 40, "y": 560,
         "attrs": [], "ops": ["+abrirCobro(cuota)", "+confirmarCobro(datos)",
                              "+anularPlan(plan, motivo)"]},
        {"id": "k4", "name": "PlanPagoConsultaControl", "st": "control",
         "style": S_CLASS_C, "x": 360, "y": 40,
         "attrs": [], "ops": ["+listarPlanes(token, filtros)",
                              "+obtenerPlan(id, token)",
                              "+obtenerResumen(token, filtros)"]},
        {"id": "k5", "name": "PlanPagoGestionControl", "st": "control",
         "style": S_CLASS_C, "x": 360, "y": 330,
         "attrs": [], "ops": ["+crearPlan(datos, token)",
                              "+registrarCobro(idPlan, idCuota, datos, token)",
                              "+anularPlan(idPlan, motivo, token)"]},
        {"id": "k6", "name": "PlanPagoUnidad", "st": "entity",
         "style": S_CLASS_E, "x": 720, "y": 30,
         "attrs": ["-id_plan_pago: int", "-codigo: String", "-moneda: String",
                   "-monto_total: Decimal", "-cuota_inicial: Decimal",
                   "-monto_financiado: Decimal", "-numero_cuotas: int",
                   "-frecuencia: String", "-fecha_inicio: Date",
                   "-estado: String", "-motivo_anulacion: String"],
         "ops": ["+saldoPendiente(): Decimal", "+estaEnMora(): boolean"]},
        {"id": "k7", "name": "CuotaUnidad", "st": "entity",
         "style": S_CLASS_E, "x": 720, "y": 400,
         "attrs": ["-id_cuota: int", "-numero_cuota: int",
                   "-fecha_vencimiento: Date", "-monto_programado: Decimal",
                   "-monto_pagado: Decimal", "-estado: String",
                   "-metodo_pago: String", "-fecha_ultimo_pago: DateTime"],
         "ops": ["+saldo(): Decimal", "+estadoEfectivo(fechaCorte): String"]},
        {"id": "k8", "name": "UnidadConstruccion", "st": "entity",
         "style": S_CLASS_E, "x": 720, "y": 700,
         "attrs": ["-id_unidad: int", "-codigo: String", "-nombre: String",
                   "-precio_venta: Decimal", "-id_obra: int"], "ops": []},
        {"id": "k9", "name": "ClienteCRM", "st": "entity",
         "style": S_CLASS_E, "x": 1030, "y": 400,
         "attrs": ["-id_cliente: int", "-nombre_completo: String",
                   "-ci: String", "-email: String", "-estado: String"], "ops": []},
        {"id": "k10", "name": "Usuario", "st": "entity",
         "style": S_CLASS_E, "x": 1030, "y": 620,
         "attrs": ["-id_usuario: int", "-username: String",
                   "-nombre_completo: String"], "ops": []},
        {"id": "k11", "name": "Bitacora", "st": "entity",
         "style": S_CLASS_E, "x": 1030, "y": 810,
         "attrs": ["-id_bitacora: int", "-modulo: String", "-accion: String",
                   "-descripcion: String", "-ip: String"], "ops": []},
    ]
    rels = [
        ("r0", "a1", "k1", "interactua"),
        ("r0b", "a2", "k3", "consulta"),
        ("r1", "k1", "k4", "solicita"),
        ("r2", "k2", "k5", "solicita"),
        ("r3", "k3", "k4", "consulta"),
        ("r4", "k3", "k5", "gestiona"),
        ("r5", "k4", "k6", "utiliza"),
        ("r6", "k4", "k9", "resuelve"),
        ("r7", "k5", "k6", "crea"),
        ("r8", "k5", "k7", "genera"),
        ("r9", "k5", "k8", "valida"),
        ("r10", "k5", "k9", "valida"),
        ("r11", "k5", "k10", "resuelve"),
        ("r12", "k5", "k11", "audita"),
        ("r13", "k6", "k7", "1 .. 1..*"),
        ("r14", "k6", "k8", "0..* .. 1"),
    ]
    _record("cu44", "clases", [(rid, s, t, lab, "")
                               for rid, s, t, lab in rels])
    for c in classes:
        c["x"] += 140
    nodes = [{"id": "a1", "label": "Administrador / Jefe de Obra",
              "style": S_ACTOR, "x": 20, "y": 60, "w": 110, "h": 100},
             {"id": "a2", "label": "Cliente (consulta propia)",
              "style": S_ACTOR, "x": 20, "y": 560, "w": 110, "h": 100}]
    for c in classes:
        rows = [f"<b>{c['name']}</b>", f"<i>&#171;{c['st']}&#187;</i>"]
        if c["attrs"]:
            rows.append("<hr size=1>")
            rows.extend(c["attrs"])
        if c["ops"]:
            rows.append("<hr size=1>")
            rows.extend(c["ops"])
        label = "<br>".join(rows)
        h = 74 + 18 * (len(c["attrs"]) + len(c["ops"])) + (18 if c["attrs"] and c["ops"] else 0)
        nodes.append({"id": c["id"], "label": label, "style": c["style"],
                      "x": c["x"], "y": c["y"], "w": 260, "h": h})
    edges = [{"id": rid, "label": lab, "style": S_LINK, "source": s, "target": t}
             for rid, s, t, lab in rels]
    write_drawio(os.path.join(CU44, "analisis_clases.drawio"), "cu44-clases",
                 "CU44 Clases", nodes, edges, 1500, 1060)
    puml = ["@startuml", "title CU44 - Clases de analisis (planes y cobros)",
            "left to right direction", "skinparam classAttributeIconSize 0",
            "hide empty members",
            'class "Administrador / Jefe de Obra" as a1 <<actor>> {', '}',
            'class "Cliente (consulta propia)" as a2 <<actor>> {', '}']
    for c in classes:
        puml.append(f'class "{c["name"]}" as {c["id"]} <<{c["st"]}>> {{')
        for a in c["attrs"]:
            puml.append(f"  {a}")
        if c["attrs"] and c["ops"]:
            puml.append("  --")
        for o in c["ops"]:
            puml.append(f"  {o}")
        puml.append("}")
    for rid, s, t, lab in rels:
        puml.append(f"{s} -- {t} : {lab}")
    puml.append("@enduml")
    write_text(os.path.join(CU44, "analisis_clases.puml"), "\n".join(puml) + "\n")


# ============================================================================
# CU44 - SECUENCIA
# ============================================================================
CU44_LIFELINES = [
    ("a1", "Administrador / Jefe de Obra", "actor"),
    ("a2", "Cliente (consulta propia)", "actor"),
    ("b1", "Panel de planes y cartera", "boundary"),
    ("b2", "Formulario de plan", "boundary"),
    ("b3", "Cronograma de cuotas", "boundary"),
    ("c1", "Consulta de planes", "control"),
    ("c2", "Gestion de planes", "control"),
    ("e1", "Plan de pago", "entity"),
    ("e2", "Cuota", "entity"),
    ("e3", "Unidad inmobiliaria", "entity"),
    ("e4", "Cliente CRM", "entity"),
    ("e5", "Usuario", "entity"),
    ("e6", "Bitacora", "entity"),
]

CU44_GROUPS = [
    ("Catalogos y resumen de cartera", [
        ("1", "a1", "b1", "cargarCatalogos()", "call"),
        ("2", "b1", "c1", "obtenerCatalogos()", "call"),
        ("3", "a1", "b1", "verResumen(filtros)", "call"),
        ("4", "b1", "c1", "obtenerResumen(filtros)", "call"),
        ("5", "c1", "e1", "listar_planes(filtros)", "call"),
        ("6", "c1", "b1", "", "ret"),
    ]),
    ("Listar y filtrar planes", [
        ("7", "a1", "b1", "filtrarPlanes(filtros)", "call"),
        ("8", "b1", "c1", "listarPlanes(filtros)", "call"),
        ("9", "c1", "e4", "obtener_id_cliente_por_usuario_empresa()", "call"),
        ("10", "c1", "e1", "listar_planes(filtros)", "call"),
        ("11", "c1", "b1", "", "ret"),
    ]),
    ("Cliente consulta sus planes", [
        ("12", "a2", "b1", "misPlanes()", "call"),
        ("13", "b1", "c1", "listarPlanes()", "call"),
        ("14", "c1", "e4", "obtener_id_cliente_por_usuario_empresa()", "call"),
        ("15", "c1", "e1", "listar_planes(id_cliente)", "call"),
        ("16", "c1", "b1", "", "ret"),
    ]),
    ("Ver cronograma de cuotas", [
        ("17", "a1", "b3", "verCronograma(plan)", "call"),
        ("18", "b3", "c1", "obtenerPlan(id)", "call"),
        ("19", "c1", "e1", "obtener_plan_por_id(id, empresa)", "call"),
        ("20", "c1", "e2", "cargar_cuotas()", "call"),
        ("21", "c1", "b3", "", "ret"),
    ]),
    ("Crear plan de cuotas", [
        ("22", "a1", "b2", "crearPlan(datos)", "call"),
        ("23", "b2", "c2", "crearPlan(datos)", "call"),
        ("24", "c2", "e3", "obtener_unidad_con_empresa(id_unidad)", "call"),
        ("25", "c2", "e4", "obtener_cliente_con_empresa(id_cliente)", "call"),
        ("26", "c2", "e1", "existe_plan_activo_unidad(id_unidad)", "call"),
        ("27", "c2", "e1", "generar_codigo_plan(id_unidad)", "call"),
        ("28", "c2", "e2", "generar_cronograma_cuotas(...)", "call"),
        ("29", "c2", "e1", "crear_plan_con_cuotas(...)", "call"),
        ("30", "c2", "e6", "registrar_bitacora(...)", "call"),
        ("31", "c2", "b2", "", "ret"),
    ]),
    ("Registrar cobro", [
        ("32", "a1", "b3", "abrirCobro(cuota)", "call"),
        ("33", "b3", "c2", "registrarCobro(idPlan, idCuota, datos)", "call"),
        ("34", "c2", "e1", "registrar_cobro_cuota_transaccional(...)", "call"),
        ("35", "c2", "e2", "actualizar monto y estado de cuota", "call"),
        ("36", "c2", "e6", "registrar_bitacora(...)", "call"),
        ("37", "c2", "b3", "", "ret"),
    ]),
    ("Anular plan", [
        ("38", "a1", "b3", "anularPlan(plan)", "call"),
        ("39", "b3", "c2", "anularPlan(idPlan, motivo)", "call"),
        ("40", "c2", "e1", "anular_plan_transaccional(...)", "call"),
        ("41", "c2", "e2", "anular cuotas del plan", "call"),
        ("42", "c2", "e6", "registrar_bitacora(...)", "call"),
        ("43", "c2", "b3", "", "ret"),
    ]),
]


def cu44_secuencia():
    _record("cu44", "secuencia", [(num, s, t, lab, kind)
                                  for _, msgs in CU44_GROUPS
                                  for num, s, t, lab, kind in msgs])
    write_text(os.path.join(CU44, "secuencia.puml"),
               _seq_puml("CU44 - Secuencia (planes de cuotas y cobros)",
                         CU44_LIFELINES, CU44_GROUPS))
    _seq_drawio(os.path.join(CU44, "secuencia.drawio"), "cu44-secuencia",
                "CU44 Secuencia", CU44_LIFELINES, CU44_GROUPS)


# ============================================================================
# CU44 - COMUNICACION
# ============================================================================
def cu44_comunicacion():
    objects = [
        ("a1", "Administrador / Jefe de Obra", "actor"),
        ("a2", "Cliente (consulta propia)", "actor"),
        ("b1", "Panel de planes y cartera", "boundary"),
        ("b2", "Formulario de plan", "boundary"),
        ("b3", "Cronograma de cuotas", "boundary"),
        ("c1", "Consulta de planes", "control"),
        ("c2", "Gestion de planes", "control"),
        ("e1", "Plan de pago", "entity"),
        ("e2", "Cuota", "entity"),
        ("e3", "Unidad inmobiliaria", "entity"),
        ("e4", "Cliente CRM", "entity"),
        ("e5", "Usuario", "entity"),
        ("e6", "Bitacora", "entity"),
    ]
    positions = {
        "a1": (40, 360), "a2": (40, 760),
        "b1": (300, 130), "b2": (300, 430), "b3": (300, 730),
        "c1": (620, 180), "c2": (620, 620),
        "e1": (960, 80), "e2": (960, 290), "e3": (960, 500),
        "e4": (960, 710), "e5": (1230, 710), "e6": (1230, 900),
    }
    links = [
        ("1", "a1", "b1", "verResumen/filtrar"),
        ("2", "a1", "b2", "crearPlan"),
        ("3", "a1", "b3", "ver/cobrar/anular"),
        ("4", "a2", "b1", "misPlanes"),
        ("5", "a2", "b3", "ver mi cronograma"),
        ("6", "b1", "c1", "listarPlanes/obtenerResumen"),
        ("7", "b3", "c1", "obtenerPlan"),
        ("8", "b2", "c2", "crearPlan"),
        ("9", "b3", "c2", "registrarCobro/anularPlan"),
        ("10", "c1", "e1", "listar_planes"),
        ("11", "c1", "e1", "obtener_plan_por_id"),
        ("12", "c1", "e4", "obtener_id_cliente_por_usuario_empresa"),
        ("13", "c2", "e3", "obtener_unidad_con_empresa"),
        ("14", "c2", "e4", "obtener_cliente_con_empresa"),
        ("15", "c2", "e1", "existe_plan_activo_unidad"),
        ("16", "c2", "e1", "generar_codigo_plan"),
        ("17", "c2", "e1", "crear_plan_con_cuotas"),
        ("18", "c2", "e2", "generar_cronograma_cuotas"),
        ("19", "c2", "e1", "registrar_cobro_cuota_transaccional"),
        ("20", "c2", "e2", "actualizar cuota"),
        ("21", "c2", "e1", "anular_plan_transaccional"),
        ("22", "c2", "e5", "validar_usuario_cobro"),
        ("23", "c2", "e6", "registrar_bitacora"),
    ]
    _record("cu44", "comunicacion", [(num, s, t, lab, "")
                                     for num, s, t, lab in links])
    write_text(os.path.join(CU44, "comunicacion.puml"),
               _comm_puml("CU44 - Comunicacion (planes de cuotas y cobros)",
                          objects, links))
    _comm_drawio(os.path.join(CU44, "comunicacion.drawio"), "cu44-comunicacion",
                 "CU44 Comunicacion", objects, links, positions)


def main():
    os.makedirs(CU43, exist_ok=True)
    os.makedirs(CU44, exist_ok=True)
    cu43_robustez(); cu43_clases(); cu43_secuencia(); cu43_comunicacion()
    cu44_robustez(); cu44_clases(); cu44_secuencia(); cu44_comunicacion()
    write_docs("cu43", CU43)
    write_docs("cu44", CU44)
    print("Diagramas generados en:", CU43, "y", CU44)


if __name__ == "__main__":
    main()
