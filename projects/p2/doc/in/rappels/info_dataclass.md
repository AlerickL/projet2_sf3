<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# Le décorateur `@dataclass`

Une classe qui sert surtout à porter des données oblige à écrire les mêmes méthodes à chaque fois : `__init__` recopie les paramètres dans les attributs, `__repr__` les affiche, `__eq__` les compare. Ce code répétitif est source d'erreurs : un champ ajouté et oublié dans `__eq__` ne provoque aucune erreur visible.

> Note : Python possède plusieurs méthodes spéciales nommées *dunder methods* (*dunder* pour *double underscore*) : `__init__`, `__repr__`, `__eq__`, etc. 
>
> Elles sont appelées par des opérations usuelles : initialisation, affichage, comparaison `==`. Le décorateur `@dataclass` génère ces méthodes automatiquement.

Le décorateur [`@dataclass`](https://docs.python.org/3/library/dataclasses.html) du module standard `dataclasses` ([PEP 557](https://peps.python.org/pep-0557/)) génère ces méthodes à partir des **champs** de la **classe**. Un champ est un attribut de classe annoté par un type. La liste des champs, dans l'ordre de déclaration, devient la seule source de vérité.

```python
from dataclasses import dataclass

@dataclass
class Point:
    x: float
    y: float = 0.0

p = Point(1.0)          # Point(x=1.0, y=0.0)
p == Point(1.0, 0.0)    # True
```

L'annotation de type sert à repérer le champ. Elle n'est jamais vérifiée à l'exécution : `Point("a")` est accepté ; seul un analyseur statique le signale.

#### Table des matières
- [I. Ce qui est généré](#i-ce-qui-est-généré)
- [II. Variantes d'usage](#ii-variantes-dusage)
- [III. Pratique recommandée](#iii-pratique-recommandée)
- [IV. Exemples](#iv-exemples)
- [Références](#références)

---

## I. Ce qui est généré

| Méthode | Par défaut | Comportement |
| :--- | :---: | :--- |
| `__init__` | oui | un paramètre par champ, dans l'ordre de déclaration ; valeurs par défaut reprises des champs |
| `__repr__` | oui | `Point(x=1.0, y=0.0)` |
| `__eq__` | oui | opérateur `==` <br> compare les champs un à un, dans l'ordre, seulement entre instances de la même classe |
| `__lt__`, `__le__`, `__gt__`, `__ge__` | non | opérateurs `<`, `<=`, `>`, `>=` <br> avec `order=True` ; comparaison lexicographique[^lexico] des champs, comme des tuples |
| `__hash__` | selon le cas | voir le tableau suivant |
| `__match_args__` | oui | les noms des champs, pour le filtrage par motif (`match p: case Point(x, y): ...`) |
| `__slots__` | non | avec `slots=True` |

Une méthode écrite à la main dans la classe n'est jamais écrasée : le décorateur ne génère que ce qui manque. Exceptions : une comparaison écrite à la main avec `order=True`, un `__setattr__` ou un `__delattr__` avec `frozen=True`, un `__hash__` avec `unsafe_hash=True` ; chacune lève `TypeError`.

La règle du hachage découle d'un principe : deux objets égaux doivent avoir le même hachage, et le hachage d'un objet ne doit pas changer pendant qu'il est dans un ensemble ou une clé de dictionnaire.

| `eq` | `frozen` | `__hash__` | Conséquence |
| :---: | :---: | :--- | :--- |
| `True` | `False` | `None` | instance non hachable : interdite dans un `set` ou comme clé de `dict` |
| `True` | `True` | calculé à partir des champs | instance hachable, si tous ses champs le sont |
| `False` | indifférent | hérité (identité de l'objet) | deux instances distinctes ne sont jamais égales |

---

## II. Variantes d'usage

### 1. Paramètres du décorateur

`@dataclass` s'emploie seul ou avec des paramètres : `@dataclass(frozen=True, slots=True)`.

| Paramètre | Défaut | Effet | Usage type |
| :--- | :---: | :--- | :--- |
| `init`, `repr`, `eq` | `True` | désactive la génération de la méthode correspondante | `eq=False` pour une égalité par identité |
| `order` | `False` | génère les quatre comparaisons ; exige `eq=True` | trier des enregistrements par leurs champs |
| `frozen` | `False` | toute affectation à un champ lève `FrozenInstanceError` | valeur, instantané, clé de dictionnaire |
| `unsafe_hash` | `False` | force un `__hash__` calculé sur une classe modifiable | rarement justifié : un objet modifié après insertion devient introuvable |
| `kw_only` | `False` | tous les paramètres de `__init__` deviennent nommés | classes à nombreux champs, lisibilité des appels |
| `slots` | `False` | génère `__slots__` : pas de `__dict__`, aucun attribut nouveau possible, mémoire réduite | nombreuses petites instances ; protège des fautes de frappe |
| `match_args` | `True` | génère `__match_args__` | désactiver si le filtrage positionnel n'a pas de sens |
| `weakref_slot` | `False` | ajoute `__weakref__` aux `__slots__` ; exige `slots=True` | instance référencée par une référence faible |

`kw_only`, `slots` et `match_args` existent depuis Python 3.10 ; `weakref_slot`, depuis 3.11.

### 2. Paramètres d'un champ : `field()`

La fonction [`field()`](https://docs.python.org/3/library/dataclasses.html#dataclasses.field) règle un champ individuellement.

| Paramètre | Effet | Exemple |
| :--- | :--- | :--- |
| `default` | valeur par défaut immuable | `y: float = field(default=0.0)`, équivalent à `y: float = 0.0` |
| `default_factory` | fonction sans paramètre appelée à chaque création | `items: list[int] = field(default_factory=list)` |
| `init=False` | champ absent de `__init__` ; calculé ailleurs, en général dans `__post_init__` | `norm: float = field(init=False)` |
| `repr=False` | champ absent de `__repr__` | un grand tableau, une donnée sensible |
| `compare=False` | champ ignoré par `__eq__` et les comparaisons d'ordre | un cache, une étiquette d'affichage |
| `hash` | inclusion dans `__hash__` ; par défaut, suit `compare` | rarement modifié |
| `kw_only=True` | ce champ seul devient un paramètre nommé | option rarement fournie |
| `metadata` | dictionnaire libre, lu par des outils tiers ; ignoré par `dataclasses` | unité, bornes de validation |

Une valeur par défaut modifiable (`list`, `dict`, `set`) est refusée à la définition de la classe par une `ValueError` : une seule liste serait partagée par toutes les instances. `default_factory` crée une liste neuve pour chaque instance.

Le pseudo-champ `_: KW_ONLY` rend nommés tous les champs qui le suivent :

```python
from dataclasses import dataclass, KW_ONLY

@dataclass
class Body:
    mass: float
    _: KW_ONLY
    radius: float = 1.0
    color: str = "white"

# signature générée : Body(mass, *, radius=1.0, color='white')
```

### 3. Initialisation complémentaire : `__post_init__` et `InitVar`

La méthode [`__post_init__`](https://docs.python.org/3/library/dataclasses.html#post-init-processing), si elle existe, est appelée à la fin du `__init__` généré. Elle valide les champs ou calcule les champs `init=False`. Un champ annoté [`InitVar[T]`](https://docs.python.org/3/library/dataclasses.html#init-only-variables) est un paramètre de `__init__` transmis à `__post_init__`, mais jamais stocké.

```python
from dataclasses import dataclass, field, InitVar

@dataclass
class Segment:
    length: float
    scale: InitVar[float] = 1.0
    scaled: float = field(init=False)

    def __post_init__(self, scale: float) -> None:
        if self.length < 0.0:
            raise ValueError("length must be non-negative")
        self.scaled = self.length * scale

Segment(2.0, 3.0)   # Segment(length=2.0, scaled=6.0)
```

Dans une classe `frozen=True`, `__post_init__` ne peut pas affecter `self.x = ...`. Il passe par `object.__setattr__(self, "x", value)`, seul contournement documenté.

### 4. Fonctions du module

| Fonction | Rôle |
| :--- | :--- |
| [`replace(obj, **changes)`](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace) | nouvelle instance, copie de `obj` avec les champs modifiés ; l'outil naturel d'une classe figée ; [`copy.replace`](https://docs.python.org/3/library/copy.html#copy.replace) fait de même depuis Python 3.13 |
| [`asdict(obj)`](https://docs.python.org/3/library/dataclasses.html#dataclasses.asdict), `astuple(obj)` | conversion récursive en `dict` ou en `tuple`, avec copie profonde des valeurs |
| [`fields(cls_or_obj)`](https://docs.python.org/3/library/dataclasses.html#dataclasses.fields) | description des champs (nom, type, paramètres de `field()`), sans les `InitVar` |
| `is_dataclass(obj)` | vrai pour une classe décorée ou l'une de ses instances |
| `make_dataclass(name, fields)` | création d'une classe à l'exécution |

### 5. Héritage

Les champs d'une classe parente précèdent ceux de la classe enfant dans `__init__`. Un champ sans défaut ne peut pas suivre un champ avec défaut : si le parent déclare `y: int = 0`, l'enfant ne peut pas ajouter `z: int` sans lever `TypeError`. `kw_only=True` dans l'enfant lève la contrainte, puisque l'ordre des paramètres nommés n'importe pas.

---

## III. Pratique recommandée

### Quand l'employer

| Situation | Choix | Raison |
| :--- | :--- | :--- |
| Données regroupées, comportement mince (enregistrement, configuration, résultat d'un calcul) | `@dataclass` | le cas d'origine |
| Valeur ou message qui ne doit plus changer (commande, instantané, clé) | `@dataclass(frozen=True)` | immuabilité vérifiée à l'exécution, hachage cohérent |
| Nombreuses instances, ensemble d'attributs fixe | ajouter `slots=True` | moins de mémoire, accès plus rapide ; attribut mal orthographié refusé |
| Constructeur à plus de trois ou quatre paramètres | ajouter `kw_only=True` | appels lisibles, ordre sans importance |
| Petit groupe immuable qui doit aussi se comporter comme un tuple (dépaquetage, indexation) | [`typing.NamedTuple`](https://docs.python.org/3/library/typing.html#typing.NamedTuple) | un `NamedTuple` est un tuple |
| Ensemble fermé de valeurs nommées | [`enum.Enum`](https://docs.python.org/3/library/enum.html) | une énumération, pas un enregistrement |
| Forme attendue d'un `dict` venu de l'extérieur (JSON) | [`typing.TypedDict`](https://docs.python.org/3/library/typing.html#typing.TypedDict) | décrit un dictionnaire sans le convertir |
| Validation des types et conversion des données d'entrée | [`attrs`](https://www.attrs.org/) ou [`pydantic`](https://docs.pydantic.dev/) | `dataclasses` ne valide rien |

### Quand l'éviter

| Situation | Raison |
| :--- | :--- |
| Classe dont l'état est surtout privé, protégé par des propriétés et des invariants | chaque champ devient un paramètre public de `__init__` et apparaît dans `__repr__` ; la classe ordinaire exprime mieux l'encapsulation |
| Classe dérivée de `QObject` (PySide6) | le `__init__` généré n'appelle pas celui du parent ; le premier appel d'une méthode Qt lève `RuntimeError: '__init__' method of object's base class not called` |
| Classe dont l'identité compte plus que le contenu (ressource, connexion, entité unique) | l'égalité par les champs est trompeuse ; `eq=False` au minimum |

### Comment l'écrire

| Règle | Détail |
| :--- | :--- |
| `frozen=True` par défaut, modifiable par exception | une valeur figée se partage sans copie défensive ; on la « modifie » avec `replace` |
| Annoter tous les champs avec précision | `list[float]`, pas `list` ; l'annotation est la documentation du champ |
| Valider dans `__post_init__` | les invariants (signe, bornes, cohérence entre champs) y sont vérifiés une fois, à la création |
| `default_factory` pour tout défaut modifiable | jamais `[]` ni `{}` comme défaut |
| Méthodes métier permises, mais minces | une méthode qui calcule à partir des champs est à sa place ; une logique lourde appartient à une autre classe |
| Nommer les champs selon la convention du code qui les emploie | les exemples de ce rappel suivent PEP 8 ; un cadre logiciel qui impose sa propre convention l'impose aussi aux classes de données qu'il échange, et `time_step` y devient `timeStep` ([norme de codage, section 3.4.1](../informations/norme_de_codage.md#341-portée-de-la-norme-qt)) |
| Pas de préfixe `__` sur un champ | le nom est déformé par Python : `__x` dans `Point` devient le paramètre `_Point__x` de `__init__` ; un champ public ou `_x` avec `field(init=False)` |

### Pièges avec NumPy

| Piège | Effet | Parade |
| :--- | :--- | :--- |
| `frozen=True` est superficiel | l'affectation `obj.v = ...` est refusée, mais `obj.v[0] = 5.0` modifie le tableau | stocker une copie (`np.copy`) et, au besoin, `v.flags.writeable = False` |
| `__eq__` généré sur un champ tableau | `a == b` renvoie un tableau ou lève `ValueError` dans un `if` (valeur de vérité ambiguë) | `field(compare=False)` sur le tableau, ou `eq=False` et une comparaison explicite avec `np.array_equal` |
| `__hash__` d'une classe figée avec un champ tableau | `hash(obj)` lève `TypeError` : un tableau n'est pas hachable | `compare=False` sur le tableau, ou ne pas hacher l'instance |

---

## IV. Exemples

| Exemple | Contexte | Éléments employés |
| :--- | :--- | :--- |
| [1. Configuration et ses variantes](#1-configuration-et-ses-variantes) | jeu de paramètres d'un calcul | `frozen`, `kw_only`, `replace`, hachage |
| [2. Classement de nucléides](#2-classement-de-nucléides) | tri par numéro atomique, puis par nombre de masse | `order`, `field(compare=False)`, `sorted` |
| [3. Export de mesures](#3-export-de-mesures) | sauvegarde d'échantillons dans un fichier CSV | `slots`, `__post_init__`, `fields`, `asdict` |
| [4. État d'un projectile avec NumPy](#4-état-dun-projectile-avec-numpy) | pas de temps d'un mouvement dans le plan | `frozen`, `eq=False`, `__post_init__`, `replace`, tableaux en lecture seule |

### 1. Configuration et ses variantes

Une configuration figée ne change plus après sa création. Une variante est une nouvelle instance, produite par `replace`. Comme la classe est figée, chaque configuration est hachable et peut servir de clé de dictionnaire.

```python
from dataclasses import dataclass, replace

@dataclass(frozen=True, kw_only=True)
class CalculationSettings:
    time_step: float = 0.01
    duration: float = 10.0
    gravity: float = 9.81

base = CalculationSettings()
step_counts: dict[CalculationSettings, int] = {}
for h in (0.1, 0.01, 0.001):
    settings = replace(base, time_step=h)
    step_counts[settings] = round(settings.duration / settings.time_step)
# step_counts : 100, 1000 et 10000 pas
# base.time_step = 0.5  lève FrozenInstanceError
```

### 2. Classement de nucléides

Un **nucléide** est identifié par son nombre de protons $Z$ (le numéro atomique) et son nombre de masse $A$ (protons et neutrons). Avec `order=True`, les instances se comparent comme le tuple $(Z, A)$ : par $Z$ d'abord, puis par $A$ entre isotopes d'un même élément. Le symbole découle de $Z$ : `compare=False` le retire de la comparaison, où il n'ajouterait rien. Les fonctions natives `sorted`, `min` et `max` s'en servent sans autre import.

```python
from dataclasses import dataclass, field

@dataclass(frozen=True, order=True)
class Nuclide:
    protons: int
    mass_number: int
    symbol: str = field(compare=False)

nuclides = [Nuclide(6, 14, "C"), Nuclide(92, 235, "U"), Nuclide(1, 3, "H"),
            Nuclide(6, 12, "C"), Nuclide(1, 1, "H")]
print(", ".join(f"{n.symbol}-{n.mass_number}" for n in sorted(nuclides)))
# H-1, H-3, C-12, C-14, U-235
Nuclide(6, 14, "C") > Nuclide(6, 12, "C")   # True : même Z, le nombre de masse tranche
max(nuclides)                               # Nuclide(protons=92, mass_number=235, symbol='U')
```

### 3. Export de mesures

`__post_init__` refuse une mesure invalide dès sa création. `fields` fournit les noms des colonnes et `asdict` convertit chaque mesure en ligne : un champ ajouté à la classe apparaît dans le fichier sans autre modification. Les valeurs sont celles d'une chute libre ($g = 9{,}81\ \text{m/s}^2$) à $t = 0{,}1\ \text{s}$.

```python
import csv
from dataclasses import dataclass, asdict, fields

@dataclass(slots=True)
class Sample:
    time: float
    position: float
    speed: float

    def __post_init__(self) -> None:
        if self.time < 0.0:
            raise ValueError("time must be non-negative")

samples = [Sample(0.0, 0.0, 0.0), Sample(0.1, 0.04905, 0.981)]
with open("samples.csv", "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=[f.name for f in fields(Sample)])
    writer.writeheader()
    writer.writerows(asdict(sample) for sample in samples)
# samples.csv : une ligne d'en-tête time,position,speed, puis une ligne par mesure
```

### 4. État d'un projectile avec NumPy

L'état d'un projectile dans le plan tient en deux vecteurs NumPy : la position (m) et la vitesse (m/s). La classe est figée, et chaque pas de temps produit un nouvel état par `replace`. Les pièges du [§III](#pièges-avec-numpy) sont parés. `__post_init__` copie chaque tableau et le met en lecture seule : ni l'appelant ni personne d'autre ne peut plus modifier l'état. `eq=False` évite l'égalité générée, ambiguë sur des tableaux. `replace` appelle le `__init__` généré, donc aussi `__post_init__` : chaque nouvel état est protégé de la même façon.

```python
from dataclasses import dataclass, replace
import numpy as np

@dataclass(frozen=True, eq=False)
class State:
    position: np.ndarray
    velocity: np.ndarray

    def __post_init__(self) -> None:
        for name in ("position", "velocity"):
            array = np.array(getattr(self, name), dtype=float)   # copie
            array.flags.writeable = False
            object.__setattr__(self, name, array)

    def advanced(self, acceleration: np.ndarray, dt: float) -> "State":
        """Un pas d'Euler semi-implicite : la vitesse d'abord, puis la position."""
        velocity = self.velocity + acceleration * dt
        return replace(self, position=self.position + velocity * dt, velocity=velocity)

gravity = np.array([0.0, -9.81])
state = State(np.array([0.0, 0.0]), np.array([3.0, 4.0]))
for _ in range(100):
    state = state.advanced(gravity, 0.01)
# après 1 s : position [3. -0.95405], vitesse [3. -5.81]
# la chute exacte donne y = -0.905 m ; l'écart vient de la méthode d'intégration, pas de la classe
# state.position[0] = 5.0  lève ValueError: assignment destination is read-only
np.allclose(state.velocity, [3.0, -5.81])   # True : comparaison explicite des tableaux
```

---

## Références

| Source | Contenu |
| :--- | :--- |
| [`dataclasses`, documentation Python](https://docs.python.org/3/library/dataclasses.html) | référence complète du module |
| [PEP 557](https://peps.python.org/pep-0557/) | motivation et conception d'origine (Python 3.7) |
| [PEP 681](https://peps.python.org/pep-0681/) | `typing.dataclass_transform` : comment les analyseurs statiques reconnaissent les décorateurs semblables (`attrs`, `pydantic`) |
| [PEP 636](https://peps.python.org/pep-0636/) | filtrage par motif, qui exploite `__match_args__` |
| [Modèle de données, `__slots__`](https://docs.python.org/3/reference/datamodel.html#slots) | ce que `slots=True` change |
| [`typing.NamedTuple`](https://docs.python.org/3/library/typing.html#typing.NamedTuple), [`enum`](https://docs.python.org/3/library/enum.html), [`typing.TypedDict`](https://docs.python.org/3/library/typing.html#typing.TypedDict) | les solutions voisines |
| [`attrs`](https://www.attrs.org/), [`pydantic`](https://docs.pydantic.dev/) | bibliothèques tierces avec validation |
| [`sorted`](https://docs.python.org/3/library/functions.html#sorted), [`csv`](https://docs.python.org/3/library/csv.html), [`numpy.ndarray.flags`](https://numpy.org/doc/stable/reference/generated/numpy.ndarray.flags.html) | les outils employés dans les exemples 2 à 4 |
| [Norme de codage, annexe 4](../informations/norme_de_codage.md#annexe-4---compléments-sur-les-marqueurs-dintention) | `@dataclass` parmi les marqueurs d'intention |

[^lexico]: Comparaison **lexicographique** : deux instances se comparent champ par champ, dans l'ordre de déclaration. Le premier champ où elles diffèrent décide du résultat, et les champs suivants ne sont pas consultés. Si tous les champs sont égaux, les instances sont égales. Ainsi, `(1, 9) < (2, 0)` est vrai : le premier champ décide ($1 < 2$), même si $9 > 0$. `(1, 5) < (1, 7)` est vrai aussi : le premier champ est égal, le deuxième décide. Les champs marqués `compare=False` sont ignorés. Les deux instances doivent être exactement de la même classe ; sinon, la comparaison lève `TypeError`. Le nom vient de la comparaison de deux mots, lettre par lettre : chaque champ joue le rôle d'une lettre.
