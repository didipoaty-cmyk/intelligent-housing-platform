import random
import json
import pandas as pd

from pathlib import Path
from datetime import datetime, timedelta

# ============================================================
# 1. CONFIGURATION
# ============================================================

SEED = 42
random.seed(SEED)

ANOMALY_RATE = 0.05

BASE_DIR = Path(__file__).resolve().parent.parent

NOMINAL_DIR = BASE_DIR / "data" / "nominal"
RAW_DIR = BASE_DIR / "data" / "raw"
VALIDATION_DIR = BASE_DIR / "data" / "validation"

RAW_DIR.mkdir(parents=True, exist_ok=True)
VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

ANOMALY_LOG = []

DATASETS = {
    "residences": ("residences.json", "residence_id"),
    "logements": ("logements.csv", "logement_id"),
    "demandeurs": ("demandeurs.csv", "demandeur_id"),
    "demandes_logement": (
        "demandes_logement.json", "demande_id"
    ),
    "contrats_location": (
        "contrats_location.csv", "contrat_id"
    ),
    "historique_disponibilites": (
        "historique_disponibilites.csv", "historique_id"
    )
}


# ============================================================
# 2. CHARGEMENT ET ENREGISTREMENT
# ============================================================

def load_dataset(filename):

    path = NOMINAL_DIR / filename

    if path.suffix == ".json":

        with open(path, encoding="utf-8") as file:
            df = pd.DataFrame(json.load(file))

    else:

        df = pd.read_csv(path, encoding="utf-8")

    # Autoriser les types heterogenes dans les sources.

    df = df.astype(object)
    df = df.where(pd.notna(df), None)

    return df


def save_dataset(df, filename):

    path = RAW_DIR / filename

    if path.suffix == ".json":

        df.to_json(
            path,
            orient="records",
            force_ascii=False,
            indent=2
        )

    else:

        df.to_csv(
            path,
            index=False,
            encoding="utf-8"
        )


# ============================================================
# 3. JOURNALISATION DES ANOMALIES
# ============================================================

def log_anomaly(
    dataset,
    record_id,
    anomaly_type,
    column,
    original_value,
    corrupted_value
):

    ANOMALY_LOG.append({
        "anomaly_id": f"ANO{len(ANOMALY_LOG) + 1:06d}",
        "dataset": dataset,
        "record_id": record_id,
        "anomaly_type": anomaly_type,
        "column": column,
        "original_value": original_value,
        "corrupted_value": corrupted_value
    })


def update_value(
    df,
    index,
    dataset,
    pk,
    column,
    new_value,
    anomaly_type
):

    original_value = df.at[index, column]

    log_anomaly(
        dataset,
        df.at[index, pk],
        anomaly_type,
        column,
        original_value,
        new_value
    )

    df.at[index, column] = new_value


# ============================================================
# 4. FONCTIONS DE GENERATION DES ANOMALIES
# ============================================================

def corrupt_encoding(value):

    return str(value).encode("utf-8").decode("latin-1")


def corrupt_date(value):

    date = datetime.fromisoformat(str(value))

    return date.strftime("%d/%m/%Y %H:%M:%S")


def corrupt_amount(value):

    amount = f"{float(value):,.2f}"

    amount = (
        amount.replace(",", " ")
        .replace(".", ",")
    )

    return amount + " €"


def corrupt_boolean(value):

    return random.choice(
        ["Oui", "1", 1]
        if value is True
        else ["Non", "0", 0]
    )


def add_spaces(value):

    return f"  {value}  "


def corrupt_case(value):

    return str(value).lower()


# ============================================================
# 5. CONFIGURATION DES ANOMALIES PAR DATASET
# ============================================================

