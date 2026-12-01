<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="fr">
<context>
    <name>QChainPendulumPanel</name>
    <message>
        <source>Show the trace</source>
        <translation>Montrer la trace</translation>
    </message>
    <message>
        <source>Trajectories of all nodes</source>
        <translation>Trajectoires de tous les nœuds</translation>
    </message>
    <message>
        <source>Energies</source>
        <translation>Énergies</translation>
    </message>
    <message>
        <source>Energy drift ΔE/E₀</source>
        <translation>Dérive de l&apos;énergie ΔE/E₀</translation>
    </message>
    <message>
        <source>Phase space θ₁–ω₁</source>
        <translation>Espace des phases θ₁–ω₁</translation>
    </message>
    <message>
        <source>Kinetic Ec</source>
        <translation>Cinétique Ec</translation>
    </message>
    <message>
        <source>Potential Ep</source>
        <translation>Potentielle Ep</translation>
    </message>
    <message>
        <source>Total E</source>
        <translation>Totale E</translation>
    </message>
    <message>
        <source>Kinetic energy Ec, potential energy Ep and their sum E, the total, since the last reset.
Ec and Ep trade places as the chain swings: Ep peaks when the nodes are high, Ec when they move fast.
Without damping, E should stay flat; with damping, it should only go down. A change of g makes it jump.</source>
        <translation>Énergie cinétique Ec, énergie potentielle Ep et leur somme E, l&apos;énergie totale, depuis la dernière réinitialisation.
Ec et Ep s&apos;échangent au fil du mouvement : Ep culmine quand les nœuds sont hauts, Ec quand ils vont vite.
Sans amortissement, E devrait rester plate ; avec amortissement, elle ne devrait que baisser. Un changement de g la fait sauter.</translation>
    </message>
    <message>
        <source>Relative drift of the total energy, (E − E₀)/E₀, since the last reset.
0.01 means 1 % of energy gained. Without damping, it measures the error of the integrator alone: a change of g does not count.
It should stay close to 0: with the starting settings and Runge-Kutta 4, under 10⁻⁴ for the first 30 s; with either Euler method, over 0.1 within 10 s. With damping, it goes negative.</source>
        <translation>Dérive relative de l&apos;énergie totale, (E − E₀)/E₀, depuis la dernière réinitialisation.
0,01 veut dire 1 % d&apos;énergie gagnée. Sans amortissement, elle mesure la seule erreur de l&apos;intégrateur : un changement de g n&apos;y compte pas.
Elle devrait rester près de 0 : aux réglages de départ, sous 10⁻⁴ pendant les 30 premières secondes avec Runge-Kutta 4 ; au-delà de 0,1 en moins de 10 s avec l&apos;une ou l&apos;autre méthode d&apos;Euler. Avec amortissement, elle devient négative.</translation>
    </message>
    <message>
        <source>Angle θ₁ and angular velocity ω₁ of the first rod, over the last {0:g} simulated seconds: one point per step.
The point turns clockwise; θ₁ reaches its extremes where ω₁ crosses 0, as the rod turns back. If the rod goes over the top, θ₁ grows past π: the angle is never brought back.
With one node and no damping, the curve should close on itself, an ellipse at small angles; with damping, it spirals in towards rest; with explicit Euler, it spirals out. With two nodes or more, it never repeats.
The trace of the view follows the traced node over {1:g} s.</source>
        <translation>Angle θ₁ et vitesse angulaire ω₁ de la première tige, sur les {0:g} dernières secondes simulées : un point par pas.
