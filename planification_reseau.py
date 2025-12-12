"""
Système de planification du raccordement électrique
Ce script modélise et optimise le raccordement des bâtiments au réseau électrique
après des intempéries.
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Set
from collections import defaultdict


# Constantes de coûts et durées
COUT_MATERIEL = {
    'aerien': 500,  # €/m
    'semi-aerien': 750,  # €/m
    'fourreau': 900  # €/m
}

DUREE_PAR_OUVRIER = {
    'aerien': 2,  # h/m
    'semi-aerien': 4,  # h/m
    'fourreau': 5  # h/m
}

COUT_OUVRIER_PAR_HEURE = 300 / 8  # 300€ pour 8h = 37.5 €/h
MAX_OUVRIERS_PAR_INFRA = 4
AUTONOMIE_HOPITAL = 44  # heures
MARGE_SECURITE_HOPITAL = 0.20  # 20%
TEMPS_MAX_HOPITAL = AUTONOMIE_HOPITAL / (1 + MARGE_SECURITE_HOPITAL)  # 36.67h


@dataclass
class Infrastructure:
    """Représente une infrastructure électrique"""
    id_infra: str
    type_infra: str  # aerien, semi-aerien, fourreau
    longueur: float  # mètres
    etat: str  # infra_intacte ou a_remplacer

    def cout_materiel(self) -> float:
        """Calcule le coût du matériel pour cette infrastructure"""
        if self.etat == 'infra_intacte':
            return 0
        return COUT_MATERIEL[self.type_infra] * self.longueur

    def temps_reparation_optimal(self) -> float:
        """Calcule le temps de réparation avec le nombre optimal d'ouvriers"""
        if self.etat == 'infra_intacte':
            return 0
        temps_un_ouvrier = DUREE_PAR_OUVRIER[self.type_infra] * self.longueur
        # Avec 4 ouvriers, on divise le temps par 4
        return temps_un_ouvrier / MAX_OUVRIERS_PAR_INFRA

    def cout_main_oeuvre(self) -> float:
        """Calcule le coût de la main d'œuvre"""
        if self.etat == 'infra_intacte':
            return 0
        temps_un_ouvrier = DUREE_PAR_OUVRIER[self.type_infra] * self.longueur
        # On utilise toujours 4 ouvriers par infra
        return temps_un_ouvrier * COUT_OUVRIER_PAR_HEURE

    def cout_total(self) -> float:
        """Calcule le coût total (matériel + main d'œuvre)"""
        return self.cout_materiel() + self.cout_main_oeuvre()


@dataclass
class Batiment:
    """Représente un bâtiment à raccorder"""
    id_batiment: str
    type_batiment: str
    nb_maisons: int
    infrastructures: List[Infrastructure]

    def infrastructures_a_reparer(self) -> List[Infrastructure]:
        """Retourne la liste des infrastructures à réparer"""
        return [infra for infra in self.infrastructures if infra.etat == 'a_remplacer']

    def est_deja_raccorde(self) -> bool:
        """Vérifie si le bâtiment est déjà raccordé (pas d'infra à réparer)"""
        return len(self.infrastructures_a_reparer()) == 0

    def cout_total(self) -> float:
        """Calcule le coût total pour raccorder ce bâtiment"""
        return sum(infra.cout_total() for infra in self.infrastructures_a_reparer())

    def temps_total(self) -> float:
        """Calcule le temps total pour raccorder ce bâtiment"""
        return sum(infra.temps_reparation_optimal() for infra in self.infrastructures_a_reparer())

    def cout_par_maison(self) -> float:
        """Calcule le coût par maison raccordée"""
        if self.nb_maisons == 0:
            return float('inf')
        return self.cout_total() / self.nb_maisons

    def metrique_priorite(self) -> float:
        """
        Métrique de priorisation: favorise les bâtiments avec:
        - Faible coût par maison
        - Temps de réparation court
        Plus la métrique est BASSE, plus le bâtiment est prioritaire
        """
        if self.est_deja_raccorde():
            return -1  # Priorité maximale pour les bâtiments déjà raccordés

        # Normalisation: coût par maison / temps total
        # On veut minimiser cette valeur
        cout_pm = self.cout_par_maison()
        temps = max(self.temps_total(), 0.01)  # Éviter division par zéro

        # Métrique: coût par maison + pénalité pour temps long
        return cout_pm + temps * 10  # Pénalité de 10€ par heure

    def __repr__(self):
        return f"Batiment({self.id_batiment}, {self.type_batiment}, {self.nb_maisons} maisons, {len(self.infrastructures_a_reparer())} infras à réparer)"