ANOMALY_RULES = {

    "residences": [

        ("AN04_ESPACES", "ville", add_spaces),

        ("AN05_CASSE", "region", corrupt_case),

        ("AN08_ENCODAGE", "nom_residence", corrupt_encoding),

        ("AN03_NULL", "nom_residence", lambda x: None),

        ("AN06_DATE", "date_creation", corrupt_date),

        ("AN14_NULL_STRING", "adresse", lambda x: "N/A"),

        ("AN11_CODE_POSTAL", "code_postal", lambda x: "ABC12")
    ],

    "logements": [

        ("AN07_MONTANT", "loyer_mensuel", corrupt_amount),

        ("AN07_MONTANT", "charges_mensuelles", corrupt_amount),

        ("AN09_BOOLEAN", "meuble", corrupt_boolean),

        ("AN09_BOOLEAN", "parking", corrupt_boolean),

        ("AN10_FK", "residence_id", lambda x: "RES999999"),

        ("AN11_STATUT", "statut_logement", lambda x: "INCONNU"),

        ("AN12_MONTANT_NEGATIF", "loyer_mensuel",
         lambda x: -abs(float(x))),

        ("AN16_TYPE", "surface_m2", lambda x: "inconnue"),

        ("AN03_NULL", "typologie", lambda x: None),

        ("AN05_CASSE", "typologie", corrupt_case),

        ("AN15_INCOHERENCE", "statut_logement",
         lambda x: "DISPONIBLE" if x == "OCCUPE" else "OCCUPE")
    ],

    "demandeurs": [

        ("AN04_ESPACES", "nom", add_spaces),

        ("AN05_CASSE", "prenom", corrupt_case),

        ("AN08_ENCODAGE", "prenom", corrupt_encoding),

        ("AN03_NULL", "email", lambda x: None),

        ("AN14_NULL_STRING", "ville_actuelle", lambda x: "N/A"),

        ("AN11_EMAIL", "email", lambda x: "email_invalide"),

        ("AN06_DATE", "date_inscription", corrupt_date),

        ("AN11_STATUT", "statut_demandeur", lambda x: "UNKNOWN")
    ],

    "demandes_logement": [

        ("AN06_DATE", "date_creation", corrupt_date),

        ("AN07_MONTANT", "budget_max", corrupt_amount),

        ("AN12_BUDGET_NEGATIF", "budget_max",
         lambda x: -abs(float(x))),

        ("AN11_STATUT", "statut_demande", lambda x: "INCONNU"),

        ("AN10_FK", "demandeur_id", lambda x: "DMR999999"),

        ("AN16_TYPE", "surface_min", lambda x: "inconnue"),

        ("AN09_BOOLEAN", "meuble_souhaite", corrupt_boolean),

        ("AN04_ESPACES", "ville_souhaitee", add_spaces),

        ("AN03_NULL", "budget_max", lambda x: None),

        ("AN14_NULL_STRING", "typologie_souhaitee", lambda x: "N/A")
    ],

    "contrats_location": [

        ("AN07_MONTANT", "loyer_contractuel", corrupt_amount),

        ("AN12_MONTANT_NEGATIF", "loyer_contractuel",
         lambda x: -abs(float(x))),

        ("AN10_FK", "logement_id", lambda x: "LOG999999"),

        ("AN10_FK", "demandeur_id", lambda x: "DMR999999"),

        ("AN06_DATE", "date_signature", corrupt_date),

        ("AN11_STATUT", "statut_contrat", lambda x: "INCONNU"),

        ("AN03_NULL", "date_debut", lambda x: None),

        ("AN16_TYPE", "charges_contractuelles", lambda x: "inconnue")
    ],

    "historique_disponibilites": [

        ("AN11_STATUT", "nouveau_statut", lambda x: "INCONNU"),

        ("AN10_FK", "logement_id", lambda x: "LOG999999"),

        ("AN06_DATE", "date_debut_statut", corrupt_date),

        ("AN03_NULL", "nouveau_statut", lambda x: None),

        ("AN05_CASSE", "source_modification", corrupt_case),

        ("AN14_NULL_STRING", "motif_changement", lambda x: "N/A")
    ]
}


