import json
import pandas as pd

from pathlib import Path

# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

NOMINAL_DIR = BASE_DIR / "data" / "nominal"
VALIDATION_DIR = BASE_DIR / "data" / "validation"

VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

REFERENCE_DATE = pd.Timestamp("2026-12-10")

EXPECTED_VOLUMES = {
    "residences": 150,
    "logements": 5000,
    "demandeurs": 3000,
    "demandes_logement": 8000,
    "contrats_location": 10000,
    "historique_disponibilites": 30000
}

RESULTS = []

# ============================================================
# 2. CHARGEMENT DES DONNEES
# ============================================================

def load_csv(filename):
    return pd.read_csv(
        NOMINAL_DIR / filename,
        encoding="utf-8",
        dtype={"code_postal": str}
    )


def load_json(filename):

    with open(
        NOMINAL_DIR / filename,
        encoding="utf-8"
    ) as file:
        return pd.DataFrame(json.load(file))


def load_datasets():

    return {
        "residences": load_json("residences.json"),
        "logements": load_csv("logements.csv"),
        "demandeurs": load_csv("demandeurs.csv"),
        "demandes_logement": load_json(
            "demandes_logement.json"
        ),
        "contrats_location": load_csv(
            "contrats_location.csv"
        ),
        "historique_disponibilites": load_csv(
            "historique_disponibilites.csv"
        )
    }


# ============================================================
# 3. ENREGISTREMENT DES CONTROLES
# ============================================================

def register_check(dataset, rule, errors):

    errors = int(errors)

    status = "PASS" if errors == 0 else "FAIL"

    RESULTS.append({
        "dataset": dataset,
        "rule": rule,
        "errors": errors,
        "status": status
    })

    print(
        f"[{status}] {dataset:<30} "
        f"{rule:<45} Errors: {errors}"
    )


# ============================================================
# 4. CONTROLES GENERIQUES
# ============================================================

def check_volume(name, df):

    errors = abs(len(df) - EXPECTED_VOLUMES[name])

    register_check(name, "Volume attendu", errors)


def check_primary_key(name, df, column):

    register_check(
        name,
        f"Unicite PK : {column}",
        df[column].duplicated().sum()
    )

    register_check(
        name,
        f"Completude PK : {column}",
        df[column].isna().sum()
    )


def check_duplicates(name, df):

    register_check(
        name,
        "Doublons exacts",
        df.duplicated().sum()
    )


def check_required_columns(name, df, columns):

    for column in columns:

        if column not in df.columns:

            register_check(
                name,
                f"Colonne absente : {column}",
                1
            )

            continue

        invalid = (
            df[column].isna()
            | df[column].astype(str).str.strip().eq("")
        )

        register_check(
            name,
            f"Completude : {column}",
            invalid.sum()
        )


def check_foreign_key(
    name,
    df,
    column,
    parent_df,
    parent_column,
    nullable=False
):

    invalid = ~df[column].isin(
        parent_df[parent_column]
    )

    if nullable:
        invalid = invalid & df[column].notna()

    register_check(
        name,
        f"Integrite FK : {column}",
        invalid.sum()
    )


def check_allowed_values(
    name,
    df,
    column,
    allowed_values,
    nullable=False
):

    invalid = ~df[column].isin(allowed_values)

    if nullable:
        invalid = invalid & df[column].notna()

    register_check(
        name,
        f"Valeurs autorisees : {column}",
        invalid.sum()
    )


def check_numeric(
    name,
    df,
    column,
    strictly_positive=True,
    nullable=False
):

    values = pd.to_numeric(
        df[column],
        errors="coerce"
    )

    if strictly_positive:
        invalid = values.isna() | (values <= 0)
    else:
        invalid = values.isna() | (values < 0)

    if nullable:
        invalid = invalid & df[column].notna()

    register_check(
        name,
        f"Validite numerique : {column}",
        invalid.sum()
    )


def check_date_format(
    name,
    df,
    column,
    date_format,
    nullable=False
):

    dates = pd.to_datetime(
        df[column],
        format=date_format,
        errors="coerce"
    )

    invalid = dates.isna()

    if nullable:
        invalid = invalid & df[column].notna()

    register_check(
        name,
        f"Format temporel : {column}",
        invalid.sum()
    )


