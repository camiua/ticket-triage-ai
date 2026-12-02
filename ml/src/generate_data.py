"""Genera variaciones de los tickets semilla con un LLM.

La generación usa Ollama (`qwen2.5:3b`) y copia las etiquetas del semilla por
código. Guarda avances por semilla para poder reanudar sin duplicar IDs.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ml.src.llm_client import LLMClient, LLMError, create_client
from ml.src.validate import COLUMNS, load_labels, read_csv, validate

SEED_DIR = Path("ml/data/seed")
PROMPT_FILE = Path("ml/prompts/generate_variations.txt")
OUTPUT_FILE = Path("ml/data/processed/generated.csv")

DEFAULT_PER_SEED = 8
DEFAULT_SPLIT = "train"
DEFAULT_PROVIDER = "ollama"
DEFAULT_MAX_ATTEMPTS = 2

# Campos que se copian del ticket semilla; el LLM nunca decide estas etiquetas.
INHERITED_FIELDS = ("product", "severity", "urgency", "frustration", "language")

_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)

IdFactory = Callable[[int], str]
SeedIdFactory = Callable[[str, int], str]


class GenerationError(Exception):
    """Error base de la generación de variaciones."""


class SeedError(GenerationError):
    """Las semillas no se pueden leer o no tienen el formato esperado."""


class DatasetError(GenerationError):
    """El dataset de salida no se puede leer o no tiene el formato esperado."""


class VariationParseError(GenerationError):
    """La respuesta del LLM no es una variación válida."""


class DuplicateIdError(GenerationError):
    """Hay un id repetido entre las variaciones o frente a las semillas."""


@dataclass
class VariationReport:
    """Resultado parcial de una semilla."""

    generated: int = 0
    skipped: int = 0
    retries: int = 0
    errors: int = 0
    failed_ids: list[str] = field(default_factory=list)


@dataclass
class RunReport:
    """Resultado de una ejecución completa."""

    total: int = 0
    generated: int = 0
    resumed: int = 0
    skipped: int = 0
    retries: int = 0
    errors: int = 0
    failed_ids: list[str] = field(default_factory=list)
    elapsed_seconds: float = 0.0


def load_seeds(seed_dir: Path = SEED_DIR) -> pd.DataFrame:
    """Lee todos los CSV de semillas y comprueba que tienen las columnas del contrato."""
    files = sorted(seed_dir.glob("*.csv"))
    if not files:
        raise SeedError(f"No hay CSV de semillas en {seed_dir}")

    frames = [read_csv(path) for path in files]
    seeds = pd.concat(frames, ignore_index=True)

    missing = [column for column in COLUMNS if column not in seeds.columns]
    if missing:
        raise SeedError(f"Faltan columnas en las semillas: {', '.join(missing)}")
    return seeds


def load_existing_records(path: Path) -> list[dict[str, str]]:
    """Lee el CSV de salida para reanudar sin perder variaciones ya guardadas."""
    if not path.exists():
        return []
    dataframe = read_csv(path)
    missing = [column for column in COLUMNS if column not in dataframe.columns]
    if missing:
        raise DatasetError(f"Faltan columnas en {path}: {', '.join(missing)}")
    return dataframe.to_dict("records")


def load_prompt_template(path: Path = PROMPT_FILE) -> str:
    """Lee la plantilla de prompt versionada en `ml/prompts/`."""
    return path.read_text(encoding="utf-8")


def build_prompt(template: str, seed: pd.Series) -> str:
    """Rellena la plantilla con el asunto, la descripción y el idioma del semilla."""
    return (
        template.replace("{{subject}}", str(seed["subject"]))
        .replace("{{description}}", str(seed["description"]))
        .replace("{{language}}", str(seed["language"]))
    )


def parse_variation(raw: str) -> dict[str, str]:
    """Extrae `subject` y `description` de la respuesta estructurada del LLM."""
    text = raw.strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_BLOCK.search(text)
        if match is None:
            raise VariationParseError(
                "La respuesta no contiene un objeto JSON"
            ) from None
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise VariationParseError("La respuesta no es JSON válido") from exc

    if not isinstance(data, dict):
        raise VariationParseError("La respuesta JSON no es un objeto")

    subject = str(data.get("subject", "")).strip()
    description = str(data.get("description", "")).strip()
    if not subject or not description:
        raise VariationParseError("La variación debe incluir subject y description")
    return {"subject": subject, "description": description}


def build_variation(
    seed: pd.Series,
    variation: dict[str, str],
    *,
    ticket_id: str,
    split: str,
) -> dict[str, str]:
    """Construye un registro del contrato copiando las etiquetas del semilla."""
    record = {column: "" for column in COLUMNS}
    record["id"] = ticket_id
    record["subject"] = variation["subject"]
    record["description"] = variation["description"]
    for field_name in INHERITED_FIELDS:
        record[field_name] = str(seed[field_name])
    record["source"] = "generated"
    record["split"] = split
    return record


def make_variation_id(seed_id: str, index: int) -> str:
    """Construye el id acordado: `<id semilla>-V<índice con dos dígitos>`."""
    return f"{seed_id}-V{index:02d}"


def _request_variation(
    client: LLMClient,
    prompt: str,
    max_attempts: int,
    report: VariationReport | None = None,
) -> dict[str, str]:
    """Pide una variación al LLM, reintentando errores y respuestas inválidas."""
    last_error: Exception | None = None
    for _ in range(max_attempts):
        try:
            return parse_variation(client.generate(prompt))
        except (VariationParseError, LLMError) as exc:
            last_error = exc
            if report is not None:
                report.retries += 1
    assert last_error is not None
    raise last_error


def generate_seed_variations(
    client: LLMClient,
    seed: pd.Series,
    *,
    per_seed: int,
    split: str,
    prompt_template: str,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    existing_ids: set[str] | None = None,
    id_factory: SeedIdFactory = make_variation_id,
    report: VariationReport | None = None,
) -> list[dict[str, str]]:
    """Genera hasta `per_seed` variaciones de una semilla, omitiendo IDs ya hechos."""
    prompt = build_prompt(prompt_template, seed)
    seed_id = str(seed["id"])
    done_ids = set(existing_ids or [])
    records: list[dict[str, str]] = []

    for index in range(1, per_seed + 1):
        ticket_id = id_factory(seed_id, index)
        if ticket_id in done_ids:
            if report is not None:
                report.skipped += 1
            continue
        try:
            variation = _request_variation(client, prompt, max_attempts, report)
        except (VariationParseError, LLMError):
            if report is not None:
                report.errors += 1
                report.failed_ids.append(ticket_id)
            continue
        records.append(
            build_variation(seed, variation, ticket_id=ticket_id, split=split)
        )
        done_ids.add(ticket_id)
        if report is not None:
            report.generated += 1
    return records


def ensure_unique_ids(
    records: list[dict[str, str]], existing_ids: list[str] | None = None
) -> None:
    """Lanza `DuplicateIdError` si un id se repite o ya existe en otro conjunto."""
    seen = set(existing_ids or [])
    for record in records:
        ticket_id = record["id"]
        if ticket_id in seen:
            raise DuplicateIdError(f"El id '{ticket_id}' está repetido")
        seen.add(ticket_id)


def generate_variations(
    client: LLMClient,
    seeds: pd.DataFrame,
    *,
    per_seed: int,
    split: str,
    id_factory: IdFactory,
    prompt_template: str,
    max_attempts: int = 1,
) -> list[dict[str, str]]:
    """Genera `per_seed` variaciones por semilla conservando etiquetas e idioma."""
    if per_seed < 1:
        raise ValueError("per_seed debe ser mayor o igual que 1")

    records: list[dict[str, str]] = []
    counter = 0
    for _, seed in seeds.iterrows():
        prompt = build_prompt(prompt_template, seed)
        for _ in range(per_seed):
            variation = _request_variation(client, prompt, max_attempts)
            counter += 1
            records.append(
                build_variation(
                    seed,
                    variation,
                    ticket_id=id_factory(counter),
                    split=split,
                )
            )

    ensure_unique_ids(records, seeds["id"].tolist())
    return records


def validate_records(
    records: list[dict[str, str]], labels: dict[str, list[str]] | None = None
) -> list[str]:
    """Valida las variaciones con las reglas del Contrato A (T-1.4)."""
    dataframe = pd.DataFrame(records, columns=COLUMNS)
    return validate(dataframe, labels if labels is not None else load_labels())


def write_dataset(records: list[dict[str, str]], path: Path) -> None:
    """Guarda las variaciones en CSV UTF-8 con las columnas del contrato."""
    dataframe = pd.DataFrame(records, columns=COLUMNS)
    path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(path, index=False, encoding="utf-8")


def run_generation(
    client: LLMClient,
    seeds: pd.DataFrame,
    *,
    output: Path,
    prompt_template: str,
    per_seed: int = DEFAULT_PER_SEED,
    split: str = DEFAULT_SPLIT,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    resume: bool = True,
    limit_seeds: int | None = None,
    seed_offset: int = 0,
) -> tuple[list[dict[str, str]], RunReport]:
    """Genera por semilla, guarda avances y permite reanudar sin duplicar IDs."""
    started = time.monotonic()
    records = load_existing_records(output) if resume else []
    done_ids = {record["id"] for record in records}
    report = RunReport(total=len(seeds), resumed=len(records))

    selected = seeds.iloc[seed_offset:]
    if limit_seeds is not None:
        selected = selected.iloc[:limit_seeds]

    for position, (_, seed) in enumerate(selected.iterrows(), 1):
        seed_report = VariationReport()
        new_records = generate_seed_variations(
            client,
            seed,
            per_seed=per_seed,
            split=split,
            prompt_template=prompt_template,
            max_attempts=max_attempts,
            existing_ids=done_ids,
            report=seed_report,
        )
        records.extend(new_records)
        done_ids.update(record["id"] for record in new_records)
        write_dataset(records, output)

        report.generated += seed_report.generated
        report.skipped += seed_report.skipped
        report.retries += seed_report.retries
        report.errors += seed_report.errors
        report.failed_ids.extend(seed_report.failed_ids)
        elapsed = time.monotonic() - started
        print(
            f"[{position}/{len(selected)}] {seed['id']}: "
            f"+{len(new_records)} variaciones, {len(records)} totales, "
            f"{elapsed:.1f}s",
            flush=True,
        )

    report.elapsed_seconds = time.monotonic() - started
    ensure_unique_ids(records)
    return records, report


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de línea de comandos."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=SEED_DIR)
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE)
    parser.add_argument("--per-seed", type=int, default=DEFAULT_PER_SEED)
    parser.add_argument(
        "--split", default=DEFAULT_SPLIT, choices=["train", "validation"]
    )
    parser.add_argument("--provider", default=DEFAULT_PROVIDER)
    parser.add_argument("--prompt", type=Path, default=PROMPT_FILE)
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    parser.add_argument("--limit-seeds", type=int)
    parser.add_argument("--seed-offset", type=int, default=0)
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--check-model", action="store_true")
    args = parser.parse_args(argv)

    client = create_client(args.provider)
    check_model = getattr(client, "check_model", None)
    if check_model is not None:
        check_model()
    if args.check_model:
        print(f"Proveedor '{args.provider}' disponible")
        return 0

    seeds = load_seeds(args.input)
    template = load_prompt_template(args.prompt)
    try:
        records, report = run_generation(
            client,
            seeds,
            output=args.output,
            prompt_template=template,
            per_seed=args.per_seed,
            split=args.split,
            max_attempts=args.max_attempts,
            resume=not args.no_resume,
            limit_seeds=args.limit_seeds,
            seed_offset=args.seed_offset,
        )
    except (GenerationError, LLMError) as exc:
        print(f"Error en la generación: {exc}", file=sys.stderr)
        return 1

    errors = validate_records(records)
    if errors:
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    print(f"Registros en {args.output}: {len(records)}")
    print(f"Generados ahora: {report.generated} · reanudados: {report.resumed}")
    print(f"Errores: {report.errors} · reintentos: {report.retries}")
    print(f"Tiempo: {report.elapsed_seconds:.1f}s")
    if report.failed_ids:
        print(f"IDs con error: {', '.join(report.failed_ids)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
