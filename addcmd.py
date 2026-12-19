#!/usr/bin/env python3
"""Agrega un comando al menú (commands.json) y, si quieres, lo publica."""
import json
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

FILE = Path(__file__).resolve().parent / "commands.json"
NAME_RE = re.compile(r"^[a-z]+$")


def norm(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def ask(msg, default=None, required=True):
    while True:
        v = input(msg + (f" [{default}]" if default else "") + ": ").strip()
        if not v and default is not None:
            return default
        if v or not required:
            return v
        print("  (no puede ir vacío)")


def main():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    cmds, cats = data["commands"], data["categories"]
    taken = {}
    for c in cmds:
        for n in [c["name"], *c.get("aliases", [])]:
            taken[n] = c["name"]

    print("\n── Nuevo comando ──  (sin prefijo, ej: hug)")
    while True:
        shown = ask("Nombre").lstrip(".!+-/")
        name = norm(shown)
        if not NAME_RE.match(name):
            print("  solo letras, sin espacios ni números")
        elif name in taken:
            print(f"  '{name}' ya existe (comando {taken[name]})")
        else:
            break
    display = shown if shown != name else None

    aliases = []
    for a in ask("Alias separados por coma (enter si no hay)", required=False).split(","):
        a = norm(a.strip().lstrip(".!+-/"))
        if not a:
            continue
        if not NAME_RE.match(a) or a in taken or a == name or a in aliases:
            print(f"  alias '{a}' ignorado (inválido o repetido)")
            continue
        aliases.append(a)

    print("\nCategorías:")
    for i, c in enumerate(cats, 1):
        print(f"  {i}) {c['name']}")
    print("  n) crear una nueva")
    while True:
        pick = ask("Elige número o n").lower()
        if pick == "n":
            cname = ask("Nombre de la categoría nueva")
            cid = norm(cname).replace(" ", "-")
            if not any(c["id"] == cid for c in cats):
                cats.append({"id": cid, "name": cname})
            break
        if pick.isdigit() and 1 <= int(pick) <= len(cats):
            cid = cats[int(pick) - 1]["id"]
            break
        print("  opción inválida")

    desc = ask("Descripción (qué hace, en una o dos frases)")
    args = ask("Argumentos, ej: @usuario (enter si no lleva)", required=False)

    cmd = {"name": name}
    if display:
        cmd["display"] = display
    if aliases:
        cmd["aliases"] = aliases
    cmd["category"] = cid
    cmd["desc"] = desc
    if args:
        cmd["args"] = args
    cmds.append(cmd)

    hoy = datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d")
    data["updated"] = hoy
    FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n✔ Agregado: .{display or name}")
    print("  Recuerda registrarlo también en bot.py (COMMANDS) o el bot te avisará al iniciar.")

    if ask("\n¿Publicar ahora en la página? (s/n)", "s").lower().startswith("s"):
        d = FILE.parent
        try:
            subprocess.run(["git", "add", "-A"], cwd=d, check=True)
            subprocess.run(["git", "commit", "-m", f"menú: +{name}"], cwd=d, check=True)
            subprocess.run(["git", "push"], cwd=d, check=True)
            print("✔ Publicado. La página se actualiza en ~1 minuto.")
        except subprocess.CalledProcessError:
            print("✖ No pude publicar. Revisa git y vuelve a correr: git add -A && git commit -m x && git push")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado, no se guardó nada nuevo.")
        sys.exit(1)