def check_date_order(
    name,
    df,
    start_column,
    end_column,
    strict=False
):

    start = pd.to_datetime(
        df[start_column],
        errors="coerce"
    )

    end = pd.to_datetime(
        df[end_column],
        errors="coerce"
    )

    if strict:
        invalid = end.notna() & (end <= start)
    else:
        invalid = end.notna() & (end < start)

    register_check(
        name,
        f"Ordre : {start_column} / {end_column}",
        invalid.sum()
    )


# ============================================================
# 5. VALIDATION DES RESIDENCES
# ============================================================

def validate_residences(df):

    name = "residences"

    check_primary_key(name, df, "residence_id")

    check_required_columns(
        name,
        df,
        [
            "nom_residence",
            "adresse",
            "ville",
            "code_postal",
            "region",
            "date_creation"
        ]
    )

    invalid_cp = ~df["code_postal"].astype(str).str.fullmatch(
        r"\d{5}",
        na=False
    )

    register_check(
        name,
        "Format code postal",
        invalid_cp.sum()
    )

    check_date_format(
        name, df, "date_creation",
        "%Y-%m-%d %H:%M:%S"
    )


# ============================================================
# 6. VALIDATION DES LOGEMENTS
# ============================================================

def validate_logements(df, residences):

    name = "logements"

    check_primary_key(name, df, "logement_id")

    check_foreign_key(
        name,
        df,
        "residence_id",
        residences,
        "residence_id"
    )

    check_required_columns(
        name,
        df,
        [
            "reference_logement",
            "typologie",
            "surface_m2",
            "nombre_pieces",
            "nombre_chambres",
            "etage",
            "loyer_mensuel",
            "charges_mensuelles",
            "depot_garantie",
            "meuble",
            "balcon",
            "parking",
            "ascenseur",
            "accessible_pmr",
            "statut_logement",
            "date_creation",
            "date_modification"
        ]
    )

    register_check(
        name,
        "Unicite reference commerciale",
        df["reference_logement"].duplicated().sum()
    )

    check_allowed_values(
        name,
        df,
        "typologie",
        ["STUDIO", "T1", "T2", "T3", "T4", "T5"]
    )

    check_allowed_values(
        name,
        df,
        "statut_logement",
        ["DISPONIBLE", "OCCUPE", "RESERVE", "MAINTENANCE"]
    )

    check_allowed_values(
        name,
        df,
        "classe_energetique",
        ["A", "B", "C", "D", "E", "F", "G"],
        nullable=True
    )

    for column in [
        "surface_m2",
        "loyer_mensuel",
        "nombre_pieces"
    ]:
        check_numeric(name, df, column)

    for column in [
        "charges_mensuelles",
        "depot_garantie",
        "nombre_chambres"
    ]:
        check_numeric(
            name,
            df,
            column,
            strictly_positive=False
        )

    for column in [
        "meuble", "balcon", "parking",
        "ascenseur", "accessible_pmr"
    ]:
        check_allowed_values(
            name, df, column, [True, False]
        )

    check_date_format(
        name, df, "date_disponibilite",
        "%Y-%m-%d", nullable=True
    )

    for column in ["date_creation", "date_modification"]:
        check_date_format(
            name, df, column, "%Y-%m-%d %H:%M:%S"
        )

    check_date_order(
        name,
        df,
        "date_creation",
        "date_modification"
    )


# ============================================================
# 7. VALIDATION DES DEMANDEURS
# ============================================================

def validate_demandeurs(df):

    name = "demandeurs"

    check_primary_key(name, df, "demandeur_id")

    check_required_columns(
        name,
        df,
        [
            "nom",
            "prenom",
            "email",
            "date_inscription",
            "statut_demandeur"
        ]
    )

    invalid_email = ~df["email"].astype(str).str.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        na=False
    )

    register_check(
        name,
        "Format email",
        invalid_email.sum()
    )

    check_allowed_values(
        name,
        df,
        "statut_demandeur",
        ["ACTIF", "INACTIF"]
    )

    check_date_format(
        name, df, "date_inscription",
        "%Y-%m-%d %H:%M:%S"
    )


# ============================================================
# 8. VALIDATION DES DEMANDES
# ============================================================

