# MindScope — Script de présentation

Un script simple pour présenter le projet à votre professeur, du début à la fin.
Chaque partie contient **ce qu'il faut dire** (entre guillemets) et **ce qu'il faut montrer** à l'écran.
À la fin, vous trouverez les **questions que le professeur peut poser**, avec les réponses.

Durée de la présentation : environ 15 à 20 minutes.

---

## Partie 1 — Introduction (1 minute)

**Dire :**

> « Bonjour. Mon projet s'appelle **MindScope**. C'est une application web qui utilise le
> **machine learning** (apprentissage automatique) pour estimer le risque de **dépression chez les étudiants**.
>
> La dépression est très fréquente chez les étudiants. La pression académique, le manque de sommeil
> et les problèmes d'argent jouent un rôle, et beaucoup d'étudiants ne demandent jamais d'aide.
>
> Mon objectif était de créer une application qui :
> 1. prédit si un étudiant est à risque de dépression,
> 2. **explique** pourquoi,
> 3. donne des conseils à l'étudiant,
> 4. et fournit à l'administration de l'université des statistiques et des alertes. »

**Montrer :** la page d'accueil (`http://localhost:5000`).

---

## Partie 2 — Le dataset (2 minutes)

**Dire :**

> « J'ai utilisé un dataset appelé **Student Depression Dataset**. Il contient **27 901 étudiants**
> et **18 colonnes**.
>
> Chaque ligne correspond à un étudiant. Les colonnes décrivent l'étudiant : le genre, l'âge, la pression
> académique, la moyenne (CGPA), la satisfaction envers les études, la durée de sommeil, les habitudes
> alimentaires, le diplôme, les heures d'étude, le stress financier, les antécédents familiaux de maladie
> mentale, et s'il a déjà eu des pensées suicidaires.
>
> La dernière colonne s'appelle **Depression**. Elle vaut **1** si l'étudiant est déprimé et **0** sinon.
> C'est la colonne que le modèle doit apprendre à prédire. On l'appelle la **variable cible**.
>
> Dans ce dataset, **58,6 %** des étudiants sont déprimés et 41,4 % ne le sont pas. Les deux groupes
> sont donc assez équilibrés. »

**Montrer :** Admin → **Gestion du dataset** → onglet *Aperçu des données*, puis *Résumé des colonnes*.

### Le nettoyage des données

**Dire :**

> « Avant l'entraînement, j'ai nettoyé les données :
> - J'ai supprimé **30 lignes** où le sommeil ou l'alimentation valait « Others », car cela ne veut rien dire pour le modèle.
> - J'ai supprimé **3 lignes** avec une valeur manquante dans le stress financier.
> - Il reste donc **27 868 étudiants**.
>
> J'ai aussi supprimé des colonnes qui n'aident pas le modèle :
> - `id`, car c'est seulement un numéro pour identifier la ligne ;
> - `City`, car il y a 52 villes différentes, c'est trop et pas utile ;
> - `Profession`, `Work Pressure` et `Job Satisfaction`, car presque toutes les valeurs sont identiques
>   (presque tout le monde est étudiant, avec une pression au travail de 0). Une colonne qui ne change
>   jamais n'apprend rien au modèle. »

**Montrer :** Gestion du dataset → onglet *Rapport de nettoyage*.

### La préparation des données (feature engineering)

**Dire :**

> « Un modèle ne comprend que des **nombres**, donc j'ai transformé le texte en nombres :
> - **Sommeil** : « Moins de 5 heures » → 4,5 ; « 5-6 heures » → 5,5 ; « 7-8 heures » → 7,5 ; « Plus de 8 heures » → 8,5
> - **Alimentation** : Mauvaise → 0, Moyenne → 1, Saine → 2
> - Les réponses **Oui / Non** → 1 / 0
> - **Genre** : Homme → 1, Femme → 0
> - **Diplôme** : j'ai regroupé les 28 diplômes en 4 niveaux : lycée, licence, master, doctorat.
>
> Ensuite, j'ai **standardisé** les nombres. Cela veut dire que je les ai tous mis sur la même échelle,
> pour qu'un grand nombre comme l'âge (20) ne compte pas plus qu'un petit nombre comme la pression (3),
> simplement parce qu'il est plus grand. »

