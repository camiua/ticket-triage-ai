"""Sincroniza labels, milestones e issues de GitHub con .specify/3_tasks.md.

Uso (desde la raíz del repositorio):
    python .github/scripts/tasks_to_issues.py --dry-run   # muestra lo que haría, sin cambiar nada
    python .github/scripts/tasks_to_issues.py             # crea en GitHub lo que falte
    python .github/scripts/tasks_to_issues.py --update    # además, actualiza las issues abiertas que han cambiado

Es idempotente: si un label, un milestone o una issue ya existen, no los duplica.
Con --update, el título y el cuerpo de las issues abiertas se reescriben a partir de 3_tasks.md.
Las issues cerradas no se tocan, y una casilla "Hecho" ya marcada se mantiene marcada.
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
    done_checked: bool = False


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
            f"- [{'x' if task.done_checked else ' '}] {task.done}"
            if task.done
            else "—",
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


@dataclass
class Issue:
    number: int
    title: str
    body: str
    state: str


def existing_issues() -> dict[str, Issue]:
    """Issues que ya existen (abiertas o cerradas), por ID de tarea según el inicio del título."""
    data = json.loads(
        run_gh(
            [
                "issue",
                "list",
                "--state",
                "all",
                "--limit",
                "500",
                "--json",
                "number,title,body,state",
            ]
        )
    )
    issues: dict[str, Issue] = {}
    for item in data:
        task_id = item["title"].split(" · ")[0]
        if task_id in issues:
            print(
                f"  AVISO: hay más de una issue para {task_id}; se usa la #{issues[task_id].number}"
            )
            continue
        issues[task_id] = Issue(
            item["number"], item["title"], item["body"], item["state"]
        )
    return issues


def write_body(task: Task) -> str:
    """Escribe el cuerpo en un archivo temporal (evita problemas con tildes y saltos de línea)."""
    with tempfile.NamedTemporaryFile(
        "w", suffix=".md", delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(issue_body(task))
    return tmp.name


def create_issue(task: Task, title: str, dry_run: bool) -> None:
    phase_label, milestone, _ = PHASES[task.phase]
    labels = [phase_label]
    if task.id.endswith("GATE"):
        labels.append("gate")
    if task.role:
        labels.append(task.role)
    print(f"  issue     {title}  [{', '.join(labels)}] (nueva)")
    if dry_run:
        return
    body_file = write_body(task)
    run_gh(
        [
            "issue",
            "create",
            "--title",
            title,
            "--body-file",
            body_file,
            "--label",
            ",".join(labels),
            "--milestone",
            milestone,
        ]
    )
    Path(body_file).unlink()


def update_issue(task: Task, title: str, issue: Issue, dry_run: bool) -> None:
    """Reescribe el título y el cuerpo de una issue abierta si han cambiado en 3_tasks.md."""
    # Si en GitHub ya se marcó la casilla "Hecho", se conserva marcada.
    if "- [x]" in issue.body and task.done:
        task.done_checked = True
    new_body = issue_body(task)
    changes = []
    if issue.title != title:
        changes.append("título")
    # GitHub puede devolver los saltos de línea como \r\n: se normalizan antes de comparar.
    if issue.body.replace("\r\n", "\n").strip() != new_body.strip():
        changes.append("cuerpo")
    if not changes:
        print(f"  issue     #{issue.number} {title} (sin cambios)")
        return
    print(f"  issue     #{issue.number} {title} (se actualiza: {', '.join(changes)})")
    if issue.title != title:
        print(f"              antes: {issue.title}")
    if dry_run:
        return
    body_file = write_body(task)
    run_gh(
        ["issue", "edit", str(issue.number), "--title", title, "--body-file", body_file]
    )
    Path(body_file).unlink()


def sync_issues(tasks: list[Task], dry_run: bool, update: bool) -> None:
    # Leer las issues no cambia nada en GitHub, así que también se hace en la simulación.
    issues = existing_issues()
    for task in tasks:
        title = f"{task.id} · {task.title}"
        issue = issues.get(task.id)
        if issue is None:
            create_issue(task, title, dry_run)
        elif not update:
            print(f"  issue     #{issue.number} {title} (ya existe)")
        elif issue.state != "OPEN":
            print(f"  issue     #{issue.number} {title} (cerrada, no se toca)")
        else:
            update_issue(task, title, issue, dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="muestra lo que haría, sin cambiar nada en GitHub",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="actualiza el título y el cuerpo de las issues abiertas que han cambiado",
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
    sync_issues(tasks, args.dry_run, args.update)
    print("\nListo.")


if __name__ == "__main__":
    main()