# ============================================================
# 6. ANOMALIES TEMPORELLES
# ============================================================

def inject_invalid_contract_date(df, index, dataset, pk):

    start = datetime.fromisoformat(
        str(df.at[index, "date_debut"])
    )

    invalid_end = start - timedelta(days=30)

    update_value(
        df,
        index,
        dataset,
        pk,
        "date_fin",
        invalid_end.strftime("%Y-%m-%d"),
        "AN13_DATE_INCOHERENTE"
    )


def inject_history_overlap(df, index, dataset, pk):

    start = datetime.fromisoformat(
        str(df.at[index, "date_debut_statut"])
    )

    invalid_start = start - timedelta(days=10)

    update_value(
        df,
        index,
        dataset,
        pk,
        "date_debut_statut",
        invalid_start.strftime("%Y-%m-%d %H:%M:%S"),
        "AN13_CHEVAUCHEMENT"
    )


# ============================================================
# 7. INJECTION DES DOUBLONS
# ============================================================

def inject_exact_duplicate(df, index, dataset, pk):

    duplicate = df.loc[index].copy()

    log_anomaly(
        dataset,
        duplicate[pk],
        "AN01_DOUBLON_EXACT",
        "*",
        None,
        "Ligne dupliquee"
    )

    return duplicate


def inject_primary_key_duplicate(df, index, dataset, pk):

    duplicate = df.loc[index].copy()

    columns = {
        "residences": "nom_residence",
        "logements": "loyer_mensuel",
        "demandeurs": "nom",
        "demandes_logement": "budget_max",
        "contrats_location": "loyer_contractuel",
        "historique_disponibilites": "source_modification"
    }

    column = columns[dataset]

    original = duplicate[column]

    if isinstance(original, (int, float)):

        new_value = round(float(original) * 1.15, 2)

    elif dataset == "historique_disponibilites":

        new_value = (
            "CRM" if original != "CRM" else "ERP"
        )

    else:

        new_value = f"{original}_MODIFIE"

    duplicate[column] = new_value

    log_anomaly(
        dataset,
        duplicate[pk],
        "AN02_DOUBLON_PK",
        column,
        original,
        new_value
    )

    return duplicate


# ============================================================
# 8. INJECTION PRINCIPALE PAR DATASET
# ============================================================

def inject_anomalies(df, dataset, pk):

    df = df.copy()

    initial_count = len(df)

    target = round(initial_count * ANOMALY_RATE)

    selected_indices = random.sample(
        list(df.index),
        target
    )

    duplicates = []

    for index in selected_indices:

        anomaly_choice = random.random()

        # 10 % des anomalies : doublons exacts.

        if anomaly_choice < 0.10:

            duplicates.append(
                inject_exact_duplicate(
                    df, index, dataset, pk
                )
            )

            continue

        # 10 % des anomalies : doublons sur PK.

        if anomaly_choice < 0.20:

            duplicates.append(
                inject_primary_key_duplicate(
                    df, index, dataset, pk
                )
            )

            continue

        # Anomalies temporelles specifiques.

        if anomaly_choice < 0.35:

            if dataset == "contrats_location":

                inject_invalid_contract_date(
                    df, index, dataset, pk
                )

                continue

            if (
                dataset == "historique_disponibilites"
                and df.at[index, "ancien_statut"] is not None
            ):

                inject_history_overlap(
                    df, index, dataset, pk
                )

                continue

        # Anomalies sur les attributs.

        rules = ANOMALY_RULES[dataset].copy()

        random.shuffle(rules)

        injected = False

        for anomaly_type, column, transform in rules:

            original_value = df.at[index, column]

            if original_value is None:
                continue

            try:

                corrupted_value = transform(original_value)

                # Ne pas journaliser une valeur inchangee.

                if (
                    type(corrupted_value) is type(original_value)
                    and corrupted_value == original_value
                ):
                    continue

                update_value(
                    df,
                    index,
                    dataset,
                    pk,
                    column,
                    corrupted_value,
                    anomaly_type
                )

                injected = True

                break

            except (ValueError, TypeError, UnicodeError):

                continue

        # Solution de secours si aucune regle applicable.

        if not injected:

            duplicates.append(
                inject_exact_duplicate(
                    df, index, dataset, pk
                )
            )

    if duplicates:

        df = pd.concat(
            [df, pd.DataFrame(duplicates)],
            ignore_index=True
        )

    # Melanger les lignes pour simuler un export source.

    df = df.sample(
        frac=1,
        random_state=SEED
    ).reset_index(drop=True)

    return df