---

## Partie 3 — Le machine learning expliqué simplement (5 minutes)

### Qu'est-ce que le machine learning ?

**Dire :**

> « Le machine learning, c'est quand l'ordinateur **apprend à partir d'exemples** au lieu de suivre
> des règles que j'écris à la main.
>
> Je donne au modèle des milliers d'étudiants **avec la réponse** (déprimé ou non). Le modèle cherche
> des tendances, par exemple : *les étudiants avec une forte pression et peu de sommeil sont souvent
> déprimés*. Après l'apprentissage, il peut **prédire** la réponse pour un **nouvel étudiant** qu'il
> n'a jamais vu. »

### Quel type d'apprentissage ?

**Dire :**

> « C'est de l'**apprentissage supervisé**.
> « Supervisé » veut dire que pendant l'entraînement, le modèle **connaît la bonne réponse** pour chaque
> étudiant, comme un élève qui apprend avec des exercices corrigés.
>
> Plus précisément, c'est un problème de **classification**, car la réponse est une **catégorie** :
> déprimé (1) ou non déprimé (0). Comme il n'y a que deux catégories, on parle de
> **classification binaire**.
>
> (L'autre grande famille est la *régression*, où l'on prédit un nombre, comme un prix ou une
> température. Ici, on prédit une catégorie, donc c'est de la classification.) »

### Entraînement et test

**Dire :**

> « J'ai séparé les données en deux parties :
> - **80 % pour l'entraînement** (22 294 étudiants) : le modèle apprend avec eux.
> - **20 % pour le test** (5 574 étudiants) : le modèle **ne les voit jamais** pendant l'entraînement.
>
> C'est comme un examen : si on donne aux élèves les questions exactes de l'examen pour réviser,
> une bonne note ne prouve rien. Donc je teste le modèle sur des étudiants qu'il n'a jamais vus.
> Cela montre s'il a vraiment appris ou s'il a seulement mémorisé.
>
> La séparation est **stratifiée** : les deux parties gardent la même proportion d'étudiants
> déprimés (58,6 %). »

### Les 5 modèles que j'ai comparés

**Dire :**

> « Je n'ai pas entraîné un seul modèle. J'ai entraîné **5 algorithmes différents** et je les ai comparés : »

| Modèle | Comment il fonctionne, en mots simples |
|---|---|
| **Régression logistique** | Donne à chaque facteur un **poids** (une importance). Elle additionne les poids pour obtenir un score, puis transforme ce score en probabilité entre 0 % et 100 %. |
| **Arbre de décision** | Pose une série de questions oui/non, comme un organigramme : *« Pression > 3 ? » → « Sommeil < 5 h ? » → …* jusqu'à arriver à une réponse. |
| **Random Forest (forêt aléatoire)** | Construit **250 arbres de décision différents**, et chacun vote. La majorité gagne. Beaucoup d'arbres ensemble font moins d'erreurs qu'un seul arbre. |
| **Gradient Boosting** | Construit des arbres **l'un après l'autre**. Chaque nouvel arbre essaie de **corriger les erreurs** des arbres précédents. |
| **K plus proches voisins (KNN)** | Cherche les **25 étudiants les plus semblables** au nouvel étudiant. Si la plupart sont déprimés, il prédit « déprimé ». |

**Montrer :** Admin → **Gestion des modèles** (les 5 cartes de modèles).

### Le modèle choisi : la régression logistique

**Dire :**

> « Le meilleur modèle est la **régression logistique**. Son nom contient « régression », mais c'est
> un algorithme de **classification**, ce qui peut prêter à confusion.
>
> Comment il fonctionne :
> 1. Chaque facteur reçoit un **poids**. Un poids positif augmente le risque, un poids négatif le diminue.
>    Par exemple, la pression académique a un poids positif.
> 2. Le modèle calcule un **score** : poids × valeur pour chaque facteur, le tout additionné.
> 3. Il passe le score dans une fonction appelée **sigmoïde**, qui transforme n'importe quel nombre
>    en **probabilité entre 0 et 1**.
> 4. Si la probabilité est de **50 % ou plus**, l'étudiant est classé **déprimé**.
>
> Pendant l'entraînement, le modèle ajuste les poids encore et encore pour faire le moins d'erreurs
> possible sur les 22 294 étudiants d'entraînement. »

**Pourquoi il a gagné (dire) :**

> « Il a obtenu le meilleur F1-score. Il est aussi **simple, rapide et facile à expliquer**, ce qui est
> important dans un sujet de santé. Les modèles plus complexes (Random Forest, Gradient Boosting) n'ont
> pas fait mieux, car les relations dans ces données sont assez simples. »

---

## Partie 4 — Les résultats (évaluation) (3 minutes)

**Montrer :** la page **Performance du modèle**.

**Dire :**

> « Voici les résultats de la régression logistique sur les **5 574 étudiants de test** : »

| Métrique | Score | Signification simple |
|---|---|---|
| **Accuracy (exactitude)** | **85,7 %** | Sur 100 étudiants, le modèle a raison pour environ 86. |
| **Précision** | **86,6 %** | Quand le modèle dit « déprimé », il a raison 87 % du temps. |
| **Rappel (recall)** | **89,5 %** | Parmi tous les étudiants vraiment déprimés, le modèle **en trouve environ 90 %**. |
| **F1-score** | **88,0 %** | Un équilibre entre la précision et le rappel (un seul score). |
| **ROC-AUC** | **92,4 %** | La capacité du modèle à classer les étudiants à risque au-dessus des autres (100 % = parfait, 50 % = hasard). |

### La matrice de confusion

**Dire :**

> « La matrice de confusion montre exactement où le modèle a raison et où il se trompe : »

| | Prédit : non déprimé | Prédit : déprimé |
|---|---|---|
| **Réellement non déprimé** | **1 857** ✔ correct | **453** ✘ fausse alerte |
| **Réellement déprimé** | **342** ✘ manqué | **2 922** ✔ correct |

> « Je la lis :
> - **2 922 + 1 857 = 4 779** bonnes réponses sur 5 574.
> - **453 faux positifs** : le modèle a dit « déprimé » mais l'étudiant allait bien. C'est une fausse alerte.
> - **342 faux négatifs** : le modèle a **manqué** un étudiant déprimé.
>
> En santé mentale, **les faux négatifs sont les plus dangereux**, car un étudiant qui a besoin d'aide
> n'est pas détecté. C'est pourquoi le **rappel de 89,5 %** est important pour ce projet. »

### Les facteurs les plus importants

**Dire :**

> « Le modèle nous dit aussi quels facteurs comptent le plus. Les principaux sont :
> 1. **Les pensées suicidaires**
> 2. **La pression académique**
> 3. **Le stress financier**
> 4. **L'âge** (les étudiants plus jeunes sont plus à risque)
>
> J'ai mesuré cela avec l'**importance par permutation** : je mélange au hasard les valeurs d'un
> facteur, et je regarde de combien le modèle devient moins bon. S'il devient beaucoup moins bon,
> c'est que ce facteur était important. »

**Montrer :** Performance du modèle → graphique *Importance des variables*, et la *Courbe ROC*.

---

## Partie 5 — Démonstration de l'espace utilisateur (étudiant) (3 minutes)

**Dire :**

> « Maintenant, je vous montre l'application du **côté de l'étudiant**. »

1. **Questionnaire** (le montrer)
   > « L'étudiant répond à 12 questions en 3 courtes étapes : à propos de vous, études, mode de vie et santé.
   > Il peut l'utiliser **sans compte** (en invité), mais dans ce cas rien n'est enregistré. »

2. **Page de résultat** (envoyer le questionnaire)
   > « L'étudiant obtient :
   > - le **pourcentage de risque** dans une jauge,
   > - un **niveau** : faible (moins de 35 %), modéré, ou élevé (plus de 65 %),
   > - une **explication** : quelles réponses ont augmenté le risque (en rouge) et lesquelles l'ont
   >   diminué (en vert). Pour chaque facteur, je remplace la réponse de l'étudiant par celle d'un
   >   *étudiant type* et je mesure de combien le risque change. »

3. **Simulateur « et si »** (bouger les curseurs)
   > « C'est mon ajout personnel. L'étudiant peut modifier ses habitudes, comme dormir plus ou avoir
   > moins de stress, et **voir le risque changer en direct**. Par exemple, un étudiant est passé de
   > **26 % à 68 %** simplement en mettant le sommeil à moins de 5 heures et la pression au maximum.
   > Cela montre à l'étudiant ce qu'il peut améliorer. »

4. **Conseils et sécurité**
   > « L'application donne des **conseils personnalisés** selon les facteurs qui augmentent le risque.
   > Si le risque est élevé, ou si l'étudiant déclare des pensées suicidaires, un **message d'aide** avec
   > des contacts d'urgence s'affiche. L'application ne laisse jamais un étudiant seul face à un mauvais résultat. »

5. **Historique, profil, paramètres**
   > « Avec un compte, l'étudiant peut voir tous ses anciens résultats et un **graphique d'évolution**,
   > télécharger son résultat en **PDF**, modifier son profil, choisir le **français ou l'anglais**,
   > le **mode sombre**, et gérer sa **confidentialité** : désactiver l'enregistrement, supprimer
   > l'historique ou supprimer son compte. »

---

## Partie 6 — Démonstration de l'espace administrateur (3 minutes)

**Dire :**

> « Maintenant, le **côté administrateur**, par exemple pour le service d'écoute de l'université.
> Je me connecte avec le compte admin. »

1. **Tableau de bord**
   > « Les chiffres clés du dataset et de l'application : nombre d'étudiants, taux de dépression,
   > prédictions par jour, niveaux de risque et dernières prédictions. »

2. **Visualisation des données**
   > « Des graphiques qui montrent le taux de dépression selon le sommeil, l'alimentation, la pression,
   > le stress financier, l'âge, le genre, la ville, ainsi qu'une **matrice de corrélation**. Par exemple,
   > on voit clairement que le taux de dépression augmente avec la pression académique. »

3. **Gestion des utilisateurs**
   > « L'admin peut créer, désactiver ou supprimer des comptes, et changer les rôles. Il y a aussi une
   > liste d'**alertes à risque élevé** : les étudiants avec un résultat élevé. L'admin peut les contacter,
   > écrire une note et marquer le cas comme traité. Les messages du formulaire de contact arrivent aussi ici. »

4. **Gestion du dataset**
   > « L'admin peut consulter et rechercher dans les données, voir un résumé de chaque colonne,
   > télécharger les données brutes ou nettoyées, et **importer un nouveau fichier CSV**.
   > L'ancien fichier est toujours sauvegardé avant. »

5. **Gestion des modèles**
   > « L'admin peut **réentraîner les 5 modèles** en un clic, les comparer, et choisir le modèle
   > que l'application utilise. »

6. **Rapports**
   > « L'admin peut télécharger des **rapports PDF** : analyse du dataset, performance des modèles,
   > activité, ou un rapport complet. Il y a aussi un export CSV de toutes les prédictions. »

7. **Paramètres**
   > « L'admin peut changer le seuil de risque élevé, le message d'aide, et ouvrir ou fermer les inscriptions. »

---

## Partie 7 — Les technologies (1 minute)

**Dire :**

> « J'ai utilisé :
> - **Python** pour tout le projet,
> - **pandas** pour charger et nettoyer les données,
> - **scikit-learn** pour le machine learning (les 5 modèles, les métriques),
> - **Flask** pour construire l'application web,
> - **SQLite** comme base de données (utilisateurs et prédictions),
> - **Bootstrap** pour le design et **Chart.js** pour les graphiques,
> - **ReportLab** pour générer les rapports PDF. »

---

## Partie 8 — Limites et conclusion (1 minute)

**Dire :**

> « Le projet a quelques limites :
> - Ce n'est **pas un diagnostic médical**. Le modèle trouve des tendances statistiques, pas des causes.
> - Il peut se tromper : environ **14 étudiants sur 100**.
> - Les données viennent d'un seul pays (l'Inde), donc les résultats peuvent être différents ailleurs.
> - Les réponses sont déclarées par les étudiants eux-mêmes, donc elles dépendent de leur honnêteté.
>
> En conclusion, j'ai construit une application complète : du nettoyage des données et de la comparaison
> de 5 modèles, jusqu'à une application web avec un espace étudiant et un espace administrateur.
> Le modèle choisi, la régression logistique, atteint **85,7 % d'exactitude** et trouve **environ 90 %
> des étudiants déprimés**. Chaque résultat est expliqué, pour que l'étudiant le comprenne et soit
> orienté vers une vraie aide.
>
> Merci. Je suis prêt pour vos questions. »

