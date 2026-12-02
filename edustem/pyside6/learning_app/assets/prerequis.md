# Prérequis des applications d'apprentissage

Liste commune à tous les projets d'apprentissage d'edustem. Une
application n'enseigne jamais ce qui figure ici : elle le suppose connu,
et le déclare.

**Usage.** Chaque chapitre déclare, dans `addChapter(prerequisites=…)`,
les entrées qu'il emploie pour la première fois dans son application. Le
moteur les réunit dans la page « Prérequis » de l'application, une grille
groupée par catégorie de ce document (les titres `##`), avec le chapitre
de première utilisation. Une entrée déclarée dans un chapitre ne l'est plus dans les
suivants. Le sujet d'une application n'y figure jamais : une
application sur les layouts ne déclare pas les layouts en prérequis.

**Format.** Une entrée par puce : `- **clé** : description courte.` La
clé est le nom passé à `addChapter()`. Pour une classe, c'est le nom de
la classe entre accents graves, et chaque classe
du code affiché doit être déclarée ici ou présentée par une notion. Une
description tient sur une ligne ou se poursuit sur des lignes indentées.
Ajouter une entrée au besoin, sans détail : ce n'est pas un cours.

## Python

- **classes et méthodes** : définir une classe, `self` et ses attributs
  (`self.x`), appeler une méthode.
- **héritage** : hériter d'une classe, redéfinir une méthode, `super()`.
- **listes et tuples** : créer, indicer, parcourir, `append`.
- **compréhensions de liste** : `[f(x) for x in valeurs]`, un seul `for`.
- **dictionnaires** : créer, lire et écrire par clé, parcourir par `items()`.
- **boucles** : `for`, `range`, `enumerate`, `zip`, `while`.
- **f-strings** : `f"x = {x}"`.
- **annotations de type** : `x: int`, `-> None`, `QWidget | None` ; elles
  documentent le code, Python ne les vérifie pas.
- **`lambda`** : une fonction anonyme d'une expression,
  `lambda x: 2 * x`.
- **décorateurs** : `@nom` sur la ligne au-dessus d'une fonction ou d'une
  méthode, qui la marque ou la transforme.
- **bloc `with`** : `with objet as nom:` ; l'objet est préparé à l'entrée
  du bloc et libéré à sa sortie.
- **modules et imports** : `import …`, `from … import …`.
- **module `math`** : ses constantes et fonctions, comme `math.pi`,
  `math.cos`, `math.sqrt`, `math.exp`.
- **module `random`** : un générateur à graine fixe, `uniform`.
- **énumérations** : les membres d'une énumération et leur `.value`.
- **exceptions** : `try` et `except` ; une exception a un type et un message,
  `except TypeError as error:` la reçoit dans `error`.
- **`@dataclass`** : une classe de données, dont les attributs sont
  déclarés par leurs annotations ; `frozen=True` la fige.
- **`@property`** : un accesseur lu comme un attribut, sans parenthèses.
- **classes abstraites** : `ABC`, `@abstractmethod` ; une sous-classe doit
  redéfinir chaque méthode abstraite.
- **classes génériques** : `class Boite[T]` ; `Boite[int]` fixe le type.
  Une borne restreint le paramètre : avec `class Boite[T: Base]`, `T` doit
  être `Base` ou une de ses sous-classes.
- **module `unittest`** : `TestCase`, `assertEqual`, `assertTrue`,
  `assertRaises`.
- **module `time`** : `time.perf_counter()`, une horloge en secondes.
- **module `statistics`** : `statistics.median(valeurs)` rend la valeur du
  milieu d'une liste de nombres, une fois triée.
- **fonctions comme valeurs** : une fonction ou une méthode est une
  valeur ; écrite sans parenthèses, elle se passe en argument
  (`appliquer(len)`), et la fonction qui la reçoit l'appelle par le nom de
  son paramètre (`f(liste)`).
- **`typing.Any`** : dans une annotation, n'importe quel type.
- **`typing.Final`** : `LIMITE: Final[int] = 9` déclare une constante ; un
  vérificateur de types signale toute réaffectation, Python ne l'empêche pas
  à l'exécution.
- **`isinstance`** : `isinstance(objet, Classe)` dit si l'objet est une
  instance de cette classe, ou d'une de ses sous-classes.
- **point d'entrée d'un module** : `if __name__ == "__main__":`, vrai
  quand le module est lancé plutôt qu'importé ; `python -m paquet.module` ;
  `sys.argv`, les arguments de la ligne de commande ; `sys.exit(code)`.
- **`from __future__ import annotations`** : en tête d'un module, les
  annotations ne sont plus évaluées à l'exécution ; elles peuvent nommer
  une classe définie plus bas.
- **`str.format()`** : `"{0:.2f}".format(x)` remplace chaque champ entre
  accolades par une valeur mise en forme.
- **annotation `type[...]`** : `type[Classe]` désigne une classe, et non
  une de ses instances.

## numpy

- **numpy de base** : `np.array`, `np.zeros`, `np.linspace`, indices,
  opérations sur tout un tableau ; `np.ndarray`, le type d'un tableau.
- **numpy, hasard** : `np.random.default_rng(graine)`, puis `uniform`,
  `random` ou `integers` sur le générateur.
- **masques booléens** : une comparaison sur un tableau rend un tableau de
  booléens ; `a[masque]` lit ou écrit les seuls éléments vrais.
- **numpy, fonctions élément par élément** : `np.minimum` et `np.maximum`
  comparent deux tableaux élément par élément ; `%` s'applique à chaque
  élément ; `np.roll(a, k)` décale les éléments de `k` rangs, en rond.