Le point tourne dans le sens horaire ; θ₁ atteint ses extrêmes là où ω₁ passe par 0, quand la tige rebrousse chemin. Si la tige passe par-dessus le pivot, θ₁ dépasse π : l&apos;angle n&apos;est jamais ramené.
Avec un seul nœud et sans amortissement, la courbe devrait se refermer sur elle-même, en ellipse aux petits angles ; avec amortissement, elle s&apos;enroule vers le repos ; avec Euler explicite, elle s&apos;en éloigne en spirale. Dès deux nœuds, elle ne se répète jamais.
La trace de la vue suit le nœud suivi sur {1:g} s.</translation>
    </message>
    <message>
        <source>N-node pendulum</source>
        <translation>Pendule à N nœuds</translation>
    </message>
    <message>
        <source>N-node pendulum: a chain of masses joined by rigid rods</source>
        <translation>Pendule à N nœuds : une chaîne de masses reliées par des tiges rigides</translation>
    </message>
    <message>
        <source>Watch chaos appear, and whether the energy is conserved, depending on the integrator and the time step.</source>
        <translation>Observer l&apos;apparition du chaos, et si l&apos;énergie se conserve, selon l&apos;intégrateur et le pas de temps.</translation>
    </message>
    <message>
        <source>Integration</source>
        <translation>Intégration</translation>
    </message>
    <message>
        <source>Explicit Euler</source>
        <translation>Euler explicite</translation>
    </message>
    <message>
        <source>Semi-implicit Euler</source>
        <translation>Euler semi-implicite</translation>
    </message>
    <message>
        <source>Runge-Kutta 4</source>
        <translation>Runge-Kutta 4</translation>
    </message>
    <message>
        <source>Integrator</source>
        <translation>Intégrateur</translation>
    </message>
    <message>
        <source>Time step dt</source>
        <translation>Pas de temps dt</translation>
    </message>
    <message>
        <source>Parameters</source>
        <translation>Paramètres</translation>
    </message>
    <message>
        <source>Nodes N</source>
        <translation>Nœuds N</translation>
    </message>
    <message>
        <source>Length ℓ</source>
        <translation>Longueur ℓ</translation>
    </message>
    <message>
        <source>Mass m</source>
        <translation>Masse m</translation>
    </message>
    <message>
        <source>Initial angle θ₀</source>
        <translation>Angle initial θ₀</translation>
    </message>
    <message>
        <source>Gravity g</source>
        <translation>Gravité g</translation>
    </message>
    <message>
        <source>Damping b</source>
        <translation>Amortissement b</translation>
    </message>
    <message>
        <source>While running, the greyed settings are locked: changing them resets the simulation.</source>
        <translation>En marche, les réglages grisés sont verrouillés : les changer réinitialise la simulation.</translation>
    </message>
    <message>
        <source>Changing it resets the simulation.</source>
        <translation>Le changer réinitialise la simulation.</translation>
    </message>
    <message>
        <source>Applies at the next step, without resetting the simulation.</source>
        <translation>S&apos;applique au pas suivant, sans réinitialiser la simulation.</translation>
    </message>
    <message>
        <source>Display</source>
        <translation>Affichage</translation>
    </message>
    <message>
        <source>Clear the trace</source>
        <translation>Effacer la trace</translation>
    </message>
    <message>
        <source>Traced node</source>
        <translation>Nœud suivi</translation>
    </message>
    <message>
        <source>Pendulum transparency</source>
        <translation>Transparence du pendule</translation>
    </message>
    <message>
        <source>How the motion advances from one step to the next: explicit Euler, semi-implicit Euler or Runge-Kutta 4. The drift plot shows how well each one keeps the energy. {0}</source>
        <translation>La façon dont le mouvement avance d&apos;un pas au suivant : Euler explicite, Euler semi-implicite ou Runge-Kutta 4. Le graphique de la dérive montre comment chacun conserve l&apos;énergie. {0}</translation>
    </message>
    <message>
        <source>Simulated time between two steps. A smaller step is more accurate, and needs more steps per simulated second. {0}</source>
        <translation>Temps simulé entre deux pas. Un pas plus petit est plus précis, et demande plus de pas par seconde simulée. {0}</translation>
    </message>
    <message>
        <source>Number of masses in the chain, each hanging from the previous one by a rigid rod without mass. {0}</source>
        <translation>Nombre de masses de la chaîne, chacune suspendue à la précédente par une tige rigide sans masse. {0}</translation>
    </message>
    <message>
        <source>Length of each rod. {0}</source>
        <translation>Longueur de chaque tige. {0}</translation>
    </message>
    <message>
        <source>Mass of each node. {0}</source>
        <translation>Masse de chaque nœud. {0}</translation>
    </message>
    <message>
        <source>Starting angle of every rod from the vertical: the chain starts straight and at rest. {0}</source>
        <translation>Angle de départ de chaque tige par rapport à la verticale : la chaîne part droite et au repos. {0}</translation>
    </message>
    <message>
        <source>Acceleration of gravity. {0}</source>
        <translation>Accélération de la pesanteur. {0}</translation>
    </message>
    <message>
        <source>Viscous friction on each mass, a force −b·v opposed to its velocity. Without damping, the energy should stay constant. {0}</source>
        <translation>Frottement visqueux sur chaque masse, une force −b·v opposée à sa vitesse. Sans amortissement, l&apos;énergie devrait rester constante. {0}</translation>
    </message>
    <message>
        <source>Draws the path of the traced node over the last {0:g} simulated seconds.</source>
        <translation>Dessine le chemin du nœud suivi sur les {0:g} dernières secondes simulées.</translation>
    </message>
    <message>
        <source>The node whose path the trace draws, counted from the pivot. At the end, the last node, even when N changes.</source>
        <translation>Le nœud dont la trace dessine le chemin, compté depuis le pivot. Au bout, le dernier nœud, même quand N change.</translation>
    </message>
    <message>
        <source>Erases the trace; the next steps draw it again.</source>
        <translation>Efface la trace ; les pas suivants la redessinent.</translation>
    </message>
    <message>
        <source>Also draws the path of every other node over the same {0:g} s, in muted colours, under that of the traced node, which keeps its colour. Only while the trace is shown.</source>
        <translation>Dessine aussi la trajectoire de chacun des autres nœuds, sur les mêmes {0:g} s, en teintes atténuées, sous celle du nœud suivi, qui garde sa couleur. Seulement quand la trace est montrée.</translation>
    </message>
    <message>
        <source>Fades the rods and the masses, from 0 %, opaque, to 100 %, invisible, to watch the paths alone. The pivot and the traces do not change.</source>
        <translation>Estompe les tiges et les masses, de 0 %, opaques, à 100 %, invisibles, pour ne regarder que les trajectoires. Le pivot et les traces ne changent pas.</translation>
    </message>
    <message>
        <source>Time step</source>
        <translation>Pas de temps</translation>
    </message>
    <message>
        <source>Nodes</source>
        <translation>Nœuds</translation>
    </message>
    <message>
        <source>Length</source>
        <translation>Longueur</translation>
    </message>
    <message>
        <source>Mass</source>
        <translation>Masse</translation>
    </message>
    <message>
        <source>Initial angle</source>
        <translation>Angle initial</translation>
    </message>
    <message>
        <source>Gravity</source>
        <translation>Gravité</translation>
    </message>
    <message>
        <source>Damping</source>
        <translation>Amortissement</translation>
    </message>
    <message>
        <source>Trace cleared</source>
        <translation>Trace effacée</translation>
    </message>
</context>
</TS>