class PlanificateurRaccordement:
    """Gère la planification du raccordement électrique"""

    def __init__(self, fichier_batiments: str, fichier_infra: str, fichier_reseau: str):
        self.batiments_df = pd.read_csv(fichier_batiments)
        self.infra_df = pd.read_csv(fichier_infra)
        self.reseau_df = pd.read_excel(fichier_reseau)
        self.batiments: Dict[str, Batiment] = {}
        self._charger_donnees()

    def _charger_donnees(self):
        """Charge les données et construit le modèle"""
        print("Chargement des données...")

        # Créer un dictionnaire des types d'infrastructures
        type_infra_dict = dict(zip(self.infra_df['id_infra'], self.infra_df['type_infra']))

        # Grouper par bâtiment
        for id_bat, groupe in self.reseau_df.groupby('id_batiment'):
            # Récupérer les infos du bâtiment
            bat_info = self.batiments_df[self.batiments_df['id_batiment'] == id_bat].iloc[0]

            # Créer les infrastructures pour ce bâtiment
            infrastructures = []
            for _, row in groupe.iterrows():
                infra = Infrastructure(
                    id_infra=row['infra_id'],
                    type_infra=type_infra_dict[row['infra_id']],
                    longueur=row['longueur'],
                    etat=row['infra_type']
                )
                infrastructures.append(infra)

            # Créer le bâtiment
            batiment = Batiment(
                id_batiment=id_bat,
                type_batiment=bat_info['type_batiment'],
                nb_maisons=bat_info['nb_maisons'],
                infrastructures=infrastructures
            )
            self.batiments[id_bat] = batiment

        print(f" {len(self.batiments)} batiments charges")

    def verifier_hopital(self):
        """Vérifie la contrainte de l'hôpital"""
        hopital = None
        for bat in self.batiments.values():
            if bat.type_batiment == 'hôpital':
                hopital = bat
                break

        if hopital is None:
            print("Aucun hopital trouve dans les donnees")
            return None

        temps_hopital = hopital.temps_total()
        print(f"\n{'='*60}")
        print(f"VÉRIFICATION CONTRAINTE HÔPITAL")
        print(f"{'='*60}")
        print(f"Hôpital: {hopital.id_batiment}")
        print(f"Autonomie disponible: {AUTONOMIE_HOPITAL}h")
        print(f"Marge de sécurité requise: {MARGE_SECURITE_HOPITAL*100}%")
        print(f"Temps maximum autorisé: {TEMPS_MAX_HOPITAL:.2f}h")
        print(f"Temps de réparation estimé: {temps_hopital:.2f}h")
        print(f"Infrastructures à réparer: {len(hopital.infrastructures_a_reparer())}")

        if temps_hopital <= TEMPS_MAX_HOPITAL:
            marge_reelle = ((AUTONOMIE_HOPITAL - temps_hopital) / temps_hopital) * 100
            print(f"CONFORME - Marge reelle: {marge_reelle:.1f}%")
            print(f"Pas de probleme pour l'hopital !")
        else:
            deficit = temps_hopital - TEMPS_MAX_HOPITAL
            print(f"NON CONFORME - Depassement de {deficit:.2f}h")
            print(f"ATTENTION: L'hopital pourrait avoir des problemes !")

        print(f"{'='*60}\n")
        return hopital

    def planifier_raccordement(self):
        """Planifie le raccordement selon l'algorithme défini"""
        print(f"\n{'='*60}")
        print(f"PLANIFICATION DU RACCORDEMENT")
        print(f"{'='*60}\n")

        # Phase 0: Bâtiments déjà raccordés + Hôpital
        phase0 = []
        batiments_a_traiter = []
        hopital = None

        for bat in self.batiments.values():
            if bat.type_batiment == 'hôpital':
                hopital = bat
                phase0.append(bat)
            elif bat.est_deja_raccorde():
                phase0.append(bat)
            else:
                batiments_a_traiter.append(bat)

        print(f"PHASE 0 (Priorité absolue)")
        print(f"-" * 40)
        if hopital:
            print(f"  Hôpital: {hopital.id_batiment}")
            print(f"    - Coût: {hopital.cout_total():.2f}€")
            print(f"    - Temps: {hopital.temps_total():.2f}h")
            print(f"    - Maisons: {hopital.nb_maisons}")

        nb_deja_raccordes = len([b for b in phase0 if b.est_deja_raccorde()])
        print(f"  + {nb_deja_raccordes} bâtiments déjà raccordés (pas de travaux)")
        print()

        # Calculer le coût total pour la répartition en phases
        cout_total_travaux = sum(bat.cout_total() for bat in batiments_a_traiter)

        # Trier les bâtiments par métrique de priorité (du plus prioritaire au moins prioritaire)
        batiments_tries = sorted(batiments_a_traiter, key=lambda b: b.metrique_priorite())

        # Répartir en phases selon les coûts
        phases = {
            1: {'target': 0.40, 'batiments': [], 'cout': 0},
            2: {'target': 0.20, 'batiments': [], 'cout': 0},
            3: {'target': 0.20, 'batiments': [], 'cout': 0},
            4: {'target': 0.20, 'batiments': [], 'cout': 0}
        }

        phase_courante = 1
        for bat in batiments_tries:
            cout_bat = bat.cout_total()

            # Vérifier si on dépasse le budget de la phase courante
            if phase_courante < 4 and phases[phase_courante]['cout'] + cout_bat > cout_total_travaux * phases[phase_courante]['target']:
                # Passer à la phase suivante si on dépasse et qu'on n'est pas à la dernière phase
                phase_courante += 1

            phases[phase_courante]['batiments'].append(bat)
            phases[phase_courante]['cout'] += cout_bat

        # Afficher les phases
        cout_cumule = hopital.cout_total() if hopital else 0
        temps_cumule = hopital.temps_total() if hopital else 0
        maisons_cumul = hopital.nb_maisons if hopital else 0

        for num_phase in range(1, 5):
            phase = phases[num_phase]
            cout_phase = phase['cout']
            temps_phase = sum(b.temps_total() for b in phase['batiments'])
            maisons_phase = sum(b.nb_maisons for b in phase['batiments'])

            cout_cumule += cout_phase
            temps_cumule += temps_phase
            maisons_cumul += maisons_phase

            pct_cout = (cout_phase / cout_total_travaux * 100) if cout_total_travaux > 0 else 0

            print(f"PHASE {num_phase} (Objectif: {phase['target']*100:.0f}% du coût, Réel: {pct_cout:.1f}%)")
            print(f"-" * 40)
            print(f"  Bâtiments: {len(phase['batiments'])}")
            print(f"  Coût phase: {cout_phase:,.2f}€")
            print(f"  Temps phase: {temps_phase:.2f}h")
            print(f"  Maisons raccordées: {maisons_phase}")
            print(f"  --- Cumulé ---")
            print(f"  Coût cumulé: {cout_cumule:,.2f}€")
            print(f"  Temps cumulé: {temps_cumule:.2f}h")
            print(f"  Maisons cumulées: {maisons_cumul}")
            print()

        return {
            'phase0': phase0,
            'phases': phases,
            'cout_total': cout_cumule,
            'temps_total': temps_cumule,
            'maisons_total': maisons_cumul
        }

    def generer_rapport_detaille(self, resultats):
        """Génère un rapport détaillé de la planification"""
        print(f"\n{'='*60}")
        print(f"RAPPORT DÉTAILLÉ DE PLANIFICATION")
        print(f"{'='*60}\n")

        print(f"Résumé global:")
        print(f"  - Coût total: {resultats['cout_total']:,.2f}€")
        print(f"  - Temps total: {resultats['temps_total']:.2f}h")
        print(f"  - Maisons raccordées: {resultats['maisons_total']}")
        print(f"  - Coût moyen par maison: {resultats['cout_total']/resultats['maisons_total']:,.2f}€")
        print()

        # Statistiques par phase
        print(f"Détail par phase:")
        print(f"-" * 60)

        for num_phase in range(1, 5):
            phase = resultats['phases'][num_phase]
            if not phase['batiments']:
                continue

            print(f"\nPhase {num_phase}:")
            print(f"  Top 5 bâtiments les plus prioritaires:")

            for i, bat in enumerate(phase['batiments'][:5], 1):
                print(f"    {i}. {bat.id_batiment} ({bat.type_batiment})")
                print(f"       - Maisons: {bat.nb_maisons}")
                print(f"       - Coût: {bat.cout_total():,.2f}€")
                print(f"       - Coût/maison: {bat.cout_par_maison():,.2f}€")
                print(f"       - Temps: {bat.temps_total():.2f}h")
                print(f"       - Infras à réparer: {len(bat.infrastructures_a_reparer())}")

    def generer_csv_planification(self, resultats, fichier_sortie='planification_resultats.csv'):
        """Génère un fichier CSV avec le plan de raccordement"""
        data = []

        # Phase 0
        for bat in resultats['phase0']:
            data.append({
                'phase': 0,
                'id_batiment': bat.id_batiment,
                'type_batiment': bat.type_batiment,
                'nb_maisons': bat.nb_maisons,
                'cout_total': bat.cout_total(),
                'temps_total': bat.temps_total(),
                'cout_par_maison': bat.cout_par_maison() if not bat.est_deja_raccorde() else 0,
                'nb_infras_a_reparer': len(bat.infrastructures_a_reparer()),
                'metrique_priorite': bat.metrique_priorite()
            })

        # Phases 1-4
        for num_phase in range(1, 5):
            phase = resultats['phases'][num_phase]
            for bat in phase['batiments']:
                data.append({
                    'phase': num_phase,
                    'id_batiment': bat.id_batiment,
                    'type_batiment': bat.type_batiment,
                    'nb_maisons': bat.nb_maisons,
                    'cout_total': bat.cout_total(),
                    'temps_total': bat.temps_total(),
                    'cout_par_maison': bat.cout_par_maison(),
                    'nb_infras_a_reparer': len(bat.infrastructures_a_reparer()),
                    'metrique_priorite': bat.metrique_priorite()
                })

        df = pd.DataFrame(data)
        df.to_csv(fichier_sortie, index=False, encoding='utf-8-sig')
        print(f"\n Planification exportee vers {fichier_sortie}")
        return df


def main():
    """Fonction principale"""
    print("\n" + "="*60)
    print("SYSTÈME DE PLANIFICATION DU RACCORDEMENT ÉLECTRIQUE")
    print("="*60 + "\n")

    # Créer le planificateur
    planificateur = PlanificateurRaccordement(
        fichier_batiments='new_data/batiments.csv',
        fichier_infra='new_data/infra.csv',
        fichier_reseau='data/reseau_en_arbre.xlsx'
    )

    # Vérifier l'hôpital
    planificateur.verifier_hopital()

    # Planifier le raccordement
    resultats = planificateur.planifier_raccordement()

    # Générer le rapport détaillé
    planificateur.generer_rapport_detaille(resultats)

    # Générer le CSV
    planificateur.generer_csv_planification(resultats)

    print("\n" + "="*60)
    print("FIN DE LA PLANIFICATION")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