def validate_demandes(df, demandeurs):

    name = "demandes_logement"

    check_primary_key(name, df, "demande_id")

    check_foreign_key(
        name,
        df,
        "demandeur_id",
        demandeurs,
        "demandeur_id"
    )

    check_required_columns(
        name,
        df,
        [
            "ville_souhaitee",
            "budget_max",
            "statut_demande",
            "canal_demande",
            "date_creation",
            "date_modification"
        ]
    )

    check_numeric(name, df, "budget_max")

    check_numeric(
        name, df, "surface_min",
        nullable=True
    )

    check_numeric(
        name, df, "nombre_chambres_min",
        strictly_positive=False,
        nullable=True
    )

    check_allowed_values(
        name,
        df,
        "statut_demande",
        [
            "NOUVELLE",
            "EN_COURS",
            "EN_ATTENTE",
            "ACCEPTEE",
            "REFUSEE",
            "ANNULEE"
        ]
    )

    check_allowed_values(
        name,
        df,
        "canal_demande",
        ["WEB", "EMAIL", "TELEPHONE", "AGENCE"]
    )

    check_allowed_values(
        name,
        df,
        "typologie_souhaitee",
        ["STUDIO", "T1", "T2", "T3", "T4", "T5"],
        nullable=True
    )

    for column in [
        "meuble_souhaite",
        "parking_souhaite",
        "accessibilite_pmr_requise"
    ]:
        check_allowed_values(
            name, df, column,
            [True, False], nullable=True
        )

    check_date_format(
        name, df, "date_emmenagement_souhaitee",
        "%Y-%m-%d", nullable=True
    )

    for column in ["date_creation", "date_modification"]:
        check_date_format(
            name, df, column, "%Y-%m-%d %H:%M:%S"
        )

    check_date_format(
        name, df, "date_cloture",
        "%Y-%m-%d %H:%M:%S", nullable=True
    )

    check_date_order(
        name, df,
        "date_creation", "date_cloture"
    )

    check_date_order(
        name, df,
        "date_creation", "date_modification"
    )

    closed = df["statut_demande"].isin(
        ["ACCEPTEE", "REFUSEE", "ANNULEE"]
    )

    register_check(
        name,
        "Date de cloture obligatoire",
        (closed & df["date_cloture"].isna()).sum()
    )


# ============================================================
# 9. VALIDATION DES CONTRATS
# ============================================================

