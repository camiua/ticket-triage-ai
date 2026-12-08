"""Clasifica tickets con un LLM local (T-1.15).

Reutiliza `ml/src/llm_client.py`. El proveedor y el modelo se leen de la
configuración (`LLM_PROVIDER`, `LLM_MODEL`, `OLLAMA_BASE_URL`); este módulo no
fija un modelo como decisión aprobada. La decisión P-13 sigue pendiente.

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.llm_classify --check-model
    uv run python -m ml.src.llm_classify --input ml/data/processed/validation.csv

El comando no calcula F1 ni usa `manual_test/`. Genera un CSV de predicciones
que después podrá leer `evaluate.py` (T-1.7).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ml.src.llm_client import LLMClient, LLMError, LLMRateLimitError, create_client
from ml.src.validate import load_labels, read_csv

CLASSIFICATION_FIELDS = ("product", "severity", "urgency", "frustration")
IDENTIFICATION_FIELDS = ("id", "subject", "description")
TRUE_FIELDS = ("product", "severity", "urgency", "frustration", "language")

PROMPT_FILE = Path("ml/prompts/classify_ticket.txt")
DEFAULT_INPUT = Path("ml/data/processed/validation.csv")
DEFAULT_OUTPUT = Path("ml/data/processed/llm_local_predictions.csv")
DEFAULT_PROVIDER = "ollama"
DEFAULT_MAX_ATTEMPTS = 2
DEFAULT_RATE_LIMIT_MAX_ATTEMPTS = 6
DEFAULT_RATE_LIMIT_BACKOFF_SECONDS = 2.0
DEFAULT_RATE_LIMIT_MAX_WAIT_SECONDS = 60.0

PROMPT_PLACEHOLDERS = (
    "{{subject}}",
    "{{description}}",
    "{{product_labels}}",
    "{{severity_labels}}",
    "{{urgency_labels}}",
    "{{frustration_labels}}",
)

PREDICTION_COLUMNS = [
    "id",
    "subject",
    "description",
    "language",
    "model",
    "true_product",
    "true_severity",
    "true_urgency",
    "true_frustration",
    "pred_product",
    "pred_severity",
    "pred_urgency",
    "pred_frustration",
    "valid",
    "attempts",
    "elapsed_seconds",
    "errors",
    "raw_response",
]

_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


class ClassificationError(Exception):
    """Error base de la clasificación."""


class PromptError(ClassificationError):
    """La plantilla del prompt no es válida."""


class DatasetError(ClassificationError):
    """El CSV de entrada no se puede leer o no tiene las columnas necesarias."""


class ClassificationParseError(ClassificationError):
    """La respuesta del LLM no contiene un objeto JSON válido."""


class ClassificationValidationError(ClassificationError):
    """El JSON no tiene los cuatro campos esperados o usa valores no permitidos."""


@dataclass
class AttemptError:
    """Error registrado en un intento de clasificación."""

    kind: str
    message: str


@dataclass
class Prediction:
    """Predicción de un ticket, válida o no, con su respuesta original."""

    ticket_id: str
    subject: str
    description: str
    language: str
    model: str
    true_labels: dict[str, str]
    predicted: dict[str, str]
    raw_response: str
    valid: bool
    attempts: int
    elapsed_seconds: float
    errors: list[AttemptError] = field(default_factory=list)

    @property
    def error_text(self) -> str:
        """Une los errores de todos los intentos para guardarlos en el CSV."""
        return "; ".join(f"{error.kind}: {error.message}" for error in self.errors)


@dataclass
class ClassificationReport:
    """Resumen de una ejecución, sin métricas F1."""

    total: int = 0
    valid: int = 0
    invalid: int = 0
    retries: int = 0
    json_errors: int = 0
    label_errors: int = 0
    llm_errors: int = 0
    elapsed_seconds: float = 0.0

    @property
    def valid_rate(self) -> float:
        """Porcentaje de tickets con una respuesta final válida."""
        return self.valid / self.total if self.total else 0.0


def load_prompt_template(path: Path = PROMPT_FILE) -> str:
    """Lee la plantilla versionada y comprueba que tiene todos los huecos."""
    template = path.read_text(encoding="utf-8")
    missing = [item for item in PROMPT_PLACEHOLDERS if item not in template]
    if missing:
        raise PromptError(f"Faltan placeholders en {path}: {', '.join(missing)}")
    return template


def build_prompt(template: str, row: pd.Series, labels: dict[str, list[str]]) -> str:
    """Rellena el prompt con el ticket y las listas de etiquetas permitidas."""
    replacements = {"subject": row["subject"], "description": row["description"]}
    for field_name in CLASSIFICATION_FIELDS:
        allowed = labels.get(field_name)
        if not allowed:
            raise PromptError(f"No hay valores configurados para '{field_name}'")
        replacements[f"{field_name}_labels"] = ", ".join(allowed)

    prompt = template
    for name, value in replacements.items():
        prompt = prompt.replace("{{" + name + "}}", str(value))
    return prompt


def parse_json_object(raw: str) -> dict:
    """Extrae un objeto JSON de la respuesta del LLM."""
    text = raw.strip()
    if not text:
        raise ClassificationParseError("La respuesta está vacía")

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_BLOCK.search(text)
        if match is None:
            raise ClassificationParseError(
                "La respuesta no contiene un objeto JSON"
            ) from None
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise ClassificationParseError("La respuesta no es JSON válido") from exc

    if not isinstance(data, dict):
        raise ClassificationParseError("La respuesta JSON no es un objeto")
    return data


def validate_classification(data: dict, labels: dict[str, list[str]]) -> dict[str, str]:
    """Comprueba las cuatro claves y sus valores contra `config/labels.json`."""
    expected = set(CLASSIFICATION_FIELDS)
    actual = set(data)
    problems: list[str] = []

    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing:
        problems.append(f"Faltan campos: {', '.join(missing)}")
    if extra:
        problems.append(f"Campos no permitidos: {', '.join(extra)}")

    result: dict[str, str] = {}
    for field_name in CLASSIFICATION_FIELDS:
        if field_name not in data:
            continue
        value = data[field_name]
        if not isinstance(value, str):
            problems.append(f"'{field_name}' debe ser texto")
            continue
        value = value.strip()
        if not value:
            problems.append(f"'{field_name}' está vacío")
            continue
        allowed = labels.get(field_name, [])
        if value not in allowed:
            problems.append(
                f"'{field_name}' = '{value}' no es válido "
                f"(opciones: {', '.join(allowed)})"
            )
            continue
        result[field_name] = value

    if problems:
        raise ClassificationValidationError("; ".join(problems))
    return result


def parse_classification(raw: str, labels: dict[str, list[str]]) -> dict[str, str]:
    """Convierte la respuesta del LLM en las cuatro etiquetas validadas."""
    return validate_classification(parse_json_object(raw), labels)


def load_tickets(path: Path = DEFAULT_INPUT) -> pd.DataFrame:
    """Lee validation.csv y comprueba que tiene texto y etiquetas de referencia."""
    if not path.exists():
        raise DatasetError(
            f"No existe {path}. Cuando T-1.6 genere validation.csv, vuelve a ejecutar."
        )

    dataframe = read_csv(path)
    required = [*IDENTIFICATION_FIELDS, *CLASSIFICATION_FIELDS]
    missing = [column for column in required if column not in dataframe.columns]
    if missing:
        raise DatasetError(f"Faltan columnas en {path}: {', '.join(missing)}")
    if dataframe.empty:
        raise DatasetError(f"{path} no contiene tickets")
    return dataframe


def _rate_limit_wait_seconds(
    error: LLMRateLimitError,
    *,
    attempt: int,
    base_seconds: float = DEFAULT_RATE_LIMIT_BACKOFF_SECONDS,
    max_wait_seconds: float = DEFAULT_RATE_LIMIT_MAX_WAIT_SECONDS,
) -> float:
    """Calcula espera para 429: respeta Retry-After si existe, si no backoff."""
    if error.retry_after is not None:
        return min(max(0.0, error.retry_after), max_wait_seconds)
    wait = base_seconds * (2 ** max(0, attempt - 1))
    return min(wait, max_wait_seconds)


def classify_ticket(
    client: LLMClient,
    prompt_template: str,
    row: pd.Series,
    labels: dict[str, list[str]],
    *,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    rate_limit_max_attempts: int = DEFAULT_RATE_LIMIT_MAX_ATTEMPTS,
    sleep=time.sleep,
) -> Prediction:
    """Clasifica un ticket, midiendo el tiempo de todos sus intentos."""
    if max_attempts < 1:
        raise ValueError("max_attempts debe ser mayor o igual que 1")
    if rate_limit_max_attempts < 1:
        raise ValueError("rate_limit_max_attempts debe ser mayor o igual que 1")

    prompt = build_prompt(prompt_template, row, labels)
    model = str(getattr(client, "model", ""))
    true_labels = {
        field_name: str(row.get(field_name, "")) for field_name in TRUE_FIELDS
    }
    errors: list[AttemptError] = []
    raw_response = ""
    started = time.perf_counter()
    attempts_used = 0
    rate_limit_attempts = 0

    for _ in range(1, max_attempts + 1):
        attempts_used += 1
        while True:
            try:
                raw_response = client.generate(prompt, temperature=0)
                break
            except LLMRateLimitError as exc:
                errors.append(AttemptError("llm_rate_limit", str(exc)))
                rate_limit_attempts += 1
                if rate_limit_attempts >= rate_limit_max_attempts:
                    return Prediction(
                        ticket_id=str(row["id"]),
                        subject=str(row["subject"]),
                        description=str(row["description"]),
                        language=str(row.get("language", "")),
                        model=model,
                        true_labels=true_labels,
                        predicted={},
                        raw_response=raw_response,
                        valid=False,
                        attempts=attempts_used,
                        elapsed_seconds=time.perf_counter() - started,
                        errors=errors,
                    )
                wait_seconds = _rate_limit_wait_seconds(
                    exc, attempt=rate_limit_attempts
                )
                if wait_seconds > 0:
                    sleep(wait_seconds)
                attempts_used += 1
                continue
            except LLMError as exc:
                errors.append(AttemptError("llm", str(exc)))
                raw_response = ""
                break

        if errors and errors[-1].kind == "llm":
            continue

        try:
            predicted = parse_classification(raw_response, labels)
        except ClassificationParseError as exc:
            errors.append(AttemptError("json", str(exc)))
            continue
        except ClassificationValidationError as exc:
            errors.append(AttemptError("labels", str(exc)))
            continue

        return Prediction(
            ticket_id=str(row["id"]),
            subject=str(row["subject"]),
            description=str(row["description"]),
            language=str(row.get("language", "")),
            model=model,
            true_labels=true_labels,
            predicted=predicted,
            raw_response=raw_response,
            valid=True,
            attempts=attempts_used,
            elapsed_seconds=time.perf_counter() - started,
            errors=errors,
        )

    return Prediction(
        ticket_id=str(row["id"]),
        subject=str(row["subject"]),
        description=str(row["description"]),
        language=str(row.get("language", "")),
        model=model,
        true_labels=true_labels,
        predicted={},
        raw_response=raw_response,
        valid=False,
        attempts=attempts_used,
        elapsed_seconds=time.perf_counter() - started,
        errors=errors,
    )


def _update_report(report: ClassificationReport, prediction: Prediction) -> None:
    """Acumula contadores sin calcular ninguna m?trica de calidad."""
    if prediction.valid:
        report.valid += 1
    else:
        report.invalid += 1
    report.retries += max(0, prediction.attempts - 1)
    for error in prediction.errors:
        if error.kind == "json":
            report.json_errors += 1
        elif error.kind == "labels":
            report.label_errors += 1
        elif error.kind in {"llm", "llm_rate_limit"}:
            report.llm_errors += 1


def run_classification(
    client: LLMClient,
    tickets: pd.DataFrame,
    prompt_template: str,
    labels: dict[str, list[str]],
    *,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    limit: int | None = None,
    skip_ids: set[str] | None = None,
    on_prediction: Callable[[Prediction], None] | None = None,
) -> tuple[list[Prediction], ClassificationReport]:
    """Clasifica los tickets en orden y guarda cada respuesta, válida o no.

    `skip_ids` omite tickets ya procesados (reanudación) y `on_prediction` se
    llama tras cada ticket para persistir el avance de forma incremental.
    """
    if limit is not None and limit < 0:
        raise ValueError("limit no puede ser negativo")

    selected = tickets if limit is None else tickets.head(limit)
    if skip_ids:
        selected = selected[~selected["id"].astype(str).isin(skip_ids)]
    predictions: list[Prediction] = []
    report = ClassificationReport(total=len(selected))
    started = time.perf_counter()

    for position, (_, row) in enumerate(selected.iterrows(), 1):
        prediction = classify_ticket(
            client,
            prompt_template,
            row,
            labels,
            max_attempts=max_attempts,
        )
        predictions.append(prediction)
        _update_report(report, prediction)
        if on_prediction is not None:
            on_prediction(prediction)
        status = "OK" if prediction.valid else "INVÁLIDA"
        print(
            f"[{position}/{report.total}] {prediction.ticket_id}: {status} "
            f"({prediction.elapsed_seconds:.1f}s)",
            flush=True,
        )

    report.elapsed_seconds = time.perf_counter() - started
    return predictions, report


def predictions_to_records(predictions: list[Prediction]) -> list[dict[str, object]]:
    """Convierte las predicciones en filas listas para el CSV de salida."""
    records = []
    for prediction in predictions:
        record: dict[str, object] = {
            "id": prediction.ticket_id,
            "subject": prediction.subject,
            "description": prediction.description,
            "language": prediction.language,
            "model": prediction.model,
            "valid": prediction.valid,
            "attempts": prediction.attempts,
            "elapsed_seconds": round(prediction.elapsed_seconds, 3),
            "errors": prediction.error_text,
            "raw_response": prediction.raw_response,
        }
        for field_name in CLASSIFICATION_FIELDS:
            record[f"true_{field_name}"] = prediction.true_labels.get(field_name, "")
            record[f"pred_{field_name}"] = prediction.predicted.get(field_name, "")
        records.append(record)
    return records


def write_predictions(predictions: list[Prediction], path: Path) -> None:
    """Escribe las predicciones y conserva las respuestas inválidas."""
    dataframe = pd.DataFrame(predictions_to_records(predictions))
    dataframe = dataframe.reindex(columns=PREDICTION_COLUMNS)
    path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(path, index=False, encoding="utf-8")


class PredictionCheckpoint:
    """Persiste cada predicción en el CSV y permite reanudar sin duplicar.

    Reescribe el archivo de forma atómica tras cada ticket, de modo que una
    ejecución interrumpida conserva todo lo ya clasificado.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.records: list[dict[str, object]] = []
        self.done_ids: set[str] = set()

    def resume(self) -> None:
        """Carga las predicciones ya guardadas para no repetir esos tickets."""
        if not self.path.exists():
            return
        for record in read_csv(self.path).to_dict("records"):
            ticket_id = str(record["id"])
            if ticket_id in self.done_ids:
                continue
            self.records.append(record)
            self.done_ids.add(ticket_id)

    def add(self, prediction: Prediction) -> None:
        """Añade una predicción nueva y reescribe el CSV al instante."""
        if prediction.ticket_id in self.done_ids:
            return
        self.records.append(predictions_to_records([prediction])[0])
        self.done_ids.add(prediction.ticket_id)
        self._dump()

    def write_ordered(self, ticket_ids: list[str]) -> None:
        """Escribe el CSV en el orden de entrada, sin duplicados ni huecos."""
        by_id = {str(record["id"]): record for record in self.records}
        self.records = [
            by_id[ticket_id] for ticket_id in ticket_ids if ticket_id in by_id
        ]
        self._dump()

    def _dump(self) -> None:
        dataframe = pd.DataFrame(self.records).reindex(columns=PREDICTION_COLUMNS)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        dataframe.to_csv(temporary, index=False, encoding="utf-8")
        os.replace(temporary, self.path)


