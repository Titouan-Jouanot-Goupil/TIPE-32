"""
Asservissement de la turbine
"""
import math as m

# Debit
import matplotlib.pyplot as plt
import numpy as np
import time
import threading
import queue

# Communication PC-Arduino
import serial
import struct

"""
Mark page:
3  : Type variable
11 : Read, write série
14 : Opération de cast
15 : Tension entrée max
20 : Caracteristiques Teensy
21 : Communication Arduino
23 : Communication Python
25 : Décoder
30 : Communication avancée
39 : Warning Timer
43 : Description différents composants
47 : Utilisation capteur position
"""


def shift(arr: np.array, new_value):
    """
    Permet de décaler toutes les valeurs d'une array vers la gauche et d'ajouter une valeur à la fin
    """
    n, = arr.shape
    for i in range(n - 1):
        arr[i] = arr[i + 1]
    arr[n - 1] = new_value


def calculs(q):
    """
    Fonction exécutée dans un thread différent
    pour effectuer les calculs et l'affichage de courbes
    sans empecher la récupération de données
    """
    while q.empty():
        continue
    nb, ma_serie, wc = q.get()
    time_list_points = np.linspace(0, 1, nb)  # Init de la liste de temps
    points_list = np.zeros(nb)  # Init de la liste de valeurs

    # Thread time liste
    time_list_thread = np.linspace(0, 1, nb)

    # Values listes
    w_list = np.zeros(nb)
    theta_list = np.zeros(nb)

    # Epsilon
    last_epsilon = 0
    epsilon = 0

    # Valeurs correcteur
    gain = 5  # SI
    tau = 0.028  # s

    # Theta init = 0 (theta limite tel que debit = 0)
    theta_correcteur = 0

    def calc_derivee(xa, xb, ya, yb):
        return (yb - ya) / (xb - xa)

    def calc_apparent_derivee(x_list, y_list):
        n = len(x_list)
        assert len(y_list) == n, "Les listes ne sont pas de la même taille !"
        sum = 0
        for i in range(1, n):
            xa, xb, ya, yb = x_list[i - 1], x_list[i], y_list[i - 1], y_list[i]
            sum += calc_derivee(xa, xb, ya, yb)
        return sum / n

    def normal_correcteur_proportionnel_integral(yn, entree, delta_entree, gain, tau, dt):
        return yn + gain / tau * entree * dt + gain * delta_entree

    # Affichage
    plt.ion()  # Mode interactif
    fig_theta, ax_theta = plt.subplots()
    fig_w, ax_w = plt.subplots()


    last_time = time.time()
    while True:
        if not q.empty():
            time_list_points, points_list = q.get()

        # Mise à jour de la liste de temps du thread
        current_time = time.time()
        dt = current_time - last_time
        shift(time_list_thread, time_list_thread[-1] + dt)
        last_time = current_time

        points_list = [abs(e) for e in points_list]
        # Calcul de la vitesse de rotation
        deri_steps = calc_apparent_derivee(time_list_points[-5:], points_list[-5:])
        # 4000 top par tour pour le codeur incremental
        vitesse_tour = deri_steps / 4000  # vitesse de rotation en tour par seconde

        # Vitesse de rotation
        w = abs(vitesse_tour * 2 * m.pi)  # en rad/s > 0
        shift(w_list, w)

        # Epsilon
        epsilon = wc - w
        delta_epsilon = epsilon - last_epsilon
        last_epsilon = epsilon

        # Theta consigne
        theta_correcteur = normal_correcteur_proportionnel_integral(theta_correcteur, epsilon,
                                                                    delta_epsilon, tau, gain, dt)
        theta_moteur = theta_correcteur * 50
        shift(theta_list, theta_moteur)

        # Envoit des données
        data = struct.pack('f', theta_moteur)
        ma_serie.write(data)

        text = ""
        for i in range(nb):
            tempsi = time_list_thread[i]
            thetai = theta_list[i]
            vitessei = w_list[i]
            text += f"{tempsi};{thetai};{vitessei}\n"
        text = text[:-1]
        with open("./listes", "w", encoding="UTF-8") as file:
            file.write(text)

        # Afficher angle de rotation par rapport au début de l'asservissement
        ax_theta.clear()  # Efface le graphique actuel
        ax_theta.plot(time_list_thread, theta_list, label="Angle en fonction du temps")
        ax_theta.set_xlim(time_list_thread[0], time_list_thread[-1])

        # Afficher vitesse de rotation
        ax_w.clear()
        ax_w.plot(time_list_thread, w_list, label="Vitesse rotation en fonction du temps")
        ax_theta.set_xlim(time_list_thread[0], time_list_thread[-1])

        # Permettre l'affichage des données
        plt.legend()
        plt.pause(0.1)


def make_serie(port: str, bauds: int) -> serial.Serial:
    new_serie = serial.Serial(port, bauds)
    time.sleep(2)
    new_serie.reset_input_buffer()
    time.sleep(0.5)
    return new_serie


def start_card(serie: serial.Serial):
    serie.write(bytes("y", "UTF-8"))


def main(nb: int, port: str, baud: int, data_type: str, wc: float):
    """
    nb = Nombre points
    time_size = Taille fenêtre d'observation en seconde
    port = Port USB par lequel se fait la liaison série
    baud = Fréquence de communication

    data_type = Type de données envoyées par l'arduino
    (int, unsigned short, lien : https://docs.python.org/3/library/struct.html)

    wc = vitesse de rotation consigne en radians / s
    """

    lien_data_type_other = {
        "unsigned short": ("H", 2),
        "int": ("i", 4),
    }
    assert data_type in lien_data_type_other, "Mauvais type de données renseigné"
    data_size = lien_data_type_other[data_type][1]
    data_format = lien_data_type_other[data_type][0]

    time_list_points = np.linspace(0, 1, nb)  # Init de la liste de temps
    points_list = np.zeros(nb)  # Init de la liste de valeurs

    # Création de la queue pour communiquer entre les threads
    q = queue.Queue()

    # Démarre le thread d'affichage
    plot_thread = threading.Thread(target=calculs, args=(q,))
    plot_thread.daemon = True  # Pour terminer le thread quand le programme se termine
    plot_thread.start()

    # Pour lancer la communication entre le PC et la carte
    ma_serie = make_serie(port, baud)
    start_card(ma_serie)

    # Initialisation du thread d'affichage
    q.put((nb, ma_serie, wc))
    time.sleep(1)

    last_time = time.time()
    while True:
        # Données reçues
        tension_brut = ma_serie.read(data_size)  # tension : 4 octet (uint32)
        tension_net, = struct.unpack(data_format, tension_brut)  # decoder tension
        shift(points_list, tension_net)

        # Mise à jour de la fenetre des temps (abscisses)
        current_time = time.time()
        dt = current_time - last_time
        shift(time_list_points, time_list_points[-1] + dt)
        last_time = current_time

        # Envoie les données mises à jour dans la queue
        if not q.empty():
            q.get()
        q.put((time_list_points, points_list))


if __name__ == '__main__':
    main(1000, "COM6", 9600, "int", 10)