def validate_contrats(
    df,
    logements,
    demandeurs,
    demandes
):

    name = "contrats_location"

    check_primary_key(name, df, "contrat_id")

    check_foreign_key(
        name, df, "logement_id",
        logements, "logement_id"
    )

    check_foreign_key(
        name, df, "demandeur_id",
        demandeurs, "demandeur_id"
    )

    check_foreign_key(
        name, df, "demande_id",
        demandes, "demande_id",
        nullable=True
    )

    check_required_columns(
        name,
        df,
        [
            "type_contrat",
            "date_signature",
            "date_debut",
            "loyer_contractuel",
            "charges_contractuelles",
            "depot_garantie",
            "statut_contrat",
            "date_creation",
            "date_modification"
        ]
    )

    check_numeric(name, df, "loyer_contractuel")

    for column in [
        "charges_contractuelles",
        "depot_garantie"
    ]:
        check_numeric(
            name, df, column,
            strictly_positive=False
        )

    check_allowed_values(
        name, df, "statut_contrat",
        ["A_VENIR", "ACTIF", "TERMINE", "RESILIE"]
    )

    check_allowed_values(
        name, df, "type_contrat",
        ["MEUBLE", "NON_MEUBLE", "ETUDIANT", "MOBILITE"]
    )

    for column in ["date_signature", "date_debut"]:
        check_date_format(
            name, df, column, "%Y-%m-%d"
        )

    check_date_format(
        name, df, "date_fin",
        "%Y-%m-%d", nullable=True
    )

    for column in ["date_creation", "date_modification"]:
        check_date_format(
            name, df, column, "%Y-%m-%d %H:%M:%S"
        )

    check_date_order(
        name, df, "date_creation", "date_modification"
    )

    check_date_order(
        name, df, "date_signature", "date_debut"
    )

    check_date_order(
        name, df, "date_debut", "date_fin",
        strict=True
    )

    # Une demande ne peut aboutir qu'a un contrat.

    register_check(
        name,
        "Unicite demande associee",
        df["demande_id"].dropna().duplicated().sum()
    )

    # Un seul contrat actif par logement.

    actifs = df[df["statut_contrat"] == "ACTIF"]

    register_check(
        name,
        "Un seul contrat actif par logement",
        actifs["logement_id"].duplicated().sum()
    )

    # Coherence entre statut et dates du contrat.

    debut = pd.to_datetime(df["date_debut"], errors="coerce")
    fin = pd.to_datetime(df["date_fin"], errors="coerce")

    actifs_invalides = (
        df["statut_contrat"].eq("ACTIF")
        & (
            (debut > REFERENCE_DATE)
            | (fin.notna() & (fin <= REFERENCE_DATE))
        )
    )

    register_check(
        name,
        "Coherence temporelle contrats actifs",
        actifs_invalides.sum()
    )

    # Verification des chevauchements.

    contrats = df.copy()

    contrats["debut"] = debut
    contrats["fin"] = fin.fillna(pd.Timestamp("2262-01-01"))

    contrats = contrats.sort_values(
        ["logement_id", "debut"]
    )

    contrats["fin_max_precedente"] = (
        contrats.groupby("logement_id")["fin"]
        .transform(lambda s: s.cummax().shift())
    )

    chevauchements = (
        contrats["debut"]
        < contrats["fin_max_precedente"]
    )

    register_check(
        name,
        "Chevauchement des contrats",
        chevauchements.sum()
    )

    # Coherence entre demandeur et demande.

    association = df[
        df["demande_id"].notna()
    ].merge(
        demandes[
            ["demande_id", "demandeur_id", "statut_demande"]
        ],
        on="demande_id",
        how="left",
        suffixes=("_contrat", "_demande")
    )

    register_check(
        name,
        "Coherence demandeur / demande",
        (
            association["demandeur_id_contrat"]
            != association["demandeur_id_demande"]
        ).sum()
    )

    register_check(
        name,
        "Demande associee acceptee",
        (
            association["statut_demande"] != "ACCEPTEE"
        ).sum()
    )


# ============================================================
# 10. VALIDATION DES HISTORIQUES
# ============================================================

def validate_historiques(df, logements):

    name = "historique_disponibilites"

    check_primary_key(name, df, "historique_id")

    check_foreign_key(
        name, df, "logement_id",
        logements, "logement_id"
    )

    check_required_columns(
        name,
        df,
        [
            "nouveau_statut",
            "date_debut_statut",
            "source_modification",
            "date_creation"
        ]
    )

    statuts = [
        "DISPONIBLE",
        "OCCUPE",
        "RESERVE",
        "MAINTENANCE"
    ]

    check_allowed_values(
        name, df, "nouveau_statut", statuts
    )

    check_allowed_values(
        name, df, "ancien_statut",
        statuts, nullable=True
    )

    check_allowed_values(
        name, df, "source_modification",
        ["ERP", "CRM", "MANUEL"]
    )

    for column in ["date_debut_statut", "date_creation"]:
        check_date_format(
            name, df, column, "%Y-%m-%d %H:%M:%S"
        )

    check_date_format(
        name, df, "date_fin_statut",
        "%Y-%m-%d %H:%M:%S", nullable=True
    )

    check_date_order(
        name, df,
        "date_debut_statut",
        "date_fin_statut",
        strict=True
    )

    historiques = df.copy()

    historiques["debut"] = pd.to_datetime(
        historiques["date_debut_statut"],
        errors="coerce"
    )

    historiques["fin"] = pd.to_datetime(
        historiques["date_fin_statut"],
        errors="coerce"
    )

    historiques = historiques.sort_values(
        ["logement_id", "debut"]
    )

    # Une seule periode ouverte par logement.

    ouverts = historiques[
        historiques["date_fin_statut"].isna()
    ]

    counts = (
        ouverts.groupby("logement_id")
        .size()
        .reindex(logements["logement_id"], fill_value=0)
    )

    register_check(
        name,
        "Une periode ouverte par logement",
        (counts != 1).sum()
    )

    # Continuite des periodes.

    groupes = historiques.groupby("logement_id")

    historiques["fin_precedente"] = (
        groupes["fin"].shift()
    )

    historiques["statut_precedent"] = (
        groupes["nouveau_statut"].shift()
    )

    non_premiere = groupes.cumcount() > 0

    register_check(
        name,
        "Continuite des periodes",
        (
            non_premiere
            & (
                historiques["debut"]
                != historiques["fin_precedente"]
            )
        ).sum()
    )

    register_check(
        name,
        "Coherence des transitions de statut",
        (
            non_premiere
            & (
                historiques["ancien_statut"]
                != historiques["statut_precedent"]
            )
        ).sum()
    )

    # Coherence entre historique et statut courant.

    derniers = historiques.groupby(
        "logement_id"
    ).tail(1)

    comparaison = logements[
        ["logement_id", "statut_logement"]
    ].merge(
        derniers[
            ["logement_id", "nouveau_statut"]
        ],
        on="logement_id",
        how="left"
    )

    register_check(
        name,
        "Coherence statut courant",
        (
            comparaison["statut_logement"]
            != comparaison["nouveau_statut"]
        ).sum()
    )


