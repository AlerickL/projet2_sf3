/*
 * The part "Développer une simulation, pas à pas" (T-208): how to approach a simulation of one's
 * own, from the framing to the delivery. No phenomenon: skeletons with neutral names (MyState,
 * MySimulation, QMyView, QMyWindow). The simulation and its test stop changing at step 3; the
 * wiring grows, one piece at a time. Plan: simulation/__work__/explainer/approche/plan.md.
 *
 * A step is a set of blocks, each under a mark of the margin. Three marks are its own (Objectif,
 * À vérifier, Reste à faire); the others are those of the routes (explainer.js, Marks, rendered by
 * marksHtml). Every skeleton was run (plan, §3.12); the outputs quoted come from those runs.
 *
 *   title, short        the title, and its short form for the line of the map on a phone
 *   objective           Objectif (markup)
 *   def                 Définition, when a term is born (markup), or null
 *   text                Explication: sentences, or tables (a string that starts with "<div")
 *   code                Dans le code: sentences, and snippets { file, from, code }; `file` names the
 *                       module, `from` the modules its unmarked lines come from (moved code)
 *   uml                 En UML: { excerpt, lead } (uml.js, Excerpts), or null; nothing when the key
 *                       is missing
 *   figure              { also: "check" } adds the figure of the test under the overview
 *   fresh, notes        Dans la figure: "Nouveau :", then notes
 *   check, otherwise    À vérifier: what to observe, then the lines "Sinon : symptom → cause"
 *   next                Reste à faire
 *   links               [["c" | "b", step number], ["uml", section id]]: links to the routes and
 *                       to the reference; a third element "same" says "the same piece"
 *   more                { block: [complement id] }: existing complements (complements.js)
 *
 * In the texts, the markup of the routes: [[...]] a formula, {term} a tooltip (terms.js). In the
 * code: "+" opens a new line, {+...+} marks the new part of a line already seen.
 *
 * The overview and the figure of the test come from approach_figures.js (ApproachFigures); without
 * it, the figure is an empty frame. Under node, everything that renders HTML is pure.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(null);
  else root.Approach = factory(root);
}(typeof self !== "undefined" ? self : this, function (browser) {
  "use strict";

  const Title = "Développer une simulation, pas à pas";
  // The central message, said at the opening (plan, §0).
  const Lead = "Une simulation se développe à partir d'un minimum qui tourne : la simulation, son test et le moteur, sans panneau ni visuel. La simulation et son test ne changent plus ensuite ; le branchement grandit, une pièce à la fois.";
  const Note = "Chaque étape finit par « À vérifier » : ce qui doit marcher à la fin de l'étape, puis le symptôme d'un oubli et sa cause. Le code est générique, à adapter : aucun exemple, des noms neutres.";

  // A table of a text block: its head, then its rows; each cell carries the name of its column, for
  // the cards of a phone.
  function table(head, rows) {
    const cells = (row) => row.map((cell, i) => `<td data-label="${head[i]}">${cell}</td>`).join("");
    return `<div class="map-scroll"><table class="ap-table"><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead>`
      + `<tbody>${rows.map((row) => `<tr>${cells(row)}</tr>`).join("")}</tbody></table></div>`;
  }

  const Steps = [
    {
      title: "Cadrer et nommer les pièces",
      short: "Le cadrage",
      objective: "Avant toute ligne de code, remplir une fiche en sept questions, puis nommer les pièces et les fichiers.",
      def: null,
      text: [
        "Une simulation commence sur papier. La fiche tient en une page ; chaque réponse deviendra une pièce du code, à l'étape 2.",
        table(["Question", "Ce qu'on écrit"], [
          ["1. Qu'est-ce qui évolue ?", "les grandeurs qui suffisent à prévoir la suite : le futur {vecteur d'état} [[\\bold{s}]]"],
          ["2. Selon quelle règle ?", "l'état suivant à partir de l'état courant, [[\\bold{s}_{k+1} = f(\\bold{s}_k, Δt)]] : en mots, puis en équations"],
          ["3. Avec quel pas de temps ?", "[[Δt]], et la raison de sa valeur : assez petit pour la justesse, assez grand pour la vitesse"],
          ["4. Avec quels paramètres ?", "les grandeurs de la règle qui ne changent pas d'un pas à l'autre ; elles restent hors de l'état"],
          ["5. Avec quelles simplifications ?", "ce que le modèle néglige, écrit noir sur blanc"],
          ["6. Que veut-on voir et mesurer ?", "le dessin, les courbes ; ce qui se déduit de l'état se calcule dans l'interface, jamais dans <code>frozen_state()</code>"],
          ["7. Comment saura-t-on que c'est juste ?", "un cas dont on connaît la réponse ; une grandeur qui doit rester constante, ou bornée"],
        ]),
        "Les pièces, ensuite. Quatre classes s'écrivent ; le reste est fourni par la bibliothèque.",
        table(["Pièce", "Origine", "Rôle", "Fil", "Étape"], [
          ["<code>MyState</code>", "écrite", "l'état figé, copié pour l'interface", "créé dans le fil du moteur, lu dans celui de l'interface", "2"],
          ["<code>MySimulation</code>", "écrite", "la simulation : le contrat, sans aucun code Qt", "moteur", "2"],
          ["<code>QMyWindow</code>", "écrite", "la fenêtre : elle possède le moteur et range le reste", "interface", "4"],
          ["<code>QMyView</code>", "écrite", "le dessin de l'état", "interface", "5"],
          ["<code>Simulation[S]</code>, <code>Snapshot[S]</code>", "fournies", "le contrat ; l'instantané, qui porte l'état figé et l'horloge du moteur", "moteur, puis interface", "2, 3"],
          ["<code>QSimulationEngine</code>", "fournie", "le moteur : il exécute la simulation dans son propre fil", "interface pour l'objet, moteur pour le calcul", "3"],
          ["<code>QSimulationControlPanel</code>", "fournie", "le panneau de commande", "interface", "4"],
          ["<code>QSimulationView[S]</code>", "fournie", "la base des vues", "interface", "5"],
          ["<code>check_simulation()</code>, <code>frozen_copy()</code>, <code>periodForRate()</code>", "fournies", "le test fondamental ; la copie figée d'un tableau ; la période d'une fréquence", "celui qui les appelle", "2, 3"],
        ]),
        "Cinq fichiers, côte à côte dans un même dossier.",
        table(["Fichier", "Contenu"], [
          ["<code>my_simulation.py</code>", "<code>MyState</code> et <code>MySimulation</code> ; aucun import de Qt"],
          ["<code>test_my_simulation.py</code>", "les tests de la simulation, sans Qt"],
          ["<code>q_my_view.py</code>", "<code>QMyView</code>"],
          ["<code>q_my_window.py</code>", "<code>QMyWindow</code>"],
          ["<code>main.py</code>", "la fonction <code>main()</code>, qui crée l'application et la fenêtre"],
        ]),
        "Le nom d'une classe dérivée de Qt commence par <code>Q</code>, et celui de son module par <code>q_</code> : le nom dit d'où vient la classe.",
        "Deux règles valent pour toute la suite. Aucun code Qt dans la simulation. Une fois la simulation remise au moteur, l'interface ne l'appelle plus jamais directement.",
      ],
      code: [
        "Les imports de la bibliothèque passent par ses deux paquets. Chacun réexporte ce qu'une application importe.",
        { file: null, code: `+# core : le contrat, le test fondamental et le moteur ; il n'importe que QtCore
+from edustem.pyside6.simulation.core import QSimulationEngine, Simulation, Snapshot, check_simulation, frozen_copy, periodForRate
+# widgets : le panneau de commande et la base des vues
+from edustem.pyside6.simulation.widgets import QSimulationControlPanel, QSimulationView` },
      ],
      uml: null,
      figure: {},
      fresh: "les pièces de la méthode, toutes à venir, et la cible en pointillé : le minimum qui tourne, sans panneau ni visuel",
      notes: [
        "La vue d'ensemble revient à chaque étape. Une pièce pleine est en place ; soulignée en jaune, elle s'ajoute à l'étape ; en pointillé, elle viendra plus tard. Un clic sur une pièce ouvre l'étape qui l'ajoute.",
      ],
      check: ["Rien ne tourne encore. La fiche est remplie, et les cinq fichiers existent, vides."],
      otherwise: [["une grandeur de l'état se déduit d'une autre", "la retirer de l'état : l'interface la calculera, à l'étape 5"]],
      next: "Écrire l'état et la simulation, puis prouver qu'ils respectent le contrat.",
      links: [["c", 1], ["c", 2], ["c", 3], ["uml", "integrator"]],
      more: { text: [1] },
    },
    {
      title: "La simulation et son test fondamental",
      short: "La simulation",
      objective: "Écrire l'état et la simulation, sans code Qt, et prouver qu'ils respectent le contrat.",
      def: "Le <b>test fondamental</b>, <code>check_simulation()</code>, exerce une simulation comme le moteur le fera. Il rend une phrase par règle du {contrat} enfreinte. La liste vide dit que la forme est respectée, pas que le modèle est juste.</p><p>La <b>graine</b> est le nombre qui fixe la suite des tirages d'un générateur aléatoire. Recréer le générateur avec la même graine dans <code>reset()</code> rejoue la même trajectoire : un bogue devient reproductible.",
      text: [
        "La fiche devient du code, pièce par pièce.",
        table(["Fiche", "Code", "Étape"], [
          ["ce qui évolue", "les champs de <code>MyState</code>", "2"],
          ["la règle", "<code>step()</code>", "2"],
          ["le pas de temps", "la propriété <code>dt</code>", "2"],
          ["les paramètres", "des constantes ou des attributs de <code>MySimulation</code>, fixés au constructeur ; des {réglages|réglage} <code>set_…()</code> s'ils changent en marche", "2, 6"],
          ["ce qu'on veut voir", "<code>paintState()</code> de <code>QMyView</code>", "5"],
          ["ce qu'on veut mesurer", "un graphique", "7"],
          ["comment on saura que c'est juste", "les tests du modèle", "9"],
        ]),
        "L'<b>état figé</b>, <code>MyState</code>, est la copie de l'état que rend la simulation, par <code>frozen_state()</code> : une classe de données {figée}, déclarée par <code>@dataclass(frozen=True)</code>. Un tableau numpy y entre par <code>frozen_copy()</code>, une copie en lecture seule : l'interface lit l'état figé pendant que le moteur calcule l'état suivant.",
        "La simulation dérive de <code>Simulation[MyState]</code> et écrit les quatre membres du contrat. <code>@override</code> marque chacun ; l'étape 23 du parcours par couches dit pourquoi.",
        "Quatre règles, une par membre. <code>dt</code> ne change que par <code>modify()</code>, entre deux tics ; le squelette le garde constant. <code>step()</code> ne fait aucune entrée ni sortie, et rend toujours la main. <code>frozen_state()</code> copie et ne calcule pas. <code>reset()</code> remet l'état à son point de départ, pas les réglages.",
        "La règle du squelette est sans phénomène : chaque grandeur avance de [[Δt]] par pas, et revient à 0 quand elle atteint 1. Elle reste donc dans [[[0, 1[]]. Elle est simple à dessiner et à vérifier.",
        "La première version crée le générateur dans <code>__init__</code>. Le test échoue, avec ce message : <code>['reset() did not restore the initial state']</code>. Le générateur a continué sa suite : le second <code>reset()</code> tire d'autres valeurs. Le correctif recrée le générateur dans <code>reset()</code>, avec la graine.",
        "Le test s'appelle avant la remise au moteur. Une fois remise, la simulation ne s'appelle plus directement : elle vit dans le fil du moteur.",
      ],
      code: [
        "La première version, avec un essai sans moteur à la fin du module. Le générateur est créé une seule fois, dans <code>__init__</code> :",
        { file: "my_simulation.py", code: `+from dataclasses import dataclass
+from typing import override

+import numpy as np

+from edustem.pyside6.simulation.core import Simulation, frozen_copy


+@dataclass(frozen=True)
+class MyState:                                   # l'état figé, livré à l'interface
+    values: np.ndarray                           # les grandeurs d'état, en lecture seule


+class MySimulation(Simulation[MyState]):         # le contrat, sans aucun code Qt
+    def __init__(self, dt: float = 0.01, size: int = 3, seed: int = 0) -> None:
+        self.__dt = dt                           # le pas de temps, en s
+        self.__size = size                       # le nombre de grandeurs
+        self.__seed = seed                       # la graine : le même état initial à chaque reset()
+        self.__rng = np.random.default_rng(seed)  # première version : le test échouera
+        self.__values = np.empty(0)              # l'état courant, écrit par reset() et step()
+        self.reset()

+    @property
+    @override
+    def dt(self) -> float:                       # fil du moteur : relu à chaque tic
+        return self.__dt

+    @override
+    def reset(self) -> None:                     # fil du moteur : l'état initial
+        self.__values = self.__rng.random(self.__size)

+    @override
+    def step(self) -> None:                      # fil du moteur : un pas, s ← f(s, Δt), tout numpy
+        self.__values = np.mod(self.__values + self.__dt, 1.0)   # avance de Δt, reste dans [0, 1[

+    @override
+    def frozen_state(self) -> MyState:           # fil du moteur : copie, ne calcule pas
+        return MyState(frozen_copy(self.__values))


+if __name__ == "__main__":                       # un essai, sans moteur : python my_simulation.py
+    simulation = MySimulation()
+    print(simulation.frozen_state().values)      # l'état initial
+    for _ in range(3):
+        simulation.step()
+        print(simulation.frozen_state().values)  # trois états qui changent
+    simulation.reset()
+    print(simulation.frozen_state().values)      # l'état initial, à nouveau` },
        "Le test fondamental, dans son propre module :",
        { file: "test_my_simulation.py", code: `+import unittest

+from edustem.pyside6.simulation.core import check_simulation

+from my_simulation import MySimulation


+class MySimulationTests(unittest.TestCase):
+    def test_follows_the_contract(self) -> None:           # le test fondamental
+        self.assertEqual(check_simulation(MySimulation()), [])` },
        "Le correctif. La ligne du générateur quitte <code>__init__</code> ; une ligne neuve le recrée dans <code>reset()</code>, à partir de la graine :",
        { file: "my_simulation.py", code: `    def __init__(self, dt: float = 0.01, size: int = 3, seed: int = 0) -> None:
        self.__dt = dt                           # le pas de temps, en s
        self.__size = size                       # le nombre de grandeurs
        self.__seed = seed                       # la graine : le même état initial à chaque reset()
        self.__values = np.empty(0)              # l'état courant, écrit par reset() et step()
        self.reset()

    @override
    def reset(self) -> None:                     # fil du moteur : l'état initial
+        self.__rng = np.random.default_rng(self.__seed)   # le générateur recréé : le même tirage à chaque fois
        self.__values = self.__rng.random(self.__size)` },
      ],
      uml: {
        excerpt: "a2",
        lead: "Les mêmes classes en diagramme. <code>MySimulation</code> hérite du contrat <code>Simulation</code>, avec la liaison <code>S = MyState</code> ; elle crée les <code>MyState</code> et se sert de <code>frozen_copy()</code>. <code>check_simulation()</code> vérifie toute <code>Simulation</code>. <code>MyState</code> porte <code>«dataclass»</code> au-dessus de son nom et <code>&#123;frozen=True&#125;</code> sous lui : une classe de données de Python, dont les champs ne se réaffectent plus après la création. Le gris marque ce qui s'écrit.",
      },
      figure: { also: "check" },
      fresh: "<code>MyState</code> et <code>MySimulation</code>, et <code>check_simulation()</code> contre eux",
      notes: [
        "Sous la vue d'ensemble, le parcours du test : ses appels, dans l'ordre de <code>check_simulation()</code>, et sous chaque règle le message rendu quand elle est enfreinte. Un échec se lit là.",
      ],
      check: [
        "<code>python -m unittest test_my_simulation</code> se termine par <code>OK</code>.",
        "<code>python my_simulation.py</code> imprime l'état initial, <code>[0.63696169 0.26978671 0.04097352]</code> avec la graine 0, puis trois états qui avancent de 0.01, puis l'état après <code>reset()</code>, égal au premier. Avec la première version, ce dernier état diffère : <code>[0.01652764 0.81327024 0.91275558]</code>.",
      ],
      otherwise: [
        ["la liste du test n'est pas vide", "chercher son message dans la figure du parcours, sous la règle qu'il nomme"],
        ["<code>TypeError</code> à la construction de <code>MySimulation</code>", "un membre du contrat manque, ou son nom est mal écrit"],
      ],
      next: "Faire tourner la simulation dans le fil du moteur, sans rien dessiner.",
      links: [["c", 12], ["c", 23, "same"], ["uml", "contract"]],
    },
    {
      title: "Le minimum qui tourne, sans fenêtre",
      short: "Le minimum",
      objective: "Faire tourner la simulation dans le fil du moteur, et le voir, sans aucun widget.",
      def: null,
      text: [
        "<b>Rien d'autre n'est nécessaire pour qu'une simulation tourne : la simulation, le moteur, une fonction qui reçoit les instantanés.</b> La simulation et son test ne changeront plus. Le branchement grandit ensuite, une pièce à la fois.",
        "L'application Qt se crée d'abord. <code>QCoreApplication</code> suffit : le moteur n'importe que <code>QtCore</code>, et rien ici n'est un widget. Sans application créée avant lui, le moteur ne tourne pas : au plus l'état initial s'affiche. Plus rarement, la fin du programme bloque aussi.",
        "La construction du moteur démarre son {fil d'exécution}, lance la livraison des instantanés et demande l'état initial. Le moteur émet chaque instantané par le {signal} <code>snapshotReady</code>. Une fonction le reçoit et imprime trois champs du <code>Snapshot</code> : <code>time</code>, le {temps simulé} ; <code>step_count</code>, le nombre de pas ; <code>state</code>, l'état figé rendu par <code>frozen_state()</code>. <code>@Slot(Snapshot)</code> la déclare comme slot, branché à un signal.",
        "<span class=\"fresh\"><b>L'état figé et l'instantané.</b></span> Trois mots, trois objets. L'<b>état</b> vit dans la simulation, dans le fil du moteur : chaque pas le modifie. L'<b>état figé</b>, un <code>MyState</code>, est sa copie qui ne change plus, rendue par <code>frozen_state()</code>. L'<b>instantané</b>, un <code>Snapshot</code>, emballe l'état figé avec l'horloge du moteur. Le trajet : dans le fil du moteur, la simulation rend l'état figé, et le moteur l'emballe dans un instantané ; <code>snapshotReady</code> livre l'instantané au fil de l'interface. À chaque endroit du code, on tient l'un des trois :",
        table(["Où l'on est", "Ce qu'on tient", "Comment lire les valeurs"], [
          ["dans <code>MySimulation</code> : <code>step()</code>, <code>reset()</code> ; fil du moteur", "l'état, que chaque pas modifie", "<code>self.__values</code>"],
          ["à la sortie de <code>frozen_state()</code> : l'essai sans moteur, un test", "l'état figé, un <code>MyState</code>", "<code>simulation.frozen_state().values</code>"],
          ["dans un slot de <code>snapshotReady</code>, comme <code>print_snapshot()</code> ; fil de l'interface", "l'instantané, un <code>Snapshot[MyState]</code> : l'état figé, l'horloge et les mesures du moteur", "<code>snapshot.state.values</code> ; le temps simulé : <code>snapshot.time</code>"],
          ["dans <code>paintState(painter, state)</code> de la vue, à l'étape 5 ; fil de l'interface", "l'état figé du dernier instantané gardé", "<code>state.values</code> ; le temps simulé : <code>self.snapshot().time</code>, jamais <code>None</code> pendant <code>paintState()</code>"],
        ]),
        "<code>setTickPeriod(periodForRate(60))</code> règle le tic du moteur à 17 ms, la période entière la plus proche de 1000/60 : environ 58,8 tics par seconde, près des soixante demandés. À chaque tic, le moteur fait les pas dus au {temps réel} écoulé : le temps simulé suit le temps réel. Sans ce réglage, la période vaut 0 : le moteur fait un pas par tic, au plus vite, et le temps simulé file.",
        "<code>start()</code> rend la main aussitôt ; le fil du moteur fait le reste. Rien n'est livré avant <code>app.exec()</code>, qui lance la boucle d'événements. Ici, une {minuterie} arrête l'application après deux secondes. Le moteur s'arrête alors de lui-même, à la fin de l'application.",
        "Dès ce point, deux travaux avancent en parallèle. L'interface se développe contre ce squelette, pendant que la simulation se complète sous ses tests.",
      ],
      code: [
        "Le programme, avec sa fonction <code>main()</code> :",
        { file: "main.py", code: `+import sys

+from PySide6.QtCore import QCoreApplication, QTimer, Slot

+from edustem.pyside6.simulation.core import QSimulationEngine, Snapshot, periodForRate

+from my_simulation import MySimulation, MyState


+@Slot(Snapshot)
+def print_snapshot(snapshot: Snapshot[MyState]) -> None:   # fil de l'interface : reçoit chaque instantané
+    print(f"t = {snapshot.time:.3f} s, pas {snapshot.step_count}, état {snapshot.state.values}")


+def main() -> int:
+    app = QCoreApplication(sys.argv)             # d'abord : sans elle, le moteur ne tourne pas
+    engine = QSimulationEngine(MySimulation())   # démarre le fil du moteur, demande l'état initial
+    engine.snapshotReady.connect(print_snapshot)  # chaque instantané livré va à print_snapshot()
+    engine.setTickPeriod(periodForRate(60))      # un tic de 17 ms ; sinon, un pas par tic au plus vite
+    engine.start()                               # rend la main ; le fil du moteur fait le reste
+    QTimer.singleShot(2000, app.quit)            # deux secondes, puis la fin ; le moteur s'arrête avec elle
+    return app.exec()                            # rien n'est livré avant cette ligne


+if __name__ == "__main__":
+    sys.exit(main())` },
      ],
      uml: null,
      figure: {},
      fresh: "le moteur, qui appelle la simulation dans son fil, et la console ; la cible devient un cadre plein : le minimum tourne",
      check: [
        "La console affiche <code>t = 0.000 s, pas 0, état [0.63696169 0.26978671 0.04097352]</code>, puis une ligne par livraison. Le temps simulé suit le temps réel : le plus souvent deux pas par ligne, parfois un, avec un tic de 17 ms et des pas de 10 ms.",
        "Environ 58 lignes par seconde. Après deux secondes, le programme se termine avec le code 0.",
      ],
      otherwise: [
        ["la console reste muette", "<code>app.exec()</code> absent"],
        ["l'état initial seul, ou rien", "l'application créée après le moteur"],
        ["le temps simulé file, bien plus vite que le temps réel", "<code>setTickPeriod()</code> absent : la période 0"],
        ["le programme ne se termine pas", "un <code>step()</code> qui ne rend pas la main"],
      ],
      next: "Une fenêtre, et le premier visuel fourni : le panneau de commande.",
      links: [["c", 24, "same"], ["c", 25], ["c", 11]],
    },
    {
      title: "La fenêtre et le panneau",
      short: "Le panneau",
      objective: "Ajouter une fenêtre et le premier visuel, le panneau de commande fourni. Une fenêtre reprend le moteur, la console et le tic ; <code>main()</code> ne garde que l'application et la fenêtre. La simulation ne change pas.",
      def: null,
      text: [
        "<b>Ce qui change.</b> <code>QApplication</code> remplace <code>QCoreApplication</code> : il y a maintenant des widgets. La construction du moteur et le branchement de la console passent dans une petite classe, <code>QMyWindow</code>, qui grandira à chaque étape. <code>window.show()</code> remplace <code>start()</code> et la minuterie d'arrêt : le panneau démarre le moteur, la fermeture de la fenêtre l'arrête.",
        "<b>Ce qui ne change pas.</b> La simulation, la fonction de la console, devenue une méthode, et le réglage du tic.",
        "La fenêtre possède le moteur : elle est son parent, et le détruit avec elle. Le panneau, <code>QSimulationControlPanel(engine)</code>, se branche lui-même aux signaux du moteur. Il offre Start, qui devient Pause en marche, Step et Reset, et le réglage de la vitesse (Speed). Il affiche le temps simulé (Simulated time), le nombre de pas (Steps), la vitesse effective (Effective speed) et la charge des deux fils (Load).",
        "Un <code>QHBoxLayout</code> range la fenêtre. Sa colonne de droite, un <code>QVBoxLayout</code>, reçoit le panneau ; les réglages de l'étape 6 s'y ajouteront.",
        "Le panneau se règle aussi par programmation. <code>setDetail()</code> choisit un niveau de détail, qui fixe à la fois ce qu'il montre et les réglages qu'il offre : la vitesse seule en Minimal et en Partial, le niveau par défaut ; la vitesse et les périodes du tic et de livraison en Extended. <code>setVisibleBlocks()</code> et <code>setVisibleSettings()</code> retouchent ensuite ce choix ; <code>detail()</code> rend alors <code>None</code> si le choix ne correspond plus à aucun niveau. <code>setOrientation()</code> choisit sa disposition. Le flux de livraison ne se règle jamais depuis le panneau.",
      ],
      code: [
        "La fenêtre, dans son propre module. Les lignes reprises de <code>main.py</code> gardent leur forme ; <code>self.</code> les rattache à la fenêtre :",
        { file: "q_my_window.py", from: ["main.py"], code: `+from PySide6.QtCore import Slot
+from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from edustem.pyside6.simulation.core import QSimulationEngine, Snapshot, periodForRate
+from edustem.pyside6.simulation.widgets import QSimulationControlPanel

from my_simulation import MySimulation, MyState


+class QMyWindow(QWidget):                        # la fenêtre possède le moteur ; elle grandit à chaque étape
+    def __init__(self) -> None:
+        super().__init__()
        {+self.+}engine = QSimulationEngine(MySimulation(){+, self+})       # enfant de la fenêtre : détruit avec elle
+        self.panel = QSimulationControlPanel(self.engine, self)   # fourni : il se branche lui-même au moteur
+        layout = QHBoxLayout(self)
+        self.column = QVBoxLayout()               # la colonne de droite : le panneau, puis les réglages
+        self.column.addWidget(self.panel)
+        layout.addLayout(self.column)
        {+self.+}engine.snapshotReady.connect({+self.printSnapshot+})    # la console reste
        {+self.+}engine.setTickPeriod(periodForRate(60))          # un tic de 17 ms

    @Slot(Snapshot)
+    def printSnapshot(self, snapshot: Snapshot[MyState]) -> None:   # fil de l'interface : reçoit chaque instantané
        print(f"t = {snapshot.time:.3f} s, pas {snapshot.step_count}, état {snapshot.state.values}")` },
        "Le nouveau <code>main()</code>. Le reste de l'ancien est passé dans <code>QMyWindow</code> ; <code>QTimer</code> et <code>start()</code> disparaissent :",
        { file: "main.py", code: `import sys

+from PySide6.QtWidgets import QApplication

+from q_my_window import QMyWindow


def main() -> int:
    app = {+QApplication+}(sys.argv)                     # des widgets : QApplication remplace QCoreApplication
+    window = QMyWindow()                         # construit le moteur, le panneau et la console
+    window.show()                                # à la place de start() : le panneau démarre, la fermeture arrête
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())` },
      ],
      uml: null,
      figure: {},
      fresh: "le cadre de la fenêtre, <code>QMyWindow</code>, autour des pièces de l'interface, et le panneau : ses commandes vers le moteur, <code>snapshotReady</code> du moteur vers lui",
      check: [
        "La fenêtre s'ouvre, le moteur à l'arrêt : le bandeau du panneau dit Stopped. Start le lance, et la console imprime toujours. Pause l'arrête ; Step avance d'un pas ; Reset revient au pas 0, à <code>t = 0.000 s</code>.",
        "Fermer la fenêtre termine le programme, et le moteur s'arrête avec lui.",
      ],
      otherwise: [
        ["le panneau reste grisé, sans commande", "le moteur n'a pas été passé à son constructeur"],
        ["<code>AttributeError: … has no attribute 'runStateChanged'</code>", "la fenêtre passée à la place du moteur : <code>QSimulationControlPanel(self.engine, self)</code>"],
        ["en marche, la vitesse effective (Effective speed) reste sous la vitesse réglée (Speed)", "<code>step()</code> trop lent : le vectoriser"],
      ],
      next: "Dessiner l'état.",
      links: [["c", 16], ["c", 17], ["c", 27, "same"], ["uml", "panel"]],
      more: { text: [16] },
    },
    {
      title: "La vue",
      short: "La vue",
      objective: "Dessiner l'état : une classe de quelques lignes, branchée au moteur et au panneau.",
      def: null,
      text: [
        "<code>QMyView</code> dérive de <code>QSimulationView[MyState]</code>, la base fournie des vues. Le type de l'état figé passe aussi à son constructeur, <code>MyState</code> : un paramètre de type n'existe pas à l'exécution, et la base ne garde que les instantanés de ce type.",
        "<code>paintState(painter, state)</code> est la seule méthode à écrire. Le peintre arrive ouvert, et se ferme après l'appel. <code>showSnapshot()</code> et <code>paintEvent()</code> sont fournis. Le premier garde l'instantané et demande un dessin ; le second ouvre le peintre et appelle <code>paintState()</code>. <code>paintEvent()</code> ne se redéfinit pas.",
        "Le dessin du squelette est générique : une barre par grandeur, d'autant plus haute que sa valeur est grande. Les barres montent pas à pas, puis retombent quand leur grandeur revient à 0.",
        "Le branchement tient en deux lignes. <code>snapshotReady</code> va à <code>showSnapshot()</code> de la vue. <code>panel.setView(view)</code> relie le signal <code>framePainted</code> de la vue au panneau, qui compte ainsi chaque dessin.",
        "Ce qui se déduit de l'état se calcule ici, dans le fil de l'interface, à partir de l'état reçu. La console part : la vue la remplace.",
      ],
      code: [
        "La vue, dans son propre module :",
        { file: "q_my_view.py", code: `+from typing import override

+from PySide6.QtCore import QRectF
+from PySide6.QtGui import QPainter
+from PySide6.QtWidgets import QWidget

+from edustem.pyside6.simulation.widgets import QSimulationView

+from my_simulation import MyState


+class QMyView(QSimulationView[MyState]):         # dessine un MyState ; le reste est fourni
+    def __init__(self, parent: QWidget | None = None) -> None:
+        super().__init__(MyState, parent)         # le type de l'état figé, aussi à l'exécution

+    @override
+    def paintState(self, painter: QPainter, state: MyState) -> None:   # fil de l'interface ; le peintre est ouvert
+        width = self.width() / len(state.values)  # une barre par grandeur
+        for i, value in enumerate(state.values):  # quelques grandeurs : une boucle suffit
+            size = self.height() * value          # proportionnelle à value, dans [0, 1[
+            painter.fillRect(QRectF(i * width + 2, self.height() - size, width - 4, size), self.palette().text())` },
        "Dans la fenêtre, la vue s'ajoute à gauche et se branche. La ligne <code>connect(self.printSnapshot)</code> et la méthode <code>printSnapshot()</code> partent :",
        { file: "q_my_window.py", code: `from my_simulation import MySimulation, MyState
+from q_my_view import QMyView


class QMyWindow(QWidget):                        # la fenêtre possède le moteur ; elle grandit à chaque étape
    def __init__(self) -> None:
        super().__init__()
        self.engine = QSimulationEngine(MySimulation(), self)   # enfant de la fenêtre : détruit avec elle
        self.panel = QSimulationControlPanel(self.engine, self)   # fourni : il se branche lui-même au moteur
+        self.view = QMyView(self)                 # le dessin de l'état
        layout = QHBoxLayout(self)
+        layout.addWidget(self.view, 1)            # à gauche, toute la place libre
        self.column = QVBoxLayout()               # la colonne de droite : le panneau, puis les réglages
        self.column.addWidget(self.panel)
        layout.addLayout(self.column)
        self.engine.setTickPeriod(periodForRate(60))      # un tic de 17 ms
+        self.engine.snapshotReady.connect(self.view.showSnapshot)   # fourni : garde l'instantané, demande un dessin
+        self.panel.setView(self.view)             # le panneau compte les images que la vue dessine` },
      ],
      uml: {
        excerpt: "a5",
        lead: "La vue en diagramme. <code>QMyView</code> hérite de la base <code>QSimulationView</code>, avec la liaison <code>S = MyState</code>. La base reçoit les <code>Snapshot</code> par <code>showSnapshot()</code> ; <code>paintState()</code>, abstraite dans la base, s'écrit dans <code>QMyView</code>. Le panneau connaît la vue, par <code>setView()</code>.",
      },
      figure: {},
      fresh: "la vue, <code>QMyView</code> : <code>snapshotReady</code> vers elle, <code>framePainted</code> vers le panneau ; la console part",
      check: [
        "En marche, trois barres montent pas à pas, puis retombent une à une quand leur grandeur revient à 0. Pause les fige ; Reset les ramène à l'état initial.",
      ],
      otherwise: [
        ["la partie gauche de la fenêtre reste vide", "le <code>connect</code> vers <code>showSnapshot()</code> oublié"],
        ["<code>TypeError</code> à la construction de la vue", "<code>paintState()</code> absente ou mal nommée : la base l'exige ; <code>@override</code> le signale avant l'exécution"],
      ],
      next: "Régler la simulation depuis l'interface.",
      links: [["c", 23, "same"], ["c", 25], ["c", 9], ["uml", "panel"]],
    },
    {
      title: "Régler et modifier",
      short: "Les réglages",
      objective: "Changer un paramètre en marche, et recréer l'état, sans jamais appeler la simulation depuis l'interface.",
      def: "Un <b>paramètre</b> est une grandeur de la règle d'évolution qui ne change pas d'un pas à l'autre : il n'est pas dans l'état. Un <b>réglage</b> est une méthode <code>set_…()</code> de la simulation qui change un paramètre. Elle valide la valeur, puis l'applique ; son effet survit à <code>reset()</code>.",
      text: [
        "Le squelette reçoit un paramètre, la vitesse d'avance : chaque pas ajoute le produit du paramètre et de [[Δt]] à chaque grandeur. <code>set_parameter()</code> le change. Un second réglage, <code>set_size()</code>, change le nombre de grandeurs. Il recrée l'état : <code>reset()</code> doit suivre.",
        "L'interface ne change la simulation que par <code>modify()</code>. <code>engine.modify(fonction)</code> fait exécuter <code>fonction(simulation)</code> par le fil du moteur, entre deux tics. La fonction capture des valeurs, jamais un widget : elle s'exécute dans un autre fil.",
        "Un réglage qui recrée l'état demande <code>modify(fonction, reset=True)</code>. Le moteur réinitialise la simulation dans le même traitement, sans pas entre les deux, et ne publie qu'une fois. En marche, il s'arrête, comme pour <code>reset()</code>.",
        "Deux gardes protègent la valeur. Dans l'interface, <code>setRange()</code> du contrôle n'offre jamais une valeur refusée : le moteur ne passe pas en Erreur. Dans la simulation, la validation de <code>set_…()</code> la protège de tout appelant ; elle se teste à l'étape 9.",
        "Le moteur connaît la classe de sa simulation : construit avec une <code>MySimulation</code>, il est un <code>QSimulationEngine[MySimulation]</code>. Un vérificateur de types contrôle donc que la fonction reçoit une <code>MySimulation</code>, et que <code>set_parameter()</code> existe.",
        "Le piège : une fonction qui lit une variable qui changera avant son exécution. Le remède : une valeur propre à chaque appel, comme le paramètre <code>value</code> du slot.",
      ],
      code: [
        "Dans la simulation, le paramètre et les deux réglages :",
        { file: "my_simulation.py", code: `    def __init__(self, dt: float = 0.01, size: int = 3, seed: int = 0) -> None:
        self.__dt = dt                           # le pas de temps, en s
+        self.__parameter = 1.0                   # un paramètre : la vitesse d'avance ; changé par set_parameter()
        ...

    @override
    def step(self) -> None:                      # fil du moteur : un pas, s ← f(s, Δt), tout numpy
        self.__values = np.mod(self.__values + {+self.__parameter * +}self.__dt, 1.0)   # avance, reste dans [0, 1[

+    def set_parameter(self, value: float) -> None:   # un réglage : valide, puis applique ; survit à reset()
+        if not value > 0.0:                      # refuse aussi NaN
+            raise ValueError(f"parameter must be positive, got {value!r}")
+        self.__parameter = value

+    def set_size(self, size: int) -> None:       # un réglage qui recrée l'état : reset() doit suivre
+        if size < 1:
+            raise ValueError(f"size must be at least 1, got {size!r}")
+        self.__size = size` },
        "Dans la fenêtre, deux contrôles sous le panneau, et leurs slots. Leur valeur de départ est posée avant le <code>connect</code> : elle n'envoie rien au moteur. Un <code>QFormLayout</code> met un libellé devant chacun.",
        { file: "q_my_window.py", code: `from PySide6.QtWidgets import {+QDoubleSpinBox, QFormLayout, +}QHBoxLayout, {+QSpinBox, +}QVBoxLayout, QWidget

        self.column.addWidget(self.panel)
+        self.parameterSpin = QDoubleSpinBox(self)
+        self.parameterSpin.setRange(0.1, 10.0)    # la garde de l'interface : jamais une valeur refusée
+        self.parameterSpin.setValue(1.0)
+        self.parameterSpin.valueChanged.connect(self.applyParameter)
+        self.sizeSpin = QSpinBox(self)
+        self.sizeSpin.setRange(1, 20)
+        self.sizeSpin.setValue(3)
+        self.sizeSpin.valueChanged.connect(self.applySize)
+        self.settings = QFormLayout()             # un libellé devant chaque contrôle
+        self.settings.addRow("Parameter", self.parameterSpin)
+        self.settings.addRow("Size", self.sizeSpin)
+        self.column.addLayout(self.settings)

+    @Slot(float)
+    def applyParameter(self, value: float) -> None:   # fil de l'interface : capture la valeur, jamais le widget
+        self.engine.modify(lambda simulation: simulation.set_parameter(value))   # exécutée dans le fil du moteur

+    @Slot(int)
+    def applySize(self, size: int) -> None:       # fil de l'interface
+        self.engine.modify(lambda simulation: simulation.set_size(size), reset=True)   # reset() suit, sans pas entre les deux` },
      ],
      uml: null,
      figure: {},
      fresh: "les réglages : <code>modify()</code> vers le moteur, qui l'exécute sur la simulation",
      check: [
        "En marche, le paramètre passé de 1 à 5 rend les barres cinq fois plus rapides : chaque pas ajoute 0.05 au lieu de 0.01.",
        "Le nombre de grandeurs passé à 6 : six barres paraissent, et le moteur s'arrête au pas 0, à <code>t = 0.000 s</code>.",
      ],
      otherwise: [
        ["le bandeau du panneau passe à Error", "une valeur refusée par <code>set_…()</code> : resserrer <code>setRange()</code>"],
        ["le nombre de barres ne change qu'au prochain Reset", "<code>reset=True</code> oublié"],
      ],
      next: "Une courbe, en plus du dessin.",
      links: [["c", 26, "same"], ["c", 28]],
    },
    {
      title: "Un graphique (facultatif)",
      short: "Le graphique",
      objective: "Tracer une grandeur contre le temps simulé, dans un widget de graphique, sans toucher au reste.",
      def: "Une <b>vue d'une autre nature</b> est un widget qui ne dérive pas de <code>QSimulationView</code> : un graphique, ou une <code>QGraphicsView</code>. Elle se branche à la main, par un slot sur <code>snapshotReady</code>. Pour que le panneau compte ses dessins, elle envoie leur durée à <code>countFrame()</code>. Le squelette s'en passe : le panneau ne compte que les images de <code>QMyView</code>.",
      text: [
        "Le slot lit <code>snapshot.time</code> et la première grandeur de <code>snapshot.state</code>. Il les ajoute à deux tableaux, puis met la courbe à jour.",
        "Deux précautions. La série croît sans fin : un tampon borné, <code>MaxPoints</code>, n'en garde que les derniers points. La courbe se redessine au rythme de la livraison, toutes les 16 ms par défaut, jamais à chaque pas.",
        "La série repart à chaque réinitialisation : après Reset, ou après <code>modify(…, reset=True)</code>. Le moteur l'annonce par le signal <code>simulationReset</code>, juste avant de livrer le premier instantané qui la suit ; aucun instantané d'avant ne vient ensuite. Seule exception : si la publication qui suit la réinitialisation lève une exception, le moteur passe en Erreur. Un instantané d'avant, resté dans la case, peut alors arriver sans le signal. Un second slot, <code>clearPlot()</code>, y vide les deux tableaux. Sans lui, la courbe relierait la fin de l'ancienne série au début de la nouvelle, comme si le temps avait sauté en arrière.",
        "Le signal est plus sûr qu'un test sur l'instantané. Un test sur le temps manquerait une réinitialisation au temps 0, qui ne fait rien reculer. Un test sur <code>step_count == 0</code> en manquerait une autre. Entre deux livraisons, le moteur ne garde que le dernier instantané publié : un état plus récent peut donc remplacer l'état initial avant d'être livré. L'instantané livré n'est alors pas au pas 0, mais le signal part quand même.",
        "La bibliothèque de graphiques est au choix. L'exemple prend PyQtGraph, en trois appels : <code>pg.PlotWidget()</code> crée le graphique, <code>plot()</code> y ajoute une courbe vide, <code>setData()</code> lui donne ses points.",
      ],
      code: [
        "Dans la fenêtre, le graphique sous les contrôles, et son slot :",
        { file: "q_my_window.py", code: `+from typing import Final

+import numpy as np
+import pyqtgraph as pg                           # une bibliothèque de graphiques, parmi d'autres
from PySide6.QtCore import Slot


class QMyWindow(QWidget):                        # la fenêtre possède le moteur ; elle grandit à chaque étape
+    MaxPoints: Final[int] = 2000                 # la série croît sans fin : un tampon borné

    def __init__(self) -> None:
        ...
        self.column.addLayout(self.settings)
+        self.plot = pg.PlotWidget(self)           # une vue d'une autre nature : branchée à la main
+        self.curve = self.plot.plot()             # la courbe, vide au départ
+        self.times = np.empty(0)                  # le temps simulé de chaque point
+        self.firstValues = np.empty(0)            # la première grandeur, contre le temps simulé
+        self.column.addWidget(self.plot, 1)
        ...
+        self.engine.snapshotReady.connect(self.plotSnapshot)   # au rythme de la livraison, 16 ms par défaut
+        self.engine.simulationReset.connect(self.clearPlot)    # Reset, ou modify(..., reset=True) : la série repart

+    @Slot()
+    def clearPlot(self) -> None:                  # juste avant l'instantané qui suit la réinitialisation
+        self.times = np.empty(0)
+        self.firstValues = np.empty(0)

+    @Slot(Snapshot)
+    def plotSnapshot(self, snapshot: Snapshot[MyState]) -> None:   # fil de l'interface
+        self.times = np.append(self.times, snapshot.time)[-self.MaxPoints:]
+        self.firstValues = np.append(self.firstValues, snapshot.state.values[0])[-self.MaxPoints:]
+        self.curve.setData(self.times, self.firstValues)` },
      ],
      uml: null,
      figure: {},
      fresh: "le graphique, branché à la main sur <code>snapshotReady</code> et <code>simulationReset</code>",
      check: [
        "En marche, une courbe en dents de scie se trace : la première grandeur monte, puis retombe à 0. Pause la fige ; Reset la vide, et elle repart du pas 0.",
      ],
      otherwise: [
        ["l'application ralentit à mesure que la courbe s'allonge", "le tampon n'est pas borné"],
        ["après Reset, un trait relie la fin de l'ancienne courbe au début de la nouvelle", "<code>simulationReset</code> n'est pas branché à <code>clearPlot()</code>"],
      ],
      next: "Les erreurs, l'arrêt et le débogage.",
      links: [["c", 21], ["c", 14]],
    },
    {
      title: "Les erreurs, l'arrêt et le débogage",
      short: "Erreurs et arrêt",
      objective: "Provoquer une exception et la lire ; rendre l'arrêt explicite ; savoir déboguer.",
      def: null,
      text: [
        "<b>Les erreurs.</b> Toute {exception} levée par la simulation, dans <code>step()</code> ou dans une fonction de <code>modify()</code>, fait passer le moteur à l'état de marche Erreur, <code>RunState.Error</code>. Le signal <code>errorOccurred</code> porte la trace, qui commence par le code de l'application : la ligne fautive de <code>step()</code>, ou la fonction passée à <code>modify()</code>. <code>errorMessage()</code> la garde.",
        "Le panneau en montre la dernière ligne sous son bandeau, et toute la trace en infobulle. Réglé par <code>setDetail(QSimulationControlPanel.Detail.Extended)</code>, il affiche aussi la trace complète.",
        "En Erreur, le moteur ignore les commandes, <code>modify()</code> compris. Seul <code>reset()</code> en sort : l'état revient au départ, le moteur reste arrêté, et Start le relance.",
        "Pour voir cette chaîne une fois, une ligne temporaire lève une exception au début de <code>step()</code>. Elle se retire après l'essai.",
        "<b>L'arrêt.</b> Il est déjà automatique : le moteur s'arrête à la fin de l'application, par le signal <code>aboutToQuit</code>. <code>shutdown()</code>, appelé dans le <code>closeEvent()</code> de la fenêtre, le rend explicite. L'appel est bloquant : il attend la fin du tic en cours, puis celle du fil du moteur. Le seul piège : un <code>step()</code> qui ne rend jamais la main bloque la fermeture.",
        "<b>Le débogage.</b> <code>threaded=False</code>, à la construction, garde la simulation dans le fil de l'interface. Le comportement est le même, et un débogueur y pose ses points d'arrêt. Mais un pas long y gèle l'interface : ce mode sert au débogage seulement. Il se choisit à la construction, et ne change plus.",
      ],
      code: [
        "Dans la simulation, la ligne temporaire :",
        { file: "my_simulation.py", code: `    @override
    def step(self) -> None:                      # fil du moteur : un pas, s ← f(s, Δt), tout numpy
+        raise RuntimeError("checking the error path")   # temporaire : à retirer après l'essai
        self.__values = np.mod(self.__values + self.__parameter * self.__dt, 1.0)   # avance, reste dans [0, 1[` },
        "Dans la fenêtre, la trace complète et l'arrêt explicite :",
        { file: "q_my_window.py", code: `from typing import Final{+, override+}

from PySide6.QtCore import Slot
+from PySide6.QtGui import QCloseEvent

        self.panel = QSimulationControlPanel(self.engine, self)   # fourni : il se branche lui-même au moteur
+        self.panel.setDetail(QSimulationControlPanel.Detail.Extended)   # la trace complète d'une erreur, dans le panneau

+    @override
+    def closeEvent(self, event: QCloseEvent) -> None:   # à la fermeture de la fenêtre
+        self.engine.shutdown()                    # bloquant : attend la fin du fil du moteur
+        super().closeEvent(event)                 # puis la fermeture ordinaire du widget` },
        "Au débogage seulement, la construction du moteur, dans <code>QMyWindow</code> :",
        { file: "q_my_window.py", code: `        self.engine = QSimulationEngine(MySimulation(), self{+, threaded=False+})   # au débogage : tout dans le fil de l'interface` },
      ],
      uml: {
        excerpt: "a8",
        lead: "L'erreur et l'arrêt en diagramme. Le moteur émet <code>errorOccurred</code> ; <code>reset()</code> sort de l'erreur, <code>shutdown()</code> arrête son fil. Le panneau connaît le moteur et la vue. <code>QMyWindow</code> possède le moteur et la vue, et arrête le moteur dans <code>closeEvent()</code>.",
      },
      figure: {},
      fresh: "aucune pièce : l'erreur, l'arrêt et le débogage passent par les pièces déjà là ; seule paraît la flèche <code>shutdown()</code>, de la fenêtre vers le moteur",
      check: [
        "Avec la ligne temporaire, Start mène aussitôt le bandeau à Error, et la fenêtre reste ouverte. Sous le bandeau, la dernière ligne de la trace : <code>RuntimeError: checking the error path</code> ; avec <code>Detail.Extended</code>, toute la trace.",
        "Reset revient à l'état initial, moteur arrêté. Start relance, et l'erreur revient tant que la ligne reste. Sans elle, tout repart.",
        "Fermer la fenêtre arrête le fil du moteur : <code>engine.isShutDown()</code> devient vrai.",
      ],
      otherwise: [["la fermeture attend sans fin, avec un avertissement chaque seconde", "un <code>step()</code> qui ne rend pas la main"]],
      next: "Vérifier le modèle : le test fondamental n'en vérifie que la forme.",
      links: [["c", 27, "same"], ["c", 17], ["uml", "engine"]],
    },
    {
      title: "Vérifier le modèle",
      short: "Les tests",
      objective: "Écrire les tests qui disent si le modèle est juste : le test fondamental ne vérifie que la forme.",
      def: null,
      text: [
        "La question 7 de la fiche disait comment savoir que le résultat est juste. Ses réponses deviennent des tests, sans Qt, à côté du test fondamental.",
        table(["Test", "Ce qu'il vérifie", "Ce qu'il attrape"], [
          ["un cas connu, sans hasard", "après un pas de [[Δt]] = 0.25 s, chaque grandeur a avancé de 0.25", "une règle mal écrite"],
          ["un invariant", "après cent pas, toutes les grandeurs restent dans [[[0, 1[]]", "une borne franchie"],
          ["la trajectoire rejouée", "dix pas, <code>reset()</code>, dix pas : les mêmes états", "un tirage hors de la {graine}"],
          ["une valeur refusée", "<code>set_parameter(-1.0)</code> lève <code>ValueError</code>", "une garde absente"],
        ]),
        "Un cas connu se compare à une valeur calculée à la main ; un invariant, à une borne ou à une grandeur conservée. La règle du squelette est exacte. Un vrai modèle approche la solution exacte : il se compare avec une tolérance, comme le fait <code>assert_allclose()</code>.",
        "Un test avec le moteur existe aussi : il attend une condition, jamais un délai fixe. Le guide interactif du moteur le montre.",
      ],
      code: [
        "Dans les tests, une fonction d'aide et quatre tests neufs :",
        { file: "test_my_simulation.py", code: `import unittest

+import numpy as np

from edustem.pyside6.simulation.core import check_simulation

from my_simulation import MySimulation


+def trajectory(simulation: MySimulation, steps: int = 10) -> list[np.ndarray]:   # les états des pas suivants
+    states = []
+    for _ in range(steps):
+        simulation.step()
+        states.append(simulation.frozen_state().values)
+    return states


class MySimulationTests(unittest.TestCase):
    def test_follows_the_contract(self) -> None:           # le test fondamental
        self.assertEqual(check_simulation(MySimulation()), [])

+    def test_each_step_advances_by_dt(self) -> None:      # un cas connu, sans hasard
+        simulation = MySimulation(dt=0.25)
+        before = simulation.frozen_state().values
+        simulation.step()
+        np.testing.assert_allclose(np.mod(simulation.frozen_state().values - before, 1.0), 0.25)

+    def test_values_stay_in_the_unit_interval(self) -> None:   # un invariant
+        simulation = MySimulation()
+        for _ in range(100):
+            simulation.step()
+        values = simulation.frozen_state().values
+        self.assertTrue(((values >= 0.0) & (values < 1.0)).all())

+    def test_reset_replays_the_trajectory(self) -> None:  # la graine
+        simulation = MySimulation()
+        first = trajectory(simulation)
+        simulation.reset()
+        np.testing.assert_array_equal(trajectory(simulation), first)

+    def test_refuses_a_bad_parameter(self) -> None:       # une valeur refusée
+        with self.assertRaises(ValueError):
+            MySimulation().set_parameter(-1.0)` },
      ],
      uml: null,
      figure: {},
      fresh: "les tests du modèle, à côté de <code>check_simulation()</code>, contre la simulation",
      check: ["<code>python -m unittest test_my_simulation</code> : cinq tests, <code>OK</code>."],
      otherwise: [["la trajectoire rejouée diffère", "un tirage hors du générateur recréé par <code>reset()</code>"]],
      next: "Les réglages de départ, et la liste de contrôle.",
      links: [["c", 3], ["c", 23, "same"]],
    },
    {
      title: "Les réglages de départ et la liste de contrôle",
      short: "La liste",
      objective: "Choisir ses réglages de départ par le symptôme, puis vérifier la liste de contrôle.",
      def: null,
      text: [
        "Les défauts du moteur conviennent au départ. Seul le tic se règle, en temps réel, par <code>setTickPeriod(periodForRate(f))</code>. La livraison garde sa période de 16 ms, un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms), et son flux tiré : l'interface demande, le moteur copie.",
        "Un autre réglage ne se choisit que devant un symptôme.",
        table(["Symptôme", "Réglage"], [
          ["le mouvement saccade", "un tic plus court : <code>engine.setTickPeriod(periodForRate(120))</code>"],
          ["la simulation va trop vite, ou trop lentement, pour l'œil", "la vitesse, en secondes simulées par seconde réelle : <code>engine.setSpeed(0.5)</code>"],
          ["il faut voir chaque pas, aucun sauté", "le flux synchrone, au prix de la vitesse : <code>engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.Lockstep)</code>"],
          ["le moteur doit copier l'état à chaque tic, sans attendre de demande", "le flux poussé : <code>engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.Latest)</code>"],
          ["un autre rythme de livraison", "<code>engine.setDeliveryPeriod(33)</code>, environ trente livraisons par seconde"],
          ["le bandeau du panneau dit Lagging", "<code>step()</code> trop lent, ou [[Δt]] trop petit pour la vitesse : vectoriser, ou agrandir [[Δt]]"],
        ]),
        "Une phrase par flux. Tiré, le défaut : le moteur copie l'état pour répondre à une demande de l'interface. Poussé : le moteur copie l'état après chaque tic qui a fait au moins un pas. Synchrone : un pas par tic, puis le moteur attend l'accusé de l'interface.",
        "La liste de contrôle, avant de confier la simulation à quelqu'un d'autre.",
        table(["Pièce", "Ce qu'elle doit faire", "Étape"], [
          ["la fiche", "sept réponses écrites, dont les simplifications et la façon de juger le résultat", "1"],
          ["<code>MyState</code>", "figée ; ses tableaux passés par <code>frozen_copy()</code> ; aucune grandeur qui se déduit d'une autre", "2"],
          ["<code>MySimulation</code>", "aucun code Qt ; <code>dt</code> changé par <code>modify()</code> seulement ; <code>step()</code> rend toujours la main ; le générateur recréé dans <code>reset()</code>", "2"],
          ["le test fondamental", "<code>check_simulation()</code> rend <code>[]</code>", "2"],
          ["<code>main()</code>", "l'application créée avant le moteur ; <code>app.exec()</code> à la fin", "3, 4"],
          ["<code>QMyWindow</code>", "possède le moteur ; l'arrête dans <code>closeEvent()</code>", "4, 8"],
          ["<code>QMyView</code>", "<code>paintState()</code> seule ; ce qui se déduit de l'état se calcule ici", "5"],
          ["les réglages", "par <code>modify()</code> seulement ; <code>reset=True</code> quand l'état est recréé ; <code>setRange()</code> sur chaque contrôle", "6"],
          ["les erreurs", "la ligne temporaire retirée", "8"],
          ["les tests du modèle", "un cas connu, un invariant, la trajectoire rejouée, une valeur refusée", "9"],
        ]),
      ],
      code: [
        "Le seul réglage déjà écrit :",
        { file: "q_my_window.py", code: `        self.engine.setTickPeriod(periodForRate(60))      # le tic en temps réel ; la livraison et le flux gardent leurs réglages par défaut` },
      ],
      uml: null,
      figure: {},
      fresh: "aucun : tout est là",
      check: ["Chaque ligne de la liste est vérifiée. La simulation est prête à être reprise par quelqu'un d'autre."],
      otherwise: [["une ligne de la liste ne tient pas", "revenir à l'étape qu'elle nomme"]],
      next: "La méthode s'arrête ici. Le guide interactif du moteur prend le relais : on y écrit une simulation, et on la branche.",
      links: [["c", 18], ["c", 19], ["c", 20], ["c", 21], ["c", 22], ["b", 16], ["uml", "engine"]],
    },
  ];

  // The address of the part: #approche-detaillee (its first step) or #approche-detaillee-etape-n;
  // null for any other. #approche is the light method's (method.js, plan_allegement, §1.2).
  function parseHash(hash) {
    const match = /^#approche-detaillee(?:-etape-(\d+))?$/.exec(hash || "");
    if (!match) return null;
    if (match[1] === undefined) return 0;
    const n = Number(match[1]);
    return n >= 1 && n <= Steps.length ? n - 1 : null;
  }

  // ====== The rendering, pure ======

  const RouteNames = { c: "Parcours par couches", b: "Parcours par problèmes" };
  const UmlTargets = {
    integrator: "Ce que l'intégrateur écrit et manipule",
    contract: "Le contrat et l'instantané",
    engine: "Le moteur",
    panel: "Le panneau et la vue",
  };
  // The routes and the reference, read by the links: { c: [titles], b: [titles] } and the titles of
  // the sections of the reference.
  function routeTitles(helpers) {
    const routes = helpers.Routes || {};
    return { c: (routes.c && routes.c.Steps || []).map((s) => s.title), b: (routes.b && routes.b.Steps || []).map((s) => s.title) };
  }

  // A link of a step: a step of a route (the handler of explainer.js opens it), or a section of the
  // reference in UML.
  function linkHtml([kind, target, same], titles) {
    if (kind === "uml") {
      return `<button type="button" class="link" data-uml="${target}">La référence UML : ${UmlTargets[target] || target} →</button>`;
    }
    const title = (titles[kind] || [])[target - 1] || "";
    const name = same ? `La même pièce, pour l'exemple de la page : ${RouteNames[kind].toLowerCase()}` : RouteNames[kind];
    return `<button type="button" class="link" data-route="${kind}" data-step="${target - 1}">${name}, étape ${target}, « ${title} » →</button>`;
  }

  // A snippet: the name of its module above it, when it has one.
  function snippetHtml(part, helpers) {
    const file = part.file ? `<p class="code-file"><code>${part.file}</code></p>` : "";
    return `${file}<pre class="code">${helpers.codeHtml(part.code)}</pre>`;
  }

  // The figure: the overview of the step (ApproachFigures.overviewSvg), and under it, at step 2, the
  // figure of the test. Without ApproachFigures, an empty frame.
  function figureInner(step, i, helpers) {
    const figures = helpers.Figures;
    if (!figures || typeof figures.overviewSvg !== "function") return "";
    const svgOf = (out) => (typeof out === "string" ? out : out && out.svg) || "";
    const narrow = Boolean(helpers.narrow);
    let html = `<div class="approach-overview">${svgOf(figures.overviewSvg(i, { narrow }))}</div>`;
    if (step.figure && step.figure.also === "check" && typeof figures.checkSvg === "function") {
      html += `<p class="approach-fig-title">Le parcours de <code>check_simulation()</code></p><div class="approach-check">${svgOf(figures.checkSvg({ narrow }))}</div>`;
    }
    return html;
  }

  // The rows of a step, its figure, then its two closing rows: pure, testable under node. `helpers`
  // gives markup, codeHtml, marksHtml (explainer.js), and optionally Complements, Routes, Uml (the
  // reference, uml.js), Figures (approach_figures.js) and narrow.
  function stepHtml(step, i, helpers) {
    const { markup } = helpers;
    const paragraphs = (list) => list.map((p) => (p.startsWith("<div") ? markup(p) : `<p>${markup(p)}</p>`)).join("");
    const titles = routeTitles(helpers);
    const uml = helpers.Uml;
    const hasExcerpt = Boolean(step.uml && uml && uml.Excerpts && uml.Excerpts[step.uml.excerpt]);
    const content = {
      def: step.def ? `<p>${markup(step.def)}</p>` : "",
      text: paragraphs(step.text || []),
      code: (step.code || []).map((part) => (typeof part === "string" ? `<p>${markup(part)}</p>` : snippetHtml(part, helpers))).join(""),
      uml: hasExcerpt ? `<p>${markup(step.uml.lead)}</p><figure class="uml-excerpt">${uml.excerptSvg(step.uml.excerpt).svg}</figure>` : "",
      figure: `<p class="fresh"><b>Nouveau :</b> ${markup(step.fresh)}</p>${paragraphs(step.notes || [])}`,
    };
    if (step.links && step.links.length) {
      content.text += `<p class="approach-links">${step.links.map((link) => linkHtml(link, titles)).join("")}</p>`;
    }
    // The complements, by their id, at the end of their block, as in the routes.
    const complements = helpers.Complements || [];
    for (const [block, ids] of Object.entries(step.more || {})) {
      const buttons = ids.map((id) => complements.find((c) => c.id === id)).filter(Boolean)
        .map((c) => `<button type="button" class="more-btn" data-more="${c.id}" aria-expanded="false"><span class="more-sign" aria-hidden="true">+</span>En savoir plus<span class="more-title"> · ${c.title}</span></button>`);
      if (buttons.length && content[block] !== undefined) content[block] += `<p class="more-row">${buttons.join("")}</p>`;
    }
    const row = (key, label, html) => `<div class="mark mark-${key}">${label}</div><div class="block block-${key}">${html}</div>`;
    const otherwise = (step.otherwise || []).map(([symptom, cause]) => `<p class="check-else"><b>Sinon :</b> ${markup(symptom)} → ${markup(cause)}</p>`).join("");
    const inner = figureInner(step, i, helpers);
    return row("objective", "Objectif", `<p>${markup(step.objective)}</p>`)
      + helpers.marksHtml(content)
      + `<figure class="figure approach-figure${inner ? "" : " is-empty"}" data-index="${i}" aria-label="Vue d'ensemble, étape ${i + 1}">${inner}</figure>`
      + row("check", "À vérifier", `${paragraphs(step.check || [])}${otherwise}`)
      + row("next", "Reste à faire", `<p>${markup(step.next)}</p>`);
  }

  // ====== The section, in the browser ======

  let Intro = null;      // the helpers of explainer.js, given to mount()
  let section = null;
  let index = 0;
  // Under this room for the figure, the overview is drawn in a column (the wide one is 800 px), never
  // scaled down; ApproachFigures.isNarrow decides when it is there.
  const Narrow = 800;
  const FigurePadding = 28;   // the padding of the frame of the figure, both sides (approach.css)

  function helpersNow() {
    const figure = section && section.querySelector(".approach-figure");
    const frame = figure ? figure.clientWidth : section ? section.clientWidth : 0;
    const room = frame - FigurePadding;
    const figures = browser.ApproachFigures;
    const narrow = frame > 0 && (figures && typeof figures.isNarrow === "function" ? figures.isNarrow(room) : room < Narrow);
    return {
      ...Intro,
      Complements: browser.Complements,
      Routes: { c: browser.RouteC, b: browser.RouteB },
      Uml: browser.UmlDiagrams,
      Figures: figures,
      narrow: Boolean(narrow),
    };
  }

  // The frame of the section, built once: the title, the lead, the map of the ten steps and its
  // arrows, the title of the step; then the rows and the links at the end.
  function frameHtml() {
    const dots = Steps.map((step, i) => `<button type="button" class="dot" data-index="${i}" style="grid-column: ${i + 1}" title="${i + 1}. ${step.title}" aria-label="Étape ${i + 1} : ${step.title}"></button>`).join("");
    return `<header class="approach-head"><p class="approach-light"><a class="link" href="#approche" id="approach-light">← La méthode allégée</a></p><h1>${Title}</h1><p class="home-lead">${Lead}</p><p class="home-note">${Note}</p></header>`
      + `<article class="sheet approach-sheet" aria-live="polite"><header class="step-head"><div class="head-row">`
      + `<nav class="map approach-map" aria-label="Étapes de la méthode" style="grid-template-columns: repeat(${Steps.length}, minmax(0, 1fr))">`
      + `<span class="part-name is-current" style="grid-column: 1 / span ${Steps.length}"><span>Du cadrage à la livraison</span></span>${dots}</nav>`
      + `<div class="stepper" role="group" aria-label="Navigation entre les étapes"><button type="button" class="step-btn novelty-btn" id="approach-novelty" aria-pressed="true" title="Masquer le jaune de la nouveauté, dans toute la page"></button><button type="button" class="step-btn" id="approach-prev">←</button><button type="button" class="step-btn" id="approach-next">→</button></div>`
      + `</div><p class="map-part approach-map-part"></p>`
      + `<div class="title-row"><h2 class="approach-step-title"><span class="step-num"></span> <span class="approach-step-name"></span></h2></div></header>`
      + `<div class="rows approach-rows"></div><p class="next-step approach-next-step"></p></article>`;
  }

  function show(next) {
    if (!section) return;
    index = Math.max(0, Math.min(Steps.length - 1, next));
    const step = Steps[index];
    Intro.markNovelty();
    const q = (selector) => section.querySelector(selector);
    q(".step-num").textContent = String(index + 1);
    q(".approach-step-name").textContent = step.title;
    q(".approach-map-part").textContent = `Étape ${index + 1}/${Steps.length} · ${step.short}`;
    q(".approach-rows").innerHTML = stepHtml(step, index, helpersNow());
    // The figure knows its width only once in the page: drawn again when it calls for a column.
    redrawFigure();
    for (const dot of section.querySelectorAll(".dot")) {
      const i = Number(dot.dataset.index);
      dot.setAttribute("aria-current", i === index ? "step" : "false");
      dot.classList.toggle("seen", i < index);
    }
    for (const name of section.querySelectorAll(".part-name")) name.classList.add("is-current");
    for (const [id, i, word] of [["approach-prev", index - 1, "Étape précédente"], ["approach-next", index + 1, "Étape suivante"]]) {
      const button = document.getElementById(id);
      const target = Steps[i];
      button.disabled = !target;
      button.title = target ? `${word} : ${i + 1}. ${target.title} (touche ${i < index ? "←" : "→"})` : word;
      button.setAttribute("aria-label", button.title);
    }
    const previous = Steps[index - 1];
    const following = Steps[index + 1];
    q(".approach-next-step").innerHTML = (previous ? `<button type="button" class="link prev" data-go="-1">← Précédent : ${index}. ${previous.title}</button>`
      : `<span class="link prev is-off" aria-disabled="true">← Début de la méthode</span>`)
      + (following ? `<button type="button" class="link next" data-go="1">Suivant : ${index + 2}. ${following.title} →</button>`
        : `<span class="link next is-off" aria-disabled="true">Fin de la méthode →</span>`);
    Intro.scrollHints(section);
    const kicker = document.getElementById("route-name");
    if (kicker) kicker.textContent = "méthode";
    const swap = document.getElementById("switch");
    if (swap) swap.hidden = true;
    try {
      history.replaceState(null, "", `#approche-detaillee-etape-${index + 1}`);
    } catch (error) {
      // The hash is a convenience.
    }
  }

  // The overview at the room of its frame: in a column under 800 px (ApproachFigures.isNarrow).
  let drawnNarrow = null;
  function redrawFigure(force = false) {
    const figure = section.querySelector(".approach-figure");
    if (!figure) return;
    const helpers = helpersNow();
    if (!force && drawnNarrow === helpers.narrow && figure.dataset.drawn === String(index)) return;
    const inner = figureInner(Steps[index], index, helpers);
    figure.innerHTML = inner;
    figure.classList.toggle("is-empty", !inner);
    figure.dataset.drawn = String(index);
    drawnNarrow = helpers.narrow;
  }

  // Opens the part at a step: the home screen and the routes hidden, the section shown.
  function open(i) {
    Intro.showHome();
    document.getElementById("home").hidden = true;
    section.hidden = false;
    show(i);
    Intro.toTop();
  }

  function openHash(hash) {
    const i = parseHash(hash);
    open(i === null ? 0 : i);
  }

  // A section of the reference in UML: the reference opens (its card does it), then the section
  // scrolls into view, briefly framed.
  function openUml(id) {
    const card = document.getElementById("uml-link");
    if (!card) return;
    card.click();
    const target = document.getElementById(`uml-${id}`);
    if (!target) return;
    target.scrollIntoView({ block: "start" });
    target.classList.add("is-target");
    setTimeout(() => target.classList.remove("is-target"), 1600);
  }

  function go(i) {
    show(i);
    Intro.toTop();
  }

  function mount(helpers) {
    Intro = helpers;
    section = document.getElementById("approach");
    if (!section) return;
    section.innerHTML = frameHtml();
    const card = document.getElementById("approach-link");
    if (card) {
      card.addEventListener("click", (event) => {
        event.preventDefault();
        open(0);
      });
    }
    section.addEventListener("click", (event) => {
      // The yellow of the new: one state for the whole page (explainer.js, toggleNovelty).
      if (event.target.closest("#approach-novelty")) return Intro.toggleNovelty && Intro.toggleNovelty();
      // Back to the light method, at its presentation.
      if (event.target.closest("#approach-light")) {
        event.preventDefault();
        return browser.Method ? browser.Method.openHash("#approche") : undefined;
      }
      const dot = event.target.closest(".dot");
      if (dot) return go(Number(dot.dataset.index));
      if (event.target.closest("#approach-prev")) return go(index - 1);
      if (event.target.closest("#approach-next")) return go(index + 1);
      const step = event.target.closest("button[data-go]");
      if (step) return go(index + Number(step.dataset.go));
      const uml = event.target.closest("[data-uml]");
      if (uml) return openUml(uml.dataset.uml);
      // A piece of the overview opens the step that adds it (its number, from 1).
      const piece = event.target.closest(".approach-figure [data-step]:not([data-route])");
      if (piece) return go(Number(piece.dataset.step) - 1);
      return undefined;
    });
    section.addEventListener("keydown", (event) => {
      const piece = event.target.closest && event.target.closest(".approach-figure [data-step]:not([data-route])");
      if (piece && (event.key === "Enter" || event.key === " ")) {
        event.preventDefault();
        go(Number(piece.dataset.step) - 1);
      }
    });
    document.addEventListener("keydown", (event) => {
      if (section.hidden || event.target.closest("input, select, textarea, [role=menu]")) return;
      if (event.key === "ArrowRight") go(index + 1);
      if (event.key === "ArrowLeft") go(index - 1);
    });
    window.addEventListener("resize", () => {
      if (!section.hidden) redrawFigure();
    });
  }

  return { Title, Lead, Note, Steps, parseHash, stepHtml, figureInner, mount, openHash, show };
}));