- **numpy, types et indexation** : le type des éléments, `dtype`
  (`np.int8`, `np.int64`, `np.uint32`) ; `np.full`, `np.empty_like` ;
  `tolist()` rend une liste Python ; `table[codes]`, indexé par un tableau
  d'entiers, rend un élément de `table` par élément de `codes`.

## Mathématiques

- **trigonométrie** : cosinus, sinus, angles en degrés et en radians.
- **matrices de transformation** : rotation, échelle, translation (cours
  d'algèbre linéaire).
- **coordonnées dans l'espace** : x, y, z.

## Qt : concepts

- **application et widget** : `QApplication`, un widget, une fenêtre.
- **parent et enfant** : le parent d'un widget, ses enfants.
- **signaux et slots** : `signal.connect(slot)`.
- **accesseur et mutateur** : `value()` et `setValue()`.
- **constantes `Qt`** : l'espace de noms des constantes, comme
  `Qt.GlobalColor.white`.
- **layouts courants** : `QVBoxLayout`, `QHBoxLayout`, `addWidget()`.
- **drapeaux combinés** : l'opérateur `|` sur des drapeaux Qt.
- **police d'un widget** : `font()`, `setFont()`,
  `QFont.setPointSizeF()`.
- **événements d'un widget** : redéfinir `paintEvent()`, `closeEvent()`,
  `mousePressEvent()` ; `update()` demande un nouveau dessin.
- **déclarer un signal** : `Signal(types)` comme attribut de classe,
  `emit()` pour l'émettre.
- **menus et barre d'état** : `menuBar().addMenu()`, `addAction()`,
  `statusBar().showMessage()`.
- **traduction** : `self.tr("texte")` marque un texte d'interface comme
  traduisible, et rend sa traduction, ou le texte lui-même sans traduction.
- **taille préférée** : redéfinir `sizeHint()`, qui rend la taille que le
  widget préfère dans un layout.
- **attributs d'un widget** : `setAttribute(Qt.WidgetAttribute.…)` ; avec
  `WA_OpaquePaintEvent`, le widget promet de peindre chacun de ses pixels.
- **boucle d'événements** : `exec()` lance la boucle d'événements de
  l'application jusqu'à sa sortie ; `QApplication.processEvents()` traite
  les événements en attente, puis rend la main.

## Qt : classes

- **`QWidget`** : le widget de base.
- **`QVBoxLayout`** : layout vertical.
- **`QHBoxLayout`** : layout horizontal.
- **`QFormLayout`** : layout de formulaire ; `addRow(libellé, champ)` ajoute une
  rangée, un libellé à gauche de son champ.
- **`QLabel`** : étiquette de texte.
- **`QPushButton`** : bouton.
- **`QLineEdit`** : champ de texte d'une ligne.
- **`QTextEdit`** : zone de texte de plusieurs lignes.
- **`QSlider`** : sélecteur numérique ; son signal `valueChanged` est émis
  quand la valeur change.
- **`QSpinBox`** : boîte numérique entière.
- **`QDoubleSpinBox`** : boîte numérique décimale.
- **`QComboBox`** : liste déroulante ; `currentData()` rend la valeur du
  choix courant, et le signal `currentIndexChanged` est émis quand ce choix
  change.
- **`QCheckBox`** : case à cocher ; son signal `toggled` est émis quand
  elle est cochée ou décochée.
- **`QRadioButton`** : bouton radio, un choix parmi plusieurs.
- **`QListWidget`** : liste d'éléments.
- **`QMainWindow`** : fenêtre principale ; `setCentralWidget()` y place le
  widget central, `statusBar().addPermanentWidget()` ajoute un widget
  permanent à sa barre d'état.
- **`QSplitter`** : séparateur ; range des widgets côte à côte ou l'un sous
  l'autre, et leur partage se règle à la souris par la poignée.
- **`Slot`** : le décorateur `@Slot(types)` de `PySide6.QtCore`, qui
  déclare une méthode comme slot ; les types sont ceux des arguments reçus.
- **`QAction`** : action d'un menu ou d'une barre d'outils.
- **`QFrame`** : cadre.
- **`QTimer`** : minuteur.
- **`QFileDialog`** : boîte de dialogue de fichier.
- **`QFont`** : police de caractères.
- **`QFontMetrics`** : mesures d'un texte dans une police.
- **`QPoint`** : point entier.
- **`QPointF`** : point réel.
- **`QRect`** : rectangle entier.
- **`QRectF`** : rectangle réel.
- **`QSize`** : taille entière.
- **`QVector3D`** : vecteur à trois composantes.
- **`QPainter`** : le peintre d'un widget ou d'une image ; `drawEllipse()`,
  `drawRect()`, `drawImage()`, `fillRect()`.
- **`QPen`** : le stylo d'un peintre, sa couleur et son épaisseur.
- **`QColor`** : une couleur.
- **`QImage`** : une image en mémoire, faite de pixels ; elle se construit
  aussi depuis un tampon d'octets.
- **`QPaintEvent`** : l'événement reçu par `paintEvent()`.
- **`QCloseEvent`** : l'événement reçu par `closeEvent()` à la fermeture.
- **`QMouseEvent`** : l'événement d'un clic ou d'un déplacement de souris.
- **`QSizePolicy`** : la façon dont un widget grandit ou rétrécit dans un
  layout.
- **`QKeySequence`** : un raccourci clavier.
- **`QInputDialog`** : boîte de dialogue qui demande une valeur.
- **`QMessageBox`** : boîte de message.
