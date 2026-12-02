import pandas as pd

from ml.src.split import (
    load_manual_test_ids,
    load_training_pool,
    seed_id,
    split_dataset,
)


def fake_dataset() -> pd.DataFrame:
    """10 semillas por producto, cada una con 2 variaciones (que llevan el ID de su semilla)."""
    rows = []
    number = 1
    for product in ["Archive", "Data Lakes", "Documents", "Backup", "ILM"]:
        for _ in range(10):
            base = f"TCK-{number:04d}"
            rows.append({"id": base, "product": product, "source": "seed"})
            for v in (1, 2):
                rows.append(
                    {
                        "id": f"{base}-V{v:02d}",
                        "product": product,
                        "source": "generated",
                    }
                )
            number += 1
    return pd.DataFrame(rows)


def test_seed_id() -> None:
    assert seed_id("TCK-0001") == "TCK-0001"
    assert seed_id("TCK-0001-V03") == "TCK-0001"


def test_no_manual_test_ticket_in_training_data() -> None:
    # Con los archivos reales del repositorio: el test manual nunca entra en el entrenamiento (D-7).
    training_ids = set(load_training_pool()["id"])
    assert training_ids.isdisjoint(load_manual_test_ids())


def test_variations_stay_with_their_seed() -> None:
    train, validation = split_dataset(fake_dataset())
    train_groups = set(train["id"].map(seed_id))
    validation_groups = set(validation["id"].map(seed_id))
    assert train_groups.isdisjoint(validation_groups)


def test_every_product_in_both_sets() -> None:
    train, validation = split_dataset(fake_dataset())
    products = {"Archive", "Data Lakes", "Documents", "Backup", "ILM"}
    assert set(train["product"]) == products
    assert set(validation["product"]) == products


def test_split_is_reproducible() -> None:
    first_train, _ = split_dataset(fake_dataset())
    second_train, _ = split_dataset(fake_dataset())
    assert list(first_train["id"]) == list(second_train["id"])


def test_split_column_is_set() -> None:
    train, validation = split_dataset(fake_dataset())
    assert set(train["split"]) == {"train"}
    assert set(validation["split"]) == {"validation"}
