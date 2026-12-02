from information import Information

class Parametre[T]:
    def __init__(self, info : Information, valeur_initiale : T, maximum : T | None, minimum : T | None):
        self.__info = info
        self.__valeur : T | None = valeur_initiale
        self.__valeur_initiale : T | None = valeur_initiale
        self.__maximum : T | None = maximum
        self.__minimum : T | None = minimum
        self.__actif : bool = True

    def reset(self) -> None:
        self.__valeur = self.__valeur_initiale
        self.__actif = True