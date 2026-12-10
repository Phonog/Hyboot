import time
import can
import threading
import queue
from datetime import datetime
import msvcrt
import usb.core

BITRATE = 125000

GAUCHE = 0
DROIT = 1
LocalBabord = False
LocalTribord = False
VITESSE_AU_FOND = 62

GPSactif = True
ERREUR_GYRO = False
PERIODE_EMISSION_VERINS = 0.1  # s
PERIODE_EMISSION_BATTERIE = 0.3  # s

ID_BARRE_GAUCHE = 0x64
ID_BARRE_DROITE = 0x65

barre_gauche = 0
barre_droite = 0
position_gauche = 0
position_droite = 0
courant_batterie = 108  # A
temperature_batterie = 25
disjoncteur_ok = True
limite_courant_decharge = 200
soc = 50  # %

#Version 5 : changement mode d'adressage des canable car ils n'ont pas de numéro de série usb permettant de les distinguer

# ============================================================
# COUCHE CAN - CANable v1.0 candle
# Pas de serial USB, on distingue par le CHEMIN de port physique.
# address=36/35 = dynamique, à ignorer.
# port_numbers=(4, 3) = stable tant que tu ne changes pas de port.
# NE CHANGE PLUS LES PORTS USB.
# ============================================================
PORT_CANABLE_CANGAROO = (4, 2)
PORT_CANABLE_SIMULATEUR = (4, 3)

def lister_canable():
    devs = list(usb.core.find(find_all=True, idVendor=0x1D50, idProduct=0x606F))
    print(f"{len(devs)} CANable trouvé(s) :")
    for i, d in enumerate(devs):
        print(f"  index={i}  bus={d.bus}  address={d.address} (dynamique)  ports={tuple(d.port_numbers)}")
    return devs

def ouvrir_bus():
    devs = lister_canable()

    if not devs:
        raise RuntimeError("Aucun CANable trouvé. Vérifie le branchement USB.")

    index_cible = None
    for i, d in enumerate(devs):
        if tuple(d.port_numbers) == PORT_CANABLE_SIMULATEUR:
            index_cible = i
            break

    if index_cible is None:
        raise RuntimeError(
            f"CANable simulateur ports={PORT_CANABLE_SIMULATEUR} introuvable. "
            f"Ports vus : {[tuple(d.port_numbers) for d in devs]}. "
            "Tu as changé de port USB ?"
        )

    # PAS DE FALLBACK sur l'autre CANable.
    try:
        bus = can.Bus(
            interface='gs_usb',
            channel=index_cible,
            bitrate=BITRATE,
            receive_own_messages=False
        )
        print(f"Connecté sur CANable simulateur : ports={PORT_CANABLE_SIMULATEUR} index={index_cible}")
        return bus, index_cible
    except Exception as e:
        raise RuntimeError(
            f"Impossible d'ouvrir le CANable simulateur "
            f"ports={PORT_CANABLE_SIMULATEUR} index={index_cible} : {e}"
        )
        
class InterfaceCAN:
    def __init__(self):
        self.bus, self.canal = ouvrir_bus()
        self._tx_queue = queue.Queue()
        self._stop = False
        self.envoyees = 0
        self.perdues = 0
        self._thread_tx = threading.Thread(target=self._boucle_tx, daemon=True)
        self._thread_tx.start()
        self.pic_max = 0

    def _boucle_tx(self):
        # Un seul émetteur, jamais 2 send() collés
        while not self._stop:
            try:
                msg = self._tx_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                self.bus.send(msg, timeout=0.1)
                self.envoyees += 1
                q = self._tx_queue.qsize()
                if q > self.pic_max:
                    self.pic_max = q
                    
            except Exception as e:
                self.perdues += 1
#                print(f"PERDUE 0x{msg.arbitration_id:03X} à {time.time():.3f} | queue={self._tx_queue.qsize()} | envoyees={self.envoyees} perdues={self.perdues} | {e}")
                print(f"PERDUE 0x{msg.arbitration_id:03X} à {datetime.now().strftime('%H:%M:%S.%f')[:-3]} | queue={self._tx_queue.qsize()} | envoyees={self.envoyees} perdues={self.perdues} | {e}")
            # Délai inter-trame pour le candleLight
            # 10ms = marge pour 125k, c'est lui qui faisait perdre les gauches
            time.sleep(0.005)

    def envoyer_slcan(self, commande: str):
        # NE BLOQUE PLUS : on met juste dans la file
        commande = commande.strip()
        id_can = int(commande[1:4], 16)
        dlc = int(commande[4])
        data_hex = commande[5:5 + 2 * dlc]
        data = bytes.fromhex(data_hex) if dlc > 0 else b''
        msg = can.Message(arbitration_id=id_can, data=data, is_extended_id=False)
        self._tx_queue.put(msg)

    def recevoir(self):
        # UN SEUL recv par tour, pas de drain complet
        # sinon recevoir() affame l'émission quand le bus est chargé
        trames = []
        msg = self.bus.recv(timeout=0.001)
        if msg is not None:
            trames.append((msg.arbitration_id, msg.dlc, msg.data.hex().upper()))
        return trames

    def fermer(self):
        self._stop = True
        self._thread_tx.join(timeout=0.5)  # laisse finir le send() en cours
        self.bus.shutdown()

