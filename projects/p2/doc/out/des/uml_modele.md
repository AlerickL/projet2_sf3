<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# Diagrammes de classes UML du modèle

Ce document assemble tous les diagrammes de classes UML du modèle de votre simulation. Consultez le guide [Le diagramme de classes UML](../../in/guides/diagramme_classes_uml.md) avant de commencer.

Seules les classes du modèle sont attendues : la simulation, ses paramètres, son état figé et les classes qui portent la physique. Les classes de l'interface graphique n'en font pas partie, ni la vue ni le panneau. Les classes fournies par `edustem`, comme `Simulation`, apparaissent comme une simple boîte portant leur nom.

Les diagrammes sont des fichiers image déposés dans le dossier `doc/out/assets/`. Le format PNG est recommandé. Chaque image est insérée ici, accompagnée de quelques mots d'explication. Le fichier source d'un diagramme, s'il existe, va dans `doc/out/work/`. Une image s'insère ainsi :

```markdown
![Simulation et état, version initiale](../assets/uml_simulation_initial.png)
```

Remplacez le contenu des sections par le vôtre, puis retirez les consignes en italique.

## Version initiale

*Insérez ici les diagrammes produits avant le début de la programmation. Ils ne doivent pas être parfaits. Une fois la programmation commencée, ne les modifiez plus : le rapport final demande d'expliquer les écarts entre cette version et le logiciel remis.*

### Simulation et état

*Présentez la classe de votre simulation, ses paramètres, son état figé et leur lien avec la classe `Simulation` fournie.*

### Physique et intégration

*Présentez les classes qui portent les objets simulés, les forces, les contraintes et l'intégration temporelle.*

## Version finale

*Insérez ici les diagrammes mis à jour à la fin du projet. Ils doivent correspondre au code remis.*
