import socket
import msvcrt
import time
import select
import threading
from datetime import datetime

HOST = "192.168.17.50"
PORT = 80
BUFFER = 4096
Erreur = False
FPRRemoteOn = False
EtatGroupe = 5
NumeroBouton = 0
DUREE_DEMARRAGE = 5
DUREE_REFROIDISSEMENT = 60
date_action = time.time()
Joy1 = 1000
Joy2 = 1000

def extraire_argument(req: str) ->str:
    if '=' not in req:
        return None  # FPS, FPR, etc.

    apres_egal = req.split('=', 1)[1]
    chiffres = ""
    for c in apres_egal:
        if '0' <= c <= '9':
            chiffres += c
        else:
            break  # premier caractère hors 0..9 -> on coupe, on jette le reste

    if not chiffres:
        return None
    return chiffres

def traiter_requete(req: str) -> str:
    global Erreur
    global FPRRemoteOn
    global EtatGroupe
    global NumeroBouton
    global date_action
    global Joy1
    global Joy2
    
    req = req.strip()
    # print(f"RX: {req}", flush=True)       # l'affichage défilant consomme de la mémoire
    #FPS
    if 'FPS' in req :
        if 'key=' in req :
            Erreur = False
            NumeroBouton = 0
            
        if Erreur :
            if NumeroBouton == 1 :
                return 'FPS anz=1 page=1 error=111 '
            elif NumeroBouton == 2 :
                return 'FPS anz=1 page=1 error=300 '
                
        else :
            return 'FPS anz=0 '
    
    if 'FPR remote=on' in req :
        FPRRemoteOn = True
        return 'FPR remote=on'

    if 'FPR remote=off' in req :
        FPRRemoteOn = False
        return 'FPR remote=off'

    if 'FPR' in req :
        if FPRRemoteOn :
            return 'FPR remote=on'
        else :
            return 'FPR remote=off'
            
    if 'FPV read_gps_state1' in req :
        return 'FPV read_gps_state1=3'
        
    if 'FPV read_gps_speed1' in req :
        return 'FPV read_gps_speed1=3'
        
    if 'FPV read_gps_direction1' in req :
        return 'FPV read_gps_direction1=3'
        
    if 'FPV fpfu1_read_motor_speed_ist' in req :
        return 'FPV fpfu1_read_motor_speed_ist=' + str((Joy1*2)-1000)
        
    if 'FPV fpfu2_read_motor_speed_ist' in req :
        return 'FPV fpfu2_read_motor_speed_ist=' + str((Joy2*2)-1000)
        
    if 'FPV fpfu1_read_power' in req :
        return 'FPV fpfu1_read_power=3'
            
    if 'FPV fpfu2_read_power' in req :
        return 'FPV fpfu2_read_power=3'
        
    if 'FPC gen1_onoff=on' in req :
        EtatGroupe = 1  # démarrage
        date_action = time.time()
        return 'FPC gen1_onoff=on'
        
    if 'FPC gen1_onoff=off' in req :
        EtatGroupe = 5  # refroidissement
        date_action = time.time()
        return 'FPC gen1_onoff=off'
        
    if 'FPC gen1' in req :
        Ch = 'FPC gen1_status=' + str(EtatGroupe) + ' _u=480 _i='
        if EtatGroupe == 3 :
            Ch = Ch + '4000'
        else :
            Ch = Ch + '0000'
            
        return Ch
          
    if 'FPC joy1,1' in req :
        val = extraire_argument(req)
        if val != None :
            Joy1 = int(val)
        return req
        
    if 'FPC joy1,2' in req :
        val = extraire_argument(req)
        if val != None :
            Joy2 = int(val)
        return req
        
    if 'FPC drv1' in req :      # abs() car un nombre négatif à une puissance non entière donne un complexe!
        return 'FPC drv1_rpm='+ str(Joy1-1000) + ' drv1_power=' + str( ( abs(Joy1-1000) /84) ** 3.6)
        
    if 'FPC drv2' in req :
        return 'FPC drv2_rpm='+ str(Joy2-1000) + ' drv2_power=' + str( ( abs(Joy2-1000) /84) ** 3.6)
    
    if 'FPC gps1' in req :
        return "FPC gps1_lon=001°25,36'W gps1_lat=48°25,03'N gps1_dir=94 gps1_speed=23"
    
    return f"OK:{req}"
    
# machine d'états du groupe. Simule la mise en marche et l'arrêt
def machine_etat_groupe() :
    global EtatGroupe
    global date_action    

    if EtatGroupe == 1 :    # démarré?
        if time.time() > date_action + DUREE_DEMARRAGE :
            EtatGroupe = 3  # en régulation
            
    if EtatGroupe == 6 :    # en refroidissement ?
        if time.time() > date_action + DUREE_REFROIDISSEMENT :
            EtatGroupe = 7  # refroidi. Il sera arrêté par la timonerie

# Flag pour arrêter proprement depuis le thread clavier
stop_demande = threading.Event()

def thread_clavier():
    """Tourne à part, ne bloque jamais la boucle réseau."""
    import msvcrt
    while not stop_demande.is_set():
        if msvcrt.kbhit():
            touche = msvcrt.getwch()
            # Mets ici ton traitement de touche actuel
            # ex: if touche == 'q': stop_demande.set()
            print(f"Touche: {touche!r}", flush=True)
        time.sleep(0.05)

def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", 80))  # mets ton port actuel
    srv.listen(1)
    print("En attente de connexion C3Cockpit - Passerelle", flush=True)

    # Lance le clavier une fois, pas dans la boucle
    threading.Thread(target=thread_clavier, daemon=True).start()

    while not stop_demande.is_set():
        try:
            conn, addr = srv.accept()
        except OSError:
            break

        print(f"Connecté: {addr}", flush=True)

        # IMPORTANT : pas de settimeout() sur conn
        # Bloquant pur, le timeout est géré par select() en dessous
        conn.setblocking(True)

        try:
            while not stop_demande.is_set():
                # 1. On attend des données, max 100 ms, sans bloquer
                r, _, _ = select.select([conn], [], [], 0.1)

                if r:
                    try:
                        data = conn.recv(4096)
                    except (ConnectionResetError, ConnectionAbortedError):
                        print("Déconnecté (reset)", flush=True)
                        break

                    if not data:
                        print("Déconnecté (fermeture propre)", flush=True)
                        break

                    # 2. Traitement + réponse, sans timeout sur le send
                    # Si la passerelle ne lit pas, sendall() va attendre,
                    # mais il ne va plus lever socket.timeout à 1.0s
                    # et tuer la connexion
                    for ligne in data.decode(errors="ignore").splitlines():
                        ligne = ligne.strip()
                        if not ligne:
                            continue
                        rep = traiter_requete(ligne)
                        if rep:
                            if isinstance(rep, bytes):
                                conn.sendall(rep + b"\r\n")
                            else:
                                conn.sendall((rep + "\r\n").encode())

                # 3. Travail périodique, même quand il n'y a pas de données
                # C'est ici que tu appelais machine_etat_groupe()
                machine_etat_groupe()

        except (ConnectionResetError, ConnectionAbortedError):
            print("Déconnecté", flush=True)
        except KeyboardInterrupt:
            stop_demande.set()
        finally:
            try:
                conn.close()
            except Exception:
                pass
            print("Connexion fermée, retour en accept()", flush=True)

    srv.close()

if __name__ == "__main__":
    main()