# ============================================================
# 11. CONTROLES INTER-TABLES
# ============================================================

def validate_cross_tables(logements, contrats):

    actifs = contrats[
        contrats["statut_contrat"] == "ACTIF"
    ]

    ids_actifs = set(actifs["logement_id"])

    logements_occupes = logements[
        logements["statut_logement"] == "OCCUPE"
    ]

    register_check(
        "cross_tables",
        "Logement occupe avec contrat actif",
        (
            ~logements_occupes["logement_id"]
            .isin(ids_actifs)
        ).sum()
    )

    ids_occupes = set(
        logements_occupes["logement_id"]
    )

    register_check(
        "cross_tables",
        "Contrat actif avec logement occupe",
        (
            ~actifs["logement_id"].isin(ids_occupes)
        ).sum()
    )


# ============================================================
# 12. RAPPORT DE VALIDATION
# ============================================================

def save_report():

    report = pd.DataFrame(RESULTS)

    report.to_csv(
        VALIDATION_DIR / "nominal_validation_report.csv",
        index=False,
        encoding="utf-8"
    )

    total = len(report)

    passed = int(
        (report["status"] == "PASS").sum()
    )

    failed = int(
        (report["status"] == "FAIL").sum()
    )

    summary = {
        "total_checks": total,
        "passed_checks": passed,
        "failed_checks": failed,
        "success_rate": round(
            passed / total * 100, 2
        ),
        "status": "PASS" if failed == 0 else "FAIL"
    }

    with open(
        VALIDATION_DIR / "validation_summary.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(summary, file, indent=2)

    print("\n" + "=" * 70)
    print("RAPPORT DE VALIDATION")
    print("=" * 70)

    for key, value in summary.items():
        print(f"{key:<25}: {value}")

    print(f"\nRapports disponibles dans : {VALIDATION_DIR}")

    return failed


# ============================================================
# 13. EXECUTION PRINCIPALE
# ============================================================

def main():

    RESULTS.clear()

    print("=" * 70)
    print("INTELLIGENT HOUSING PLATFORM")
    print("Validation des donnees nominales")
    print("=" * 70)

    datasets = load_datasets()

    for name, df in datasets.items():

        check_volume(name, df)
        check_duplicates(name, df)

    residences = datasets["residences"]
    logements = datasets["logements"]
    demandeurs = datasets["demandeurs"]
    demandes = datasets["demandes_logement"]
    contrats = datasets["contrats_location"]
    historiques = datasets["historique_disponibilites"]

    validate_residences(residences)

    validate_logements(
        logements, residences
    )

    validate_demandeurs(demandeurs)

    validate_demandes(
        demandes, demandeurs
    )

    validate_contrats(
        contrats,
        logements,
        demandeurs,
        demandes
    )

    validate_historiques(
        historiques, logements
    )

    validate_cross_tables(
        logements, contrats
    )

    failed = save_report()

    if failed > 0:

        print("\nVALIDATION FAILED")

        raise SystemExit(1)

    print("\nVALIDATION SUCCESSFUL")


if __name__ == "__main__":
    main()