def emission_verin(sortie, bord):
    if bord == GAUCHE :
        commande = 'T0686'    # id = 0x68, DLC = 6
        pos = f"{position_gauche & 0xFFFF:04X}"
    else :
        commande = 'T0696'
        pos = f"{position_droite & 0xFFFF:04X}"

    commande = commande + pos[2:]+pos[:2]   # poids faible en premier

    commande = commande + '000000'

    if bord == GAUCHE :
        if LocalBabord :
            commande = commande + '01'
        else :
            commande = commande + '00'            
    else :
        if LocalTribord :
            commande = commande + '01'
        else :
            commande = commande + '00'            
    commande = commande + '\r'

    sortie.envoyer_slcan(commande)
    #print(commande)
    
def emission_batterie(sortie):
    global temperature_batterie, disjoncteur_ok, limite_courant_decharge, courant_batterie, soc

    commande = 'T0B48'
    if disjoncteur_ok:
        commande = commande + '0100E001'
    else:
        commande = commande + '0000E001'
    chaine = f"{(courant_batterie * 10) & 0xFFFF:04X}"
    commande = commande + chaine[2:] + chaine[:2]
    commande = commande + f"{temperature_batterie & 0xFF:02X}"
    commande = commande + f"{(soc * 2) & 0xFF:02X}"
    commande = commande + '\r'
    sortie.envoyer_slcan(commande)

    commande = 'T0B580000'
    chaine = f"{limite_courant_decharge & 0xFFFF:04X}"
    commande = commande + chaine[2:] + chaine[:2]
    commande = commande + '007d007d'
    commande = commande + '\r'
    sortie.envoyer_slcan(commande)

def int_signe(hex_str: str, bits: int) -> int:
    val = int(hex_str, 16)
    if val & (1 << (bits - 1)):
        val -= 1 << bits
    return val

def main():
    global position_gauche, position_droite, barre_gauche, barre_droite, LocalBabord, LocalTribord
    print ("*** SIMULATEUR ENVIRONNEMENT HYBOOT ***")
    print(f"Démarrage CANable candle à {datetime.now().strftime('%H:%M:%S.%f')[:-3]} - Ctrl+C pour arrêter")
    print("Presser A pour bâbord local on/off, Z pour tribord local, on/off")
    try:
        can_if = InterfaceCAN()
    except Exception as e:
        print(f"Impossible d'ouvrir l'interface: {e}")
        print("Si Cangaroo tourne déjà, branche le 2ème CANable et relance.")
        return

    date_verins = time.time() + PERIODE_EMISSION_VERINS
    date_batterie = time.time() + PERIODE_EMISSION_BATTERIE
    date_affichage = time.time() + 300.0
    
    try:
        while True:
            for (id, long, donnees) in can_if.recevoir():
                if (id > 0) and (long > 0):
                    if id == ID_BARRE_GAUCHE:
                        barre_gauche = int_signe(donnees[2:4] + donnees[0:2], 16)
                    if id == ID_BARRE_DROITE:
                        barre_droite = int_signe(donnees[2:4] + donnees[0:2], 16)

            if time.time() > date_verins:
#                date_verins += PERIODE_EMISSION_VERINS
                date_verins = time.time() + PERIODE_EMISSION_VERINS
                dif = barre_gauche - position_gauche
                dif = max(-20, min(20, dif))
                position_gauche += dif
                dif = barre_droite - position_droite
                dif = max(-20, min(20, dif))
                position_droite += dif
                emission_verin(can_if, DROIT)
                emission_verin(can_if, GAUCHE)

            if time.time() > date_batterie:
#                date_batterie = time.time() + PERIODE_EMISSION_BATTERIE
                date_batterie += PERIODE_EMISSION_BATTERIE
                emission_batterie(can_if)
    
            if time.time() > date_affichage:
                date_affichage = time.time() + 300.0
             #   print(f"queue={can_if._tx_queue.qsize()} pic_max={can_if.pic_max} envoyees={can_if.envoyees} perdues={can_if.perdues}")
                
            time.sleep(0.01)
            # traitement du bouton déclenchant l'erreur A ou Z           
            if msvcrt.kbhit():
                touche = msvcrt.getwch()  # getwch et pas getch
                print(f"code brut: {repr(touche)} ord={ord(touche)}") # pour debug
                touche = touche.lower()    
                
                if touche == 'a':
                    LocalBabord = not LocalBabord
                elif touche == 'z':
                    LocalTribord = not LocalTribord

    except KeyboardInterrupt:
        print("\nArrêt demandé.")
    finally:
        can_if.fermer()
        print("Interface fermée.")

if __name__ == "__main__":
    main()
    