"""Sincroniza labels, milestones e issues de GitHub con .specify/3_tasks.md.

Uso (desde la raíz del repositorio):
    python .github/scripts/tasks_to_issues.py --dry-run   # muestra lo que haría, sin cambiar nada
    python .github/scripts/tasks_to_issues.py             # crea en GitHub lo que falte

Es idempotente: si un label, un milestone o una issue ya existen, no los duplica.
Requiere GitHub CLI (`gh`) instalado y con la sesión iniciada.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

# En Windows la consola puede no mostrar tildes ni emojis sin esto.
sys.stdout.reconfigure(encoding="utf-8")

TASKS_FILE = Path(".specify/3_tasks.md")

# Labels de 2_plan.md §2.8: (nombre, color, descripción).
LABELS = [
    ("fase-0", "BFD4F2", "Fase 0 · Arranque"),
    ("nivel-1", "0E8A16", "Nivel 1 · Base"),
    ("nivel-2", "FBCA04", "Nivel 2 · Ampliación"),
    ("nivel-3", "D93F0B", "Nivel 3 · Avanzado"),
    ("entrega", "5319E7", "Entrega y presentaciones"),
    ("ml", "1D76DB", "Área: datos y modelos"),
    ("backend", "0052CC", "Área: API y base de datos"),
    ("frontend", "C5DEF5", "Área: interfaz"),
    ("infra", "6A737D", "Área: repositorio, Docker, CI y despliegue"),
    ("docs", "0075CA", "Área: documentación"),
    ("extras", "EDEDED", "Ideas fuera del alcance comprometido"),
    ("gate", "B60205", "Cierre de nivel"),
    ("rol-a", "F9D0C4", "Rol A (2_plan.md §2.13)"),
    ("rol-b", "D4C5F9", "Rol B (2_plan.md §2.13)"),
]

# Una fase por prefijo de ID: (label, título del milestone, fecha límite en UTC).
PHASES = {
    "0": ("fase-0", "Fase 0 · Arranque", "2026-11-25T23:59:59Z"),
    "1": ("nivel-1", "Nivel 1 · Base", "2026-12-02T23:59:59Z"),
    "2": ("nivel-2", "Nivel 2 · Ampliación", "2026-12-05T23:59:59Z"),
    "3": ("nivel-3", "Nivel 3 · Avanzado", "2026-12-09T23:59:59Z"),
    "4": ("entrega", "Entrega y presentaciones", "2026-12-15T23:59:59Z"),
}

# Primera línea de cada tarea: **T-0.2 · Título** ⚪ · 23/11 · dep: T-0.1
HEADER = re.compile(
    r"^\*\*(?P<id>T-(?P<phase>\d+)\.(?:\d+|GATE)) · (?P<title>.+?)\*\* (?P<emoji>\S+)"
    r"(?: · (?P<when>.+?))?(?: · dep: (?P<deps>.+))?$"
)


@dataclass
class Task:
    id: str
    phase: str
    title: str
    when: str
    deps: str
    description: str
    concepts: str
    done: str
    role: str | None


def run_gh(args: list[str]) -> str:
    """Ejecuta un comando de `gh` y devuelve su salida. Si falla, detiene el script."""
    result = subprocess.run(
        ["gh", *args], check=False, capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        sys.exit(f"Error al ejecutar gh {' '.join(args[:3])}…\n{result.stderr}")
    return result.stdout


def parse_tasks(text: str) -> list[Task]:
    """Lee 3_tasks.md y devuelve las tareas. Cada tarea es un bloque separado por una línea en blanco."""
    tasks = []
    for block in text.split("\n\n"):
        lines = block.strip().splitlines()
        if not lines:
            continue
        match = HEADER.match(lines[0])
        if not match:
            continue
        description, concepts, done, role = [], "", "", None
        for line in lines[1:]:
            if line.startswith("Conceptos:"):
                concepts = line.removeprefix("Conceptos:").strip()
            elif line.startswith("Hecho:"):
                done = line.removeprefix("Hecho:").strip()
            elif line.startswith("Rol:"):
                role = "rol-" + line.removeprefix("Rol:").strip()[0].lower()
            else:
                description.append(line)
        tasks.append(
            Task(
                id=match["id"],
                phase=match["phase"],
                title=match["title"].strip(),
                when=(match["when"] or "").strip(),
                deps=(match["deps"] or "").strip(),
                description="\n".join(description).strip(),
                concepts=concepts,
                done=done,
                role=role,
            )
        )
    return tasks


def issue_body(task: Task) -> str:
    """Cuerpo de la issue, con las mismas secciones que la plantilla .github/ISSUE_TEMPLATE/task.md."""
    return "\n".join(
        [
            "## Descripción",
            task.description or "—",
            "",
            "## Conceptos",
            task.concepts or "—",
            "",
            "## Hecho",
            f"- [ ] {task.done}" if task.done else "—",
            "",
            "## Dependencias",
            task.deps or "—",
            "",
            "## Cuándo",
            task.when or "—",
            "",
            "## Referencia",
            "`.specify/3_tasks.md`",
        ]
    )


def sync_labels(dry_run: bool) -> None:
    for name, color, description in LABELS:
        print(f"  label     {name}")
        if not dry_run:
            # --force actualiza el label si ya existe, así que nunca se duplica.
            run_gh(
                [
                    "label",
                    "create",
                    name,
                    "--color",
                    color,
                    "--description",
                    description,
                    "--force",
                ]
            )


def sync_milestones(dry_run: bool) -> None:
    existing = set()
    if not dry_run:
        data = json.loads(
            run_gh(["api", "repos/{owner}/{repo}/milestones?state=all&per_page=100"])
        )
        existing = {m["title"] for m in data}
    for _, title, due_on in PHASES.values():
        if title in existing:
            print(f"  milestone {title} (ya existe)")
            continue
        print(f"  milestone {title}")
        if not dry_run:
            run_gh(
                [
                    "api",
                    "repos/{owner}/{repo}/milestones",
                    "-f",
                    f"title={title}",
                    "-f",
                    f"due_on={due_on}",
                ]
            )


def existing_issue_ids() -> set[str]:
    """IDs de tareas que ya tienen issue (abierta o cerrada), según el inicio del título."""
    data = json.loads(
        run_gh(["issue", "list", "--state", "all", "--limit", "500", "--json", "title"])
    )
    return {issue["title"].split(" · ")[0] for issue in data}


def sync_issues(tasks: list[Task], dry_run: bool) -> None:
    existing = set() if dry_run else existing_issue_ids()
    for task in tasks:
        title = f"{task.id} · {task.title}"
        if task.id in existing:
            print(f"  issue     {title} (ya existe)")
            continue
        phase_label, milestone, _ = PHASES[task.phase]
        labels = [phase_label]
        if task.id.endswith("GATE"):
            labels.append("gate")
        if task.role:
            labels.append(task.role)
        print(f"  issue     {title}  [{', '.join(labels)}]")
        if not dry_run:
            # El cuerpo va en un archivo temporal para evitar problemas con tildes y saltos de línea.
            with tempfile.NamedTemporaryFile(
                "w", suffix=".md", delete=False, encoding="utf-8"
            ) as tmp:
                tmp.write(issue_body(task))
            run_gh(
                [
                    "issue",
                    "create",
                    "--title",
                    title,
                    "--body-file",
                    tmp.name,
                    "--label",
                    ",".join(labels),
                    "--milestone",
                    milestone,
                ]
            )
            Path(tmp.name).unlink()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="muestra lo que haría, sin cambiar nada en GitHub",
    )
    args = parser.parse_args()

    if not TASKS_FILE.exists():
        sys.exit(
            f"No se encuentra {TASKS_FILE}. Ejecuta el script desde la raíz del repositorio."
        )

    tasks = parse_tasks(TASKS_FILE.read_text(encoding="utf-8"))
    mode = "SIMULACIÓN (no se cambia nada)" if args.dry_run else "SINCRONIZACIÓN"
    print(f"{mode}: {len(tasks)} tareas encontradas en {TASKS_FILE}\n")

    print("Labels:")
    sync_labels(args.dry_run)
    print("\nMilestones:")
    sync_milestones(args.dry_run)
    print("\nIssues:")
    sync_issues(tasks, args.dry_run)
    print("\nListo.")


if __name__ == "__main__":
    main()