def report_from_records(
    records: list[dict[str, object]], elapsed_seconds: float = 0.0
) -> ClassificationReport:
    """Reconstruye el resumen de una ejecución a partir de las filas del CSV."""
    report = ClassificationReport(total=len(records), elapsed_seconds=elapsed_seconds)
    for record in records:
        if str(record.get("valid", "")).strip().lower() == "true":
            report.valid += 1
        else:
            report.invalid += 1
        try:
            attempts = int(float(record.get("attempts", 1)))
        except (TypeError, ValueError):
            attempts = 1
        report.retries += max(0, attempts - 1)
        for part in str(record.get("errors", "") or "").split("; "):
            if part.startswith("json:"):
                report.json_errors += 1
            elif part.startswith("labels:"):
                report.label_errors += 1
            elif part.startswith(("llm:", "llm_rate_limit:")):
                report.llm_errors += 1
    return report


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de línea de comandos."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--prompt", type=Path, default=PROMPT_FILE)
    parser.add_argument("--provider", default=None)
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--check-model", action="store_true")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Reanuda desde el CSV de salida y guarda el avance tras cada ticket.",
    )
    args = parser.parse_args(argv)

    provider = args.provider or os.getenv("LLM_PROVIDER") or DEFAULT_PROVIDER
    try:
        if args.check_model:
            client = create_client(provider)
            check_model = getattr(client, "check_model", None)
            if check_model is not None:
                check_model()
            print(f"Proveedor '{provider}' disponible")
            return 0

        tickets = load_tickets(args.input)
        template = load_prompt_template(args.prompt)
        labels = load_labels()

        client = create_client(provider)
        check_model = getattr(client, "check_model", None)
        if check_model is not None:
            check_model()

        checkpoint = PredictionCheckpoint(args.output) if args.resume else None
        skip_ids: set[str] | None = None
        if checkpoint is not None:
            checkpoint.resume()
            skip_ids = set(checkpoint.done_ids)
            if skip_ids:
                print(
                    f"Reanudando: {len(skip_ids)} tickets ya clasificados, se omiten."
                )

        predictions, report = run_classification(
            client,
            tickets,
            template,
            labels,
            max_attempts=args.max_attempts,
            limit=args.limit,
            skip_ids=skip_ids,
            on_prediction=checkpoint.add if checkpoint is not None else None,
        )
        if checkpoint is not None:
            checkpoint.write_ordered([str(ticket_id) for ticket_id in tickets["id"]])
            report = report_from_records(checkpoint.records, report.elapsed_seconds)
        else:
            write_predictions(predictions, args.output)
    except (ClassificationError, LLMError, ValueError) as exc:
        print(f"Error en la clasificación: {exc}", file=sys.stderr)
        return 1

    print(f"Predicciones en {args.output}: {report.total}")
    print(
        f"Válidas: {report.valid} · inválidas: {report.invalid} · "
        f"tasa de validez: {report.valid_rate:.1%}"
    )
    print(
        f"Reintentos: {report.retries} · errores JSON: {report.json_errors} · "
        f"errores de etiquetas: {report.label_errors} · errores LLM: {report.llm_errors}"
    )
    print(f"Tiempo: {report.elapsed_seconds:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