# ============================================================
# 9. RAPPORT DES ANOMALIES
# ============================================================

def save_anomaly_report():

    report = pd.DataFrame(ANOMALY_LOG)

    report.to_csv(
        VALIDATION_DIR / "injected_anomalies_log.csv",
        index=False,
        encoding="utf-8"
    )

    summary = (
        report.groupby(
            ["dataset", "anomaly_type"]
        )
        .size()
        .reset_index(name="anomaly_count")
    )

    summary.to_csv(
        VALIDATION_DIR / "injected_anomalies_summary.csv",
        index=False,
        encoding="utf-8"
    )

    print("\n" + "=" * 70)
    print("REPARTITION DES ANOMALIES")
    print("=" * 70)

    print(
        report["anomaly_type"]
        .value_counts()
        .to_string()
    )

    print(f"\nTotal anomalies : {len(report):,}")


# ============================================================
# 10. CONTROLE PREALABLE
# ============================================================

def check_validation_status():

    path = VALIDATION_DIR / "validation_summary.json"

    if not path.exists():

        raise SystemExit(
            "Executez validate_data.py avant "
            "d'injecter les anomalies."
        )

    with open(path, encoding="utf-8") as file:

        summary = json.load(file)

    if summary.get("status") != "PASS":

        raise SystemExit(
            "Les donnees nominales ne sont pas valides."
        )


# ============================================================
# 11. EXECUTION PRINCIPALE
# ============================================================

def main():

    ANOMALY_LOG.clear()

    random.seed(SEED)

    check_validation_status()

    print("=" * 70)
    print("INTELLIGENT HOUSING PLATFORM")
    print("Injection des anomalies")
    print("=" * 70)

    results = []

    for dataset, (filename, pk) in DATASETS.items():

        print(f"\nTraitement : {dataset}")

        df = load_dataset(filename)

        nominal_count = len(df)

        anomalies_before = len(ANOMALY_LOG)

        corrupted_df = inject_anomalies(
            df,
            dataset,
            pk
        )

        anomaly_count = (
            len(ANOMALY_LOG) - anomalies_before
        )

        save_dataset(corrupted_df, filename)

        results.append({
            "dataset": dataset,
            "nominal_rows": nominal_count,
            "raw_rows": len(corrupted_df),
            "injected_anomalies": anomaly_count,
            "anomaly_rate_pct": round(
                anomaly_count / nominal_count * 100,
                2
            )
        })

        print(f"Lignes nominales : {nominal_count:,}")
        print(f"Lignes raw       : {len(corrupted_df):,}")
        print(f"Anomalies        : {anomaly_count:,}")

    volume_report = pd.DataFrame(results)

    volume_report.to_csv(
        VALIDATION_DIR / "raw_volume_report.csv",
        index=False,
        encoding="utf-8"
    )

    save_anomaly_report()

    print("\n" + "=" * 70)
    print("INJECTION TERMINEE")
    print("=" * 70)

    print(volume_report.to_string(index=False))

    print(f"\nFichiers sources : {RAW_DIR}")
    print(f"Rapports         : {VALIDATION_DIR}")


if __name__ == "__main__":
    main()