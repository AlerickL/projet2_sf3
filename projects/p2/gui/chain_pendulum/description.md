# Pendule à N nœuds

Une chaîne de N masses ponctuelles, reliées par des tiges rigides sans masse
et accrochée à un pivot fixe. Le mouvement reste plan. Dès deux nœuds, il
devient chaotique : deux départs presque identiques finissent par se séparer.

## Le modèle

| Symbole | Grandeur | Unité |
| :---: | :--- | :---: |
| N | nombre de nœuds, de 1 à 12 | — |
| ℓ | longueur de chaque segment | m |
| m | masse de chaque nœud | kg |
| θᵢ | angle du segment i, depuis la verticale descendante | rad |
| ωᵢ | vitesse angulaire du segment i | rad/s |
| g | accélération de la pesanteur | m/s² |
| b | coefficient de frottement de chaque masse | kg/s |

Tous les segments ont la même longueur et tous les nœuds la même masse. Au
départ, la chaîne est droite, inclinée de θ₀, et lâchée au repos. Les
indices vont de 0, le segment accroché au pivot, à N − 1, celui du bout.

## Les équations du mouvement

On note μᵢⱼ = N − max(i, j) : le nombre de masses que porte le plus bas des
segments i et j. Les équations de Lagrange donnent, pour chaque segment i :

> Σⱼ μᵢⱼ cos(θᵢ − θⱼ) θ̈ⱼ = − Σⱼ μᵢⱼ sin(θᵢ − θⱼ) ωⱼ² − (g/ℓ) (N − i) sin θᵢ

C'est un système linéaire de N équations en les accélérations angulaires θ̈ⱼ.
La simulation le résout à chaque évaluation, pour tous les segments d'un
coup (`numpy.linalg.solve`). Avec N = 1, il se réduit au pendule simple :
θ̈ = − (g/ℓ) sin θ.

L'amortissement est un frottement visqueux sur chaque masse, de force − b v.
Il ajoute exactement − (b/m) ωᵢ à chaque accélération angulaire.

## L'énergie

- Énergie cinétique : Ec = ½ m Σₖ |vₖ|², où vₖ est la vitesse du nœud k.
- Énergie potentielle : Ep = m g Σₖ hₖ, où hₖ est la hauteur du nœud k
  au-dessus de sa position au repos. Ep est nulle quand la chaîne pend
  immobile, et jamais négative.
- Énergie mécanique : E = Ec + Ep.

Sans amortissement, E se conserve exactement. La dérive relative,
ΔE/E₀ = (E − E₀) / E₀, mesure donc l'erreur de l'intégrateur. E₀ est
l'énergie de l'état initial. Un changement de g en cours de route change Ep
d'un coup, sans que l'intégrateur y soit pour rien : E₀ est corrigée
d'autant, et la dérive continue de ne mesurer que l'erreur du calcul. Avec
de l'amortissement, l'énergie baisse pour de bon et la dérive devient
négative : elle mesure alors la dissipation, plus l'erreur.

## Les intégrateurs

| Intégrateur | Ordre | Évaluations par pas | Énergie, à 4 nœuds, θ₀ = 120°, pas de 5 ms, sur 13 s |
| :--- | :---: | :---: | :--- |
| Euler explicite | 1 | 1 | \|ΔE/E₀\| atteint 0,7 |
| Euler semi-implicite | 1 | 1 | \|ΔE/E₀\| atteint 0,3 |
| Runge-Kutta 4 | 4 | 4 | \|ΔE/E₀\| reste sous 3·10⁻⁵ |

Les accélérations dépendent des vitesses angulaires, par les termes en ω².
Verlet-vitesse ne s'applique donc pas sous sa forme habituelle, qui suppose
une accélération fonction de la position seule. Pour la même raison, Euler
semi-implicite perd ici la tenue de l'énergie qu'il a sur un oscillateur.

## Ce qu'on observe

- **Le chaos.** Avec deux nœuds ou plus, la trajectoire du dernier nœud ne
  se répète jamais. Avec trois nœuds lâchés à 2 rad, une différence d'un
  millionième de radian sur θ₀ dépasse 0,1 rad en 15 s.
- **Le pendule simple.** Avec N = 1 et un petit angle, le mouvement est
  sinusoïdal, de période 2π √(ℓ/g), et l'espace des phases θ₁–ω₁ montre une
  ellipse fermée.
- **L'intégrateur et le pas.** La dérive ΔE/E₀ compare les méthodes. Avec
  Runge-Kutta 4, diviser le pas par deux divise l'erreur par environ 16.
  Avec Euler explicite, l'énergie croît : la chaîne s'agite de plus en plus.
- **L'amortissement.** Avec b > 0, l'énergie décroît et la chaîne finit par
  pendre au repos.

## Les réglages

| Groupe | Réglage | Effet d'un changement |
| :--- | :--- | :--- |
| Intégration | intégrateur, pas dt | réinitialise la simulation |
| Paramètres | N, ℓ, m, θ₀ | réinitialise la simulation |
| Paramètres | g, b | s'applique en direct |
| Affichage | trace, nœud suivi, effacer la trace | ne touche que le dessin |
| Affichage | trajectoires de tous les nœuds | trace aussi chacun des autres nœuds, en teintes atténuées ; ne touche que le dessin |
| Affichage | transparence du pendule, de 0 à 100 % | estompe les tiges et les masses, jusqu'à les cacher ; ne touche que le dessin |

Un réglage qui réinitialise arrête la simulation et la ramène à son état
initial. En marche, ces réglages sont grisés : un clic effacerait la
course en cours. La vue montre toujours la chaîne entière, sans zoom ni
déplacement. Les paramètres exportés comprennent les deux derniers réglages
d'affichage.

## Les graphiques et leurs limites

- Énergies Ec, Ep et E en fonction du temps ; dérive ΔE/E₀ ; espace des
  phases θ₁–ω₁ du premier segment, sur les 30 dernières secondes.
  L'infobulle de chacun dit ce qu'il montre, comment le lire, et ce qu'on
  doit y voir si la simulation est juste.
- La simulation garde ses 2 048 derniers pas dans un historique, que porte
  chaque instantané. Les graphiques et la trace y prennent chaque pas, même
  si les instantanés arrivent à intervalle irrégulier. Si plus de 2 048 pas
  séparent deux instantanés, à très petit pas et grande vitesse, les pas
  intermédiaires manquent aux graphiques.
- La trace couvre les 2 dernières secondes, ou les 2 048 derniers pas si le
  pas est sous 1 ms.
- Une réinitialisation vide les graphiques.
