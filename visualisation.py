"""
Script de visualisation pour la planification du raccordement électrique
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Configuration pour afficher correctement les caractères français
plt.rcParams['font.sans-serif'] = ['Arial']
plt.rcParams['axes.unicode_minus'] = False

# Charger les données
df = pd.read_csv('planification_resultats.csv', encoding='utf-8-sig')

# Filtrer les phases de travaux (pas la phase 0 qui est déjà raccordée)
df_travaux = df[df['phase'] > 0]

# Créer une figure avec plusieurs sous-graphiques
fig = plt.figure(figsize=(16, 12))

# 1. Répartition des coûts par phase
ax1 = plt.subplot(2, 3, 1)
phases = df_travaux.groupby('phase')['cout_total'].sum()
colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12']
ax1.bar(phases.index, phases.values, color=colors)
ax1.set_xlabel('Phase', fontsize=12)
ax1.set_ylabel('Cout total (EUR)', fontsize=12)
ax1.set_title('Repartition des couts par phase', fontsize=14, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)

# Ajouter les valeurs sur les barres
for i, v in enumerate(phases.values):
    ax1.text(i+1, v, f'{v:,.0f}EUR', ha='center', va='bottom', fontsize=10)

# 2. Nombre de maisons raccordées par phase
ax2 = plt.subplot(2, 3, 2)
maisons = df_travaux.groupby('phase')['nb_maisons'].sum()
ax2.bar(maisons.index, maisons.values, color=colors)
ax2.set_xlabel('Phase', fontsize=12)
ax2.set_ylabel('Nombre de maisons', fontsize=12)
ax2.set_title('Maisons raccordees par phase', fontsize=14, fontweight='bold')
ax2.grid(axis='y', alpha=0.3)

for i, v in enumerate(maisons.values):
    ax2.text(i+1, v, f'{v}', ha='center', va='bottom', fontsize=10)

# 3. Temps de travaux par phase
ax3 = plt.subplot(2, 3, 3)
temps = df_travaux.groupby('phase')['temps_total'].sum()
ax3.bar(temps.index, temps.values, color=colors)
ax3.set_xlabel('Phase', fontsize=12)
ax3.set_ylabel('Temps total (heures)', fontsize=12)
ax3.set_title('Temps de travaux par phase', fontsize=14, fontweight='bold')
ax3.grid(axis='y', alpha=0.3)

for i, v in enumerate(temps.values):
    ax3.text(i+1, v, f'{v:.0f}h', ha='center', va='bottom', fontsize=10)

# 4. Distribution des coûts par maison
ax4 = plt.subplot(2, 3, 4)
bins = [0, 5000, 10000, 15000, 20000, 30000, 50000, 100000]
df_travaux['cout_par_maison'].hist(bins=bins, ax=ax4, color='#9b59b6', edgecolor='black')
ax4.set_xlabel('Cout par maison (EUR)', fontsize=12)
ax4.set_ylabel('Nombre de batiments', fontsize=12)
ax4.set_title('Distribution des couts par maison', fontsize=14, fontweight='bold')
ax4.grid(axis='y', alpha=0.3)

# 5. Nombre de bâtiments par phase
ax5 = plt.subplot(2, 3, 5)
nb_batiments = df_travaux.groupby('phase')['id_batiment'].count()
ax5.bar(nb_batiments.index, nb_batiments.values, color=colors)
ax5.set_xlabel('Phase', fontsize=12)
ax5.set_ylabel('Nombre de batiments', fontsize=12)
ax5.set_title('Nombre de batiments par phase', fontsize=14, fontweight='bold')
ax5.grid(axis='y', alpha=0.3)

for i, v in enumerate(nb_batiments.values):
    ax5.text(i+1, v, f'{v}', ha='center', va='bottom', fontsize=10)

# 6. Coût moyen par maison par phase
ax6 = plt.subplot(2, 3, 6)
cout_moyen = df_travaux.groupby('phase').apply(lambda x: x['cout_total'].sum() / x['nb_maisons'].sum())
ax6.bar(cout_moyen.index, cout_moyen.values, color=colors)
ax6.set_xlabel('Phase', fontsize=12)
ax6.set_ylabel('Cout moyen par maison (EUR)', fontsize=12)
ax6.set_title('Cout moyen par maison par phase', fontsize=14, fontweight='bold')
ax6.grid(axis='y', alpha=0.3)

for i, v in enumerate(cout_moyen.values):
    ax6.text(i+1, v, f'{v:,.0f}EUR', ha='center', va='bottom', fontsize=10)

plt.tight_layout()
plt.savefig('planification_visualisation.png', dpi=300, bbox_inches='tight')
print("[OK] Graphiques sauvegardes dans 'planification_visualisation.png'")

# Créer un deuxième graphique pour les infrastructures
fig2, axes = plt.subplots(2, 2, figsize=(14, 10))

# Charger les données complètes
from planification_reseau import PlanificateurRaccordement

planif = PlanificateurRaccordement(
    'new_data/batiments.csv',
    'new_data/infra.csv',
    'data/reseau_en_arbre.xlsx'
)

# Statistiques sur les infrastructures
all_infras = []
for bat in planif.batiments.values():
    for infra in bat.infrastructures_a_reparer():
        all_infras.append({
            'type': infra.type_infra,
            'longueur': infra.longueur,
            'cout_materiel': infra.cout_materiel(),
            'cout_main_oeuvre': infra.cout_main_oeuvre(),
            'temps': infra.temps_reparation_optimal()
        })

df_infras = pd.DataFrame(all_infras)

# 1. Répartition par type d'infrastructure
ax1 = axes[0, 0]
type_count = df_infras['type'].value_counts()
ax1.pie(type_count.values, labels=type_count.index, autopct='%1.1f%%', colors=['#3498db', '#e74c3c', '#2ecc71'])
ax1.set_title('Repartition des infrastructures a reparer', fontsize=14, fontweight='bold')

# 2. Coût total par type d'infrastructure
ax2 = axes[0, 1]
cout_par_type = df_infras.groupby('type')[['cout_materiel', 'cout_main_oeuvre']].sum()
cout_par_type.plot(kind='bar', stacked=True, ax=ax2, color=['#3498db', '#e74c3c'])
ax2.set_xlabel('Type infrastructure', fontsize=12)
ax2.set_ylabel('Cout total (EUR)', fontsize=12)
ax2.set_title('Cout par type infrastructure', fontsize=14, fontweight='bold')
ax2.legend(['Materiel', 'Main d\'oeuvre'], loc='upper right')
ax2.grid(axis='y', alpha=0.3)
plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')

# 3. Longueur moyenne par type
ax3 = axes[1, 0]
longueur_moy = df_infras.groupby('type')['longueur'].mean()
ax3.bar(longueur_moy.index, longueur_moy.values, color=['#3498db', '#e74c3c', '#2ecc71'])
ax3.set_xlabel('Type infrastructure', fontsize=12)
ax3.set_ylabel('Longueur moyenne (m)', fontsize=12)
ax3.set_title('Longueur moyenne par type', fontsize=14, fontweight='bold')
ax3.grid(axis='y', alpha=0.3)
plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45, ha='right')

for i, v in enumerate(longueur_moy.values):
    ax3.text(i, v, f'{v:.1f}m', ha='center', va='bottom', fontsize=10)

# 4. Temps de réparation par type
ax4 = axes[1, 1]
temps_par_type = df_infras.groupby('type')['temps'].sum()
ax4.bar(temps_par_type.index, temps_par_type.values, color=['#3498db', '#e74c3c', '#2ecc71'])
ax4.set_xlabel('Type infrastructure', fontsize=12)
ax4.set_ylabel('Temps total (heures)', fontsize=12)
ax4.set_title('Temps total par type infrastructure', fontsize=14, fontweight='bold')
ax4.grid(axis='y', alpha=0.3)
plt.setp(ax4.xaxis.get_majorticklabels(), rotation=45, ha='right')

for i, v in enumerate(temps_par_type.values):
    ax4.text(i, v, f'{v:.0f}h', ha='center', va='bottom', fontsize=10)

plt.tight_layout()
plt.savefig('infrastructures_visualisation.png', dpi=300, bbox_inches='tight')
print("[OK] Graphiques infrastructures sauvegardes dans 'infrastructures_visualisation.png'")

# Afficher les statistiques
print("\n" + "="*60)
print("STATISTIQUES DETAILLEES")
print("="*60)

print("\nPar phase:")
stats_phase = df_travaux.groupby('phase').agg({
    'id_batiment': 'count',
    'nb_maisons': 'sum',
    'cout_total': 'sum',
    'temps_total': 'sum'
}).round(2)
stats_phase.columns = ['Batiments', 'Maisons', 'Cout total', 'Temps total']
print(stats_phase)

print("\nPar type d'infrastructure:")
stats_infra = df_infras.groupby('type').agg({
    'longueur': ['count', 'sum', 'mean'],
    'cout_materiel': 'sum',
    'cout_main_oeuvre': 'sum',
    'temps': 'sum'
}).round(2)
print(stats_infra)

print("\n" + "="*60)
