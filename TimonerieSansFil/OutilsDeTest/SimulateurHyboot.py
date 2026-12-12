import time
import select
import subprocess
import sys
import platform
import socket

# --- Config ---
LOCAL_IP = "192.168.17.80"
NOM_INTERFACE = "Ethernet"
LOCAL_PORT_TIMONERIE = 8001
LOCAL_PORT_SURVEILLANCE = 8002

BROADCAST_IP = "192.168.17.255"
PORT_TIMONERIE = 9002
PORT_SURVEILLANCE = 9003

LEN_TRAME_RX = 22
LEN_TRAME_TX = 44
LEN_SURVEILLANCE = 16

TIMEOUT_DECONNEXION = 3.0
PERIODE_ENVOI = 1.5
PERIODE_SURVEILLANCE = 0.5

TrameRepos = bytearray(LEN_TRAME_TX)
TrameActive = bytearray([0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x5D, 0x01, 0xA9, 0x00, 0x2A, 0x01, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x05, 0x00, 0x00,
    0x03, 0x01, 0x00, 0x00, 0xF4, 0x01, 0x94, 0xFF,
    0xC8, 0x00, 0x80, 0xBB, 0x80, 0x0C, 0xFA, 0x00,
    0x00, 0x01, 0x00, 0x00])
Surveillance = bytearray(LEN_SURVEILLANCE)
TrameActive[24] = 3
TrameActive[25] = 1
Connecte = False
AdresseTimonerie = "0.0.0.0"
last_rx = None
last_send_tim = 0.0
last_send_surv = 0.0

# --- 1. CONFIG IP D'ABORD, AVANT LE BIND ---
def configurer_ip_windows(ip_cible, nom_interface="Ethernet"):
    # Coupe la détection de doublon qui te mettait l'IP en Invalid
    subprocess.run(
        ["netsh", "interface", "ipv4", "set", "interface",
         f"name={nom_interface}", "dadtransmits=0"],
        capture_output=True, text=True
    )
    # Vérifie si déjà présente et Preferred
    check = subprocess.run(
        ["powershell", "-Command",
         f"Get-NetIPAddress -InterfaceAlias '{nom_interface}' -IPAddress {ip_cible} | Select-Object -ExpandProperty AddressState"],
        capture_output=True, text=True
    )
    if "Preferred" in check.stdout:
        print(f"IP {ip_cible} déjà présente en Preferred.")
        return True

    # Enlève les anciennes IP qui te gênaient (.50 / .199 / .99)
    for old in ["192.168.17.50", "192.168.17.199", "192.168.17.99"]:
        if old != ip_cible:
            subprocess.run(
                ["powershell", "-Command",
                 f"Remove-NetIPAddress -IPAddress {old} -Confirm:$false -ErrorAction SilentlyContinue"],
                capture_output=True
            )
    # Ajoute la .80 en principale avec PowerShell (plus fiable que netsh)
    result = subprocess.run(
        ["powershell", "-Command",
         f"New-NetIPAddress -InterfaceAlias '{nom_interface}' -IPAddress {ip_cible} -PrefixLength 24 -ErrorAction SilentlyContinue"],
        capture_output=True, text=True
    )
    # Attend max 2s que l'IP passe en Preferred
    for _ in range(20):
        check = subprocess.run(
            ["powershell", "-Command",
             f"Get-NetIPAddress -InterfaceAlias '{nom_interface}' -IPAddress {ip_cible} | Select-Object -ExpandProperty AddressState"],
            capture_output=True, text=True
        )
        if "Preferred" in check.stdout:
            print(f"IP {ip_cible} configurée en Preferred sur {nom_interface}")
            return True
        time.sleep(0.1)
    print(f"ERREUR: {ip_cible} n'est pas passée en Preferred. Sortie: {result.stdout} {result.stderr}")
    return False

if platform.system() == "Windows":
    ok = configurer_ip_windows(LOCAL_IP, nom_interface=NOM_INTERFACE)
    if not ok:
        print("On continue quand même, mais le bind risque d'échouer.")
else:
    print("Linux non géré ici, configure l'IP à la main.")

# --- 2. SOCKETS APRES, UNE FOIS QUE LA .80 EXISTE ---
sock_timonerie = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_timonerie.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock_timonerie.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
sock_timonerie.bind((LOCAL_IP, LOCAL_PORT_TIMONERIE))
sock_timonerie.setblocking(False)

sock_surveillance = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_surveillance.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
sock_surveillance.bind((LOCAL_IP, LOCAL_PORT_SURVEILLANCE))

print(f"Serveur UDP en écoute sur {LOCAL_IP}:{LOCAL_PORT_TIMONERIE}")
print("En attente de trames de 22 octets...")
print(f"Surveillance : {LEN_SURVEILLANCE} octets -> {BROADCAST_IP}:{PORT_SURVEILLANCE} toutes les {PERIODE_SURVEILLANCE}s")

now = time.monotonic()
last_send_tim = now
last_send_surv = now

try:
    while True:
        now = time.monotonic()
        r, _, _ = select.select([sock_timonerie], [], [], 0.05)
        if r:
            try:
                data, addr = sock_timonerie.recvfrom(1024)
            except BlockingIOError:
                data, addr = None, None
            if data is not None and len(data) == LEN_TRAME_RX:
                if not Connecte:
                    print(f"[{time.strftime('%H:%M:%S')}] Connexion timonerie : {addr[0]}")
                Connecte = True
                AdresseTimonerie = addr[0]
                last_rx = now
                sock_timonerie.sendto(TrameActive, (AdresseTimonerie, PORT_TIMONERIE))
                last_send_tim = now
        now = time.monotonic()
        if Connecte and last_rx is not None and (now - last_rx) >= TIMEOUT_DECONNEXION:
            print(f"[{time.strftime('%H:%M:%S')}] Timeout 3s, déconnexion timonerie {AdresseTimonerie}")
            Connecte = False
            AdresseTimonerie = "0.0.0.0"
        if not Connecte:
            if (now - last_send_tim) >= PERIODE_ENVOI:
                sock_timonerie.sendto(TrameRepos, (BROADCAST_IP, PORT_TIMONERIE))
                last_send_tim = now
        else:
            if (now - last_send_tim) >= PERIODE_ENVOI:
                sock_timonerie.sendto(TrameActive, (AdresseTimonerie, PORT_TIMONERIE))
                last_send_tim = now
        if (now - last_send_surv) >= PERIODE_SURVEILLANCE:
            sock_surveillance.sendto(Surveillance, (BROADCAST_IP, PORT_SURVEILLANCE))
            last_send_surv = now
except KeyboardInterrupt:
    print("\nArrêt demandé.")
finally:
    sock_timonerie.close()
    sock_surveillance.close()
    print("Sockets fermés.")
