import random
import json
import pandas as pd
import numpy as np

from faker import Faker
from pathlib import Path
from datetime import datetime, timedelta

# ============================================================
# 1. CONFIGURATION
# ============================================================

SEED = 42

random.seed(SEED)
np.random.seed(SEED)
Faker.seed(SEED)

fake = Faker("fr_FR")

NB_RESIDENCES = 150
NB_LOGEMENTS = 5000
NB_DEMANDEURS = 3000
NB_DEMANDES = 8000
NB_CONTRATS = 10000
NB_HISTORIQUES = 30000

START_DATE = datetime(2020, 1, 1)
REFERENCE_DATE = datetime(2026, 12, 10)

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
NOMINAL_DIR = DATA_DIR / "nominal"
RAW_DIR = DATA_DIR / "raw"
VALIDATION_DIR = DATA_DIR / "validation"

for directory in [NOMINAL_DIR, RAW_DIR, VALIDATION_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. REFERENTIELS
# ============================================================

VILLES = [
    ("Paris", "75015", "Île-de-France", 48.8566, 2.3522, 30),
    ("Lyon", "69007", "Auvergne-Rhône-Alpes", 45.7640, 4.8357, 17),
    ("Grenoble", "38000", "Auvergne-Rhône-Alpes", 45.1885, 5.7245, 13),
    ("Marseille", "13008", "Provence-Alpes-Côte d'Azur", 43.2965, 5.3698, 14),
    ("Nice", "06000", "Provence-Alpes-Côte d'Azur", 43.7102, 7.2620, 19),
    ("Toulouse", "31000", "Occitanie", 43.6047, 1.4442, 14),
    ("Montpellier", "34000", "Occitanie", 43.6108, 3.8767, 15),
    ("Bordeaux", "33000", "Nouvelle-Aquitaine", 44.8378, -0.5792, 17),
    ("Nantes", "44000", "Pays de la Loire", 47.2184, -1.5536, 14),
    ("Lille", "59000", "Hauts-de-France", 50.6292, 3.0573, 14),
    ("Strasbourg", "67000", "Grand Est", 48.5734, 7.7521, 14),
    ("Rennes", "35000", "Bretagne", 48.1173, -1.6778, 14)
]

TYPOLOGIES = {
    "STUDIO": (15, 30, 1, 0),
    "T1": (20, 35, 1, 0),
    "T2": (30, 55, 2, 1),
    "T3": (50, 80, 3, 2),
    "T4": (70, 110, 4, 3),
    "T5": (90, 150, 5, 4)
}

NOMS_RESIDENCES = [
    "Les Jardins",
    "Les Terrasses",
    "Les Horizons",
    "Les Lilas",
    "Les Acacias",
    "Les Balcons",
    "Les Oliviers",
    "Les Peupliers",
    "Les Érables",
    "Les Cèdres"
]


# ============================================================
# 3. FONCTIONS UTILITAIRES
# ============================================================

def random_date(start, end):
    seconds = int((end - start).total_seconds())

    if seconds <= 0:
        return start

    return start + timedelta(
        seconds=random.randint(0, seconds)
    )


def format_date(value):
    return value.strftime("%Y-%m-%d") if value else None


def format_timestamp(value):
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


def generate_id(prefix, number):
    return f"{prefix}{number:06d}"


def save_csv(data, filename):
    pd.DataFrame(data).to_csv(
        NOMINAL_DIR / filename,
        index=False,
        encoding="utf-8"
    )


def save_json(data, filename):
    with open(
        NOMINAL_DIR / filename,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )


# ============================================================
# 4. GENERATION DES RESIDENCES
# ============================================================

def generate_residences():

    residences = []

    for i in range(1, NB_RESIDENCES + 1):

        ville, cp, region, lat, lon, prix_m2 = (
            VILLES[(i - 1) % len(VILLES)]
        )

        residences.append({
            "residence_id": generate_id("RES", i),
            "nom_residence": (
                f"{random.choice(NOMS_RESIDENCES)} "
                f"de {ville} {i}"
            ),
            "adresse": (
                f"{random.randint(1, 150)} "
                f"rue des Résidences Fictives"
            ),
            "ville": ville,
            "code_postal": cp,
            "region": region,
            "latitude": round(
                lat + random.uniform(-0.02, 0.02), 6
            ),
            "longitude": round(
                lon + random.uniform(-0.02, 0.02), 6
            ),
            "annee_construction": random.randint(1960, 2019),
            "date_creation": format_timestamp(START_DATE)
        })

    return residences


# ============================================================
# 5. GENERATION DES LOGEMENTS
# ============================================================

def generate_logements(residences):

    logements = []

    prix_villes = {
        ville[0]: ville[5] for ville in VILLES
    }

    for i in range(1, NB_LOGEMENTS + 1):

        residence = residences[(i - 1) % len(residences)]

        typologie = random.choices(
            list(TYPOLOGIES.keys()),
            weights=[15, 15, 30, 25, 10, 5]
        )[0]

        surface_min, surface_max, pieces, chambres = (
            TYPOLOGIES[typologie]
        )

        surface = round(
            random.uniform(surface_min, surface_max), 2
        )

        loyer = round(
            surface
            * prix_villes[residence["ville"]]
            * random.uniform(0.85, 1.15),
            2
        )

        charges = round(
            surface * random.uniform(1, 2.5), 2
        )

        meuble = random.choice([True, False])

        logements.append({
            "logement_id": generate_id("LOG", i),
            "residence_id": residence["residence_id"],
            "reference_logement": f"APT-{i:06d}",
            "typologie": typologie,
            "surface_m2": surface,
            "nombre_pieces": pieces,
            "nombre_chambres": chambres,
            "etage": random.randint(0, 10),
            "loyer_mensuel": loyer,
            "charges_mensuelles": charges,
            "depot_garantie": round(
                loyer * (2 if meuble else 1), 2
            ),
            "meuble": meuble,
            "balcon": random.choice([True, False]),
            "parking": random.choice([True, False]),
            "ascenseur": random.choice([True, False]),
            "accessible_pmr": random.choices(
                [True, False], weights=[20, 80]
            )[0],
            "classe_energetique": random.choice(
                ["A", "B", "C", "D", "E", "F", "G", None]
            ),
            "statut_logement": "DISPONIBLE",
            "date_disponibilite": format_date(START_DATE),
            "date_creation": format_timestamp(START_DATE),
            "date_modification": format_timestamp(START_DATE)
        })

    return logements


# ============================================================
# 6. GENERATION DES DEMANDEURS
# ============================================================

def generate_demandeurs():

    demandeurs = []

    for i in range(1, NB_DEMANDEURS + 1):

        demandeurs.append({
            "demandeur_id": generate_id("DMR", i),
            "nom": fake.last_name(),
            "prenom": fake.first_name(),
            "email": f"demandeur{i:06d}@example.com",
            "telephone": None,
            "ville_actuelle": random.choice(VILLES)[0],
            "date_inscription": format_timestamp(
                START_DATE
            ),
            "statut_demandeur": random.choices(
                ["ACTIF", "INACTIF"],
                weights=[90, 10]
            )[0]
        })

    return demandeurs


# ============================================================
# 7. GENERATION DES DEMANDES
# ============================================================

def generate_demandes(demandeurs):

    demandes = []

    for i in range(1, NB_DEMANDES + 1):

        demandeur = random.choice(demandeurs)

        creation = random_date(
            START_DATE,
            REFERENCE_DATE - timedelta(days=90)
        )

        statut = random.choices(
            [
                "NOUVELLE",
                "EN_COURS",
                "EN_ATTENTE",
                "REFUSEE",
                "ANNULEE"
            ],
            weights=[15, 30, 25, 20, 10]
        )[0]

        cloture = None

        if statut in ["REFUSEE", "ANNULEE"]:
            cloture = creation + timedelta(
                days=random.randint(1, 60)
            )

        demandes.append({
            "demande_id": generate_id("DMD", i),
            "demandeur_id": demandeur["demandeur_id"],
            "ville_souhaitee": random.choice(VILLES)[0],
            "typologie_souhaitee": random.choice(
                list(TYPOLOGIES.keys()) + [None]
            ),
            "budget_max": round(
                random.uniform(400, 2500), 2
            ),
            "surface_min": random.choice(
                [20, 25, 30, 40, 50, 60, None]
            ),
            "nombre_chambres_min": random.choice(
                [0, 1, 2, 3, None]
            ),
            "meuble_souhaite": random.choice(
                [True, False, None]
            ),
            "parking_souhaite": random.choice(
                [True, False, None]
            ),
            "accessibilite_pmr_requise": random.choice(
                [True, False, None]
            ),
            "date_emmenagement_souhaitee": format_date(
                creation + timedelta(
                    days=random.randint(15, 120)
                )
            ),
            "statut_demande": statut,
            "canal_demande": random.choice(
                ["WEB", "EMAIL", "TELEPHONE", "AGENCE"]
            ),
            "date_creation": format_timestamp(creation),
            "date_modification": format_timestamp(
                cloture or creation
            ),
            "date_cloture": format_timestamp(cloture)
        })

    return demandes


# ============================================================
# 8. GENERATION DES CONTRATS
# ============================================================

def generate_contrats(
    logements,
    residences,
    demandeurs,
    demandes
):

    contrats = []

    residences_index = {
        r["residence_id"]: r for r in residences
    }

    demandes_par_ville = {}

    for demande in demandes:

        demandes_par_ville.setdefault(
            demande["ville_souhaitee"], []
        ).append(demande)

    demandes_utilisees = set()

    compteur = 1

    for logement in logements:

        ville = residences_index[
            logement["residence_id"]
        ]["ville"]

        premier_debut = START_DATE + timedelta(
            days=random.randint(60, 365)
        )

        premiere_fin = premier_debut + timedelta(
            days=random.randint(365, 900)
        )

        second_debut = premiere_fin + timedelta(
            days=random.randint(15, 180)
        )

        actif = random.random() < 0.78

        if actif:
            seconde_fin = None
        else:
            seconde_fin = min(
                second_debut + timedelta(
                    days=random.randint(365, 900)
                ),
                REFERENCE_DATE - timedelta(days=1)
            )

        periodes = [
            (premier_debut, premiere_fin),
            (second_debut, seconde_fin)
        ]

        for debut, fin in periodes:

            signature = debut - timedelta(days=15)

            demande_associee = None

            candidats = [
                d for d in demandes_par_ville.get(ville, [])
                if d["demande_id"] not in demandes_utilisees
                and d["date_creation"] <= format_timestamp(signature)
                and d["statut_demande"] not in ["REFUSEE", "ANNULEE"]
                and d["budget_max"] >= (
                    logement["loyer_mensuel"]
                    + logement["charges_mensuelles"]
                )
                and (
                    d["typologie_souhaitee"] is None
                    or d["typologie_souhaitee"] == logement["typologie"]
                )
                and (
                    d["surface_min"] is None
                    or logement["surface_m2"] >= d["surface_min"]
                )
                and (
                    d["nombre_chambres_min"] is None
                    or logement["nombre_chambres"] >= d["nombre_chambres_min"]
                )
                and (
                    d["meuble_souhaite"] is None
                    or d["meuble_souhaite"] == logement["meuble"]
                )
                and (
                    d["parking_souhaite"] is not True
                    or logement["parking"]
                )
                and (
                    d["accessibilite_pmr_requise"] is not True
                    or logement["accessible_pmr"]
                )
            ]

            if candidats and random.random() < 0.8:

                demande_associee = random.choice(candidats)

                demandeur_id = demande_associee["demandeur_id"]

                demandes_utilisees.add(
                    demande_associee["demande_id"]
                )

                demande_associee["statut_demande"] = "ACCEPTEE"

                demande_associee["date_cloture"] = (
                    format_timestamp(signature)
                )

                demande_associee["date_modification"] = (
                    format_timestamp(signature)
                )

            else:

                demandeur_id = random.choice(
                    demandeurs
                )["demandeur_id"]

            statut = "ACTIF" if fin is None else "TERMINE"

            contrats.append({
                "contrat_id": generate_id("CTR", compteur),
                "logement_id": logement["logement_id"],
                "demandeur_id": demandeur_id,
                "demande_id": (
                    demande_associee["demande_id"]
                    if demande_associee else None
                ),
                "type_contrat": (
                    "MEUBLE"
                    if logement["meuble"]
                    else "NON_MEUBLE"
                ),
                "date_signature": format_date(signature),
                "date_debut": format_date(debut),
                "date_fin": format_date(fin),
                "loyer_contractuel": logement["loyer_mensuel"],
                "charges_contractuelles": logement["charges_mensuelles"],
                "depot_garantie": logement["depot_garantie"],
                "statut_contrat": statut,
                "motif_resiliation": None,
                "date_creation": format_timestamp(signature),
                "date_modification": format_timestamp(
                    fin or debut
                )
            })

            compteur += 1

    return contrats


# ============================================================
# 9. GENERATION DE L'HISTORIQUE DES DISPONIBILITES
# ============================================================

def generate_historiques(logements, contrats):

    historiques = []

    contrats_par_logement = {}

    for contrat in contrats:

        contrats_par_logement.setdefault(
            contrat["logement_id"], []
        ).append(contrat)

    compteur = 1

    for logement in logements:

        logement_id = logement["logement_id"]

        liste_contrats = sorted(
            contrats_par_logement[logement_id],
            key=lambda c: c["date_debut"]
        )

        c1, c2 = liste_contrats

        debut1 = datetime.fromisoformat(c1["date_debut"])
        fin1 = datetime.fromisoformat(c1["date_fin"])
        debut2 = datetime.fromisoformat(c2["date_debut"])

        fin2 = (
            datetime.fromisoformat(c2["date_fin"])
            if c2["date_fin"] else None
        )

        reservation1 = debut1 - timedelta(days=7)
        reservation2 = debut2 - timedelta(days=7)

        periodes = [
            (
                "DISPONIBLE",
                START_DATE,
                reservation1,
                "CREATION"
            ),
            (
                "RESERVE",
                reservation1,
                debut1,
                "RESERVATION"
            ),
            (
                "OCCUPE",
                debut1,
                fin1,
                "DEBUT_CONTRAT"
            ),
            (
                "DISPONIBLE",
                fin1,
                reservation2,
                "FIN_CONTRAT"
            ),
            (
                "RESERVE",
                reservation2,
                debut2,
                "RESERVATION"
            )
        ]

        if fin2 is None:

            periodes.append((
                "OCCUPE",
                debut2,
                None,
                "DEBUT_CONTRAT"
            ))

        else:

            # Fusion de la réservation et de la vacance
            # précédant le second contrat pour conserver
            # six périodes par logement.

            periodes = [
                (
                    "DISPONIBLE",
                    START_DATE,
                    reservation1,
                    "CREATION"
                ),
                (
                    "RESERVE",
                    reservation1,
                    debut1,
                    "RESERVATION"
                ),
                (
                    "OCCUPE",
                    debut1,
                    fin1,
                    "DEBUT_CONTRAT"
                ),
                (
                    "DISPONIBLE",
                    fin1,
                    debut2,
                    "FIN_CONTRAT"
                ),
                (
                    "OCCUPE",
                    debut2,
                    fin2,
                    "DEBUT_CONTRAT"
                ),
                (
                    "DISPONIBLE",
                    fin2,
                    None,
                    "FIN_CONTRAT"
                )
            ]

        ancien_statut = None

        for statut, debut, fin, motif in periodes:

            historiques.append({
                "historique_id": generate_id("HIS", compteur),
                "logement_id": logement_id,
                "ancien_statut": ancien_statut,
                "nouveau_statut": statut,
                "date_debut_statut": format_timestamp(debut),
                "date_fin_statut": format_timestamp(fin),
                "motif_changement": motif,
                "source_modification": random.choice(
                    ["ERP", "CRM", "MANUEL"]
                ),
                "date_creation": format_timestamp(debut)
            })

            ancien_statut = statut
            compteur += 1

        dernier_statut, dernier_debut, _, _ = periodes[-1]

        logement["statut_logement"] = dernier_statut

        logement["date_disponibilite"] = (
            format_date(dernier_debut)
            if dernier_statut == "DISPONIBLE"
            else None
        )

        logement["date_modification"] = (
            format_timestamp(dernier_debut)
        )

    return historiques


# ============================================================
# 10. EXECUTION PRINCIPALE
# ============================================================

def main():

    print("=" * 60)
    print("INTELLIGENT HOUSING PLATFORM")
    print("Generation des donnees synthetiques")
    print("=" * 60)

    print("\n[1/6] Generation des residences...")
    residences = generate_residences()

    print("[2/6] Generation des logements...")
    logements = generate_logements(residences)

    print("[3/6] Generation des demandeurs...")
    demandeurs = generate_demandeurs()

    print("[4/6] Generation des demandes...")
    demandes = generate_demandes(demandeurs)

    print("[5/6] Generation des contrats...")
    contrats = generate_contrats(
        logements,
        residences,
        demandeurs,
        demandes
    )

    print("[6/6] Generation des historiques...")
    historiques = generate_historiques(
        logements,
        contrats
    )

    assert len(residences) == NB_RESIDENCES
    assert len(logements) == NB_LOGEMENTS
    assert len(demandeurs) == NB_DEMANDEURS
    assert len(demandes) == NB_DEMANDES
    assert len(contrats) == NB_CONTRATS
    assert len(historiques) == NB_HISTORIQUES

    print("\nEnregistrement des fichiers...")

    save_json(residences, "residences.json")
    save_csv(logements, "logements.csv")
    save_csv(demandeurs, "demandeurs.csv")
    save_json(demandes, "demandes_logement.json")
    save_csv(contrats, "contrats_location.csv")
    save_csv(
        historiques,
        "historique_disponibilites.csv"
    )

    datasets = {
        "residences": residences,
        "logements": logements,
        "demandeurs": demandeurs,
        "demandes_logement": demandes,
        "contrats_location": contrats,
        "historique_disponibilites": historiques
    }

    print("\n" + "=" * 60)
    print("GENERATION TERMINEE")
    print("=" * 60)

    for nom, donnees in datasets.items():
        print(f"{nom:<30} : {len(donnees):>8,}")

    total = sum(len(d) for d in datasets.values())

    print("-" * 60)
    print(f"{'TOTAL':<30} : {total:>8,}")
    print(f"\nDossier de sortie : {NOMINAL_DIR}")


if __name__ == "__main__":
    main()