---

## Questions que le professeur peut poser

**Q : Pourquoi la régression logistique et pas Random Forest ?**
> Tous les modèles ont des résultats proches (84 à 86 % d'exactitude). La régression logistique a le
> meilleur F1-score, et elle est plus simple, plus rapide et plus facile à expliquer, ce qui compte
> dans un sujet de santé.

**Q : Est-ce de l'apprentissage supervisé ou non supervisé ?**
> Supervisé, car on entraîne avec la bonne réponse (la colonne Depression). C'est de la classification binaire.

**Q : Pourquoi le nom contient « régression » si c'est de la classification ?**
> La régression logistique calcule un score comme une régression, puis la fonction sigmoïde le transforme
> en probabilité, et on coupe à 50 % pour obtenir une classe. Elle sert donc à la classification.

**Q : Qu'est-ce que le surapprentissage (overfitting), et l'avez-vous vérifié ?**
> Le surapprentissage, c'est quand un modèle mémorise les données d'entraînement mais échoue sur de
> nouvelles données. J'ai testé sur 20 % de données que le modèle n'avait jamais vues, et j'ai limité la
> profondeur des arbres. Les scores de test sont bons, donc le modèle généralise bien.

**Q : Pourquoi 80/20 ?**
> C'est une séparation classique : assez de données pour apprendre (22 294 étudiants) et assez pour
> tester de façon fiable (5 574 étudiants).

**Q : Quelle est la différence entre la précision et le rappel ?**
> La précision : quand le modèle dit « déprimé », combien de fois il a raison. Le rappel : parmi tous
> les étudiants déprimés, combien le modèle en trouve. Ici, le rappel est plus important, car manquer
> un étudiant déprimé est plus grave qu'une fausse alerte.

**Q : Pourquoi avez-vous supprimé la colonne City (ville) ?**
> 52 villes différentes, sans lien clair avec la dépression. Cela rendrait le modèle plus complexe sans
> l'améliorer, et c'est aussi plus respectueux de la vie privée des étudiants.

**Q : Pourquoi standardiser les données ?**
> Pour que tous les facteurs soient sur la même échelle. Sinon, un facteur avec de grands nombres,
> comme l'âge, pourrait sembler plus important juste parce que ses nombres sont plus grands.

**Q : Comment fonctionne l'explication ?**
> Pour chaque facteur, je remplace la valeur de l'étudiant par celle d'un étudiant type (la médiane),
> et je mesure de combien le risque change. Un grand changement veut dire que ce facteur était
> important pour cet étudiant.

**Q : Les données sont-elles équilibrées ?**
> Assez : 58,6 % de déprimés et 41,4 % de non déprimés. J'ai utilisé une séparation stratifiée pour que
> l'entraînement et le test gardent cette proportion.

**Q : Que pourriez-vous améliorer ?**
> Ajouter des données d'autres pays, utiliser la validation croisée pour comparer les modèles de façon
> plus stricte, ajouter une version en arabe, et tester l'application avec de vrais étudiants et des psychologues.

---

## Liste de vérification avant la démonstration

1. Ouvrir un terminal et aller dans le dossier du projet :
   `cd "C:\Users\Baba Oussama\Desktop\ML_PROGECT"`
2. Lancer l'application : `python run.py`
3. Ouvrir `http://localhost:5000`
4. Connexion admin : `admin@mindscope.local` / `Admin@2026`
5. Connexion étudiant : `demo.student@mindscope.local` / `Student2026`
6. Conseil : faites 2 ou 3 tests avec le compte étudiant avant la présentation, pour que le graphique
   d'historique et le tableau de bord admin aient des données à afficher.
7. Pour montrer l'application en français, cliquez sur le bouton **EN / FR** en haut à droite.
