# ⚡ PiSprinter - Testeur Réseau Autonome (Clone NetAlly LinkSprinter)

[![Raspberry Pi](https://img.shields.io/badge/Hardware-Raspberry%20Pi%203B-c51a4a?logo=raspberry-pi&logoColor=white)](https://www.raspberrypi.com/)
[![OS](https://img.shields.io/badge/OS-Debian%2012%2F13%20%7C%20RPi%20OS-a80030?logo=debian&logoColor=white)](https://www.debian.org/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Wi-Fi AP](https://img.shields.io/badge/Wi--Fi-Hotspot%20Autonome-22c55e?logo=wi-fi&logoColor=white)]()

**PiSprinter** transforme un **Raspberry Pi 3 Model B v1.2** en un instrument de test réseau de terrain professionnel, répliquant les fonctionnalités clés du célèbre **NetAlly LinkSprinter**.

Il inspecte automatiquement le port Ethernet branché, écoute les trames **LLDP / CDP (Cisco)**, teste la liaison, analyse la santé du câble, obtient un bail DHCP, ping la passerelle, et diffuse tous les résultats en direct sur une **interface Web mobile via son propre réseau Wi-Fi autonome** avec portail captif.

---

## 📱 Aperçu de l'Interface Utilisateur

<div align="center">
  <img src="docs/images/dashboard_mockup.svg" alt="Aperçu PiSprinter sur Smartphone" width="380"/>
</div>

---

## 🎯 Fonctionnalités Principales

| Fonctionnalité | Description |
| :--- | :--- |
| **🏢 Découverte Switch** | Écoute passive **LLDP** (IEEE 802.1AB), **LLDP-MED** et **CDP** (Cisco Discovery Protocol). |
| **🏷️ Nom & Modèle** | Nom d'hôte du switch (`SysName` / `Device ID`), modèle matériel et version de firmware. |
| **🔌 Numéro de Port** | Identification précise du port (ex: `Gi1/0/24`, `Port 12`) et description du port. |
| **🏷️ VLAN Data** | Détection automatique du VLAN natif / accès (802.1Q PVID). |
| **📞 VLAN Vocal** | Identification du VLAN Voix / ToIP (via politiques LLDP-MED Voice ou TLV Cisco VoIP). |
| **🏷️ VLANs Taggués (Trunk)** | **Détection des VLANs taggués :** extrait tous les VLANs taggués annoncés en 802.1Q par le switch, combiné avec un renifleur passif de trames 802.1Q en temps réel. |
| **⚡ Alimentation PoE** | Détection de la présence d'un commutateur injecteur PoE (PSE, Classe 0-4). |
| **💻 Diagnostic DHCP Complet** | Détection approfondie : **IP offerte**, **Masque**, **Serveur DHCP émetteur (ID)**, **Durée du bail**, **Passerelle**, **Serveurs DNS** et **Suffixe de domaine**. |
| **🧪 Santé du Câble** | Analyse physique des erreurs électriques (CRC, trames corrompues, faux contacts). |
| **💻 Diagnostic IP / DHCP** | Vérification de l'attribution IP, sous-réseau, passerelle par défaut et serveurs DNS. |
| **🌐 Test de Connectivité** | Ping automatique de la passerelle locale et d'un serveur Cloud (8.8.8.8). |
| **📶 Wi-Fi Hotspot Clé en main** | Point d'accès Wi-Fi autonome (`PiSprinter`) avec **Portail Captif** instantané. |
| **🛑 Bouton Arrêt Propre** | Extinction sécurisée du Raspberry Pi en un clic depuis le navigateur du smartphone. |

---

## 🔄 Chaîne de Diagnostic en 5 Étapes

<div align="center">
  <img src="docs/images/test_sequence.svg" alt="Séquence de Diagnostic 5 Étapes" width="840"/>
</div>

---

## 🏗️ Architecture du Système

<div align="center">
  <img src="docs/images/architecture.svg" alt="Architecture Système PiSprinter" width="880"/>
</div>

### Composants logiciels :
* **Moteur de découverte :** `lldpd` configuré en mode écoute multi-protocoles (LLDP, CDP, EDP, FDP).
* **Serveur Web :** Micro-framework Python `Flask` servant une API REST (`/api/status`, `/api/shutdown`) et des endpoints de portail captif (`/generate_204`, `/hotspot-detect.html`).
* **Gestionnaire Wi-Fi :** `hostapd` (point d'accès 802.11g) + `dnsmasq` (DHCP et DNS wildcard `address=/#/192.168.4.1`).
* **Services Linux :** `pisprinter-wifi.service` (IP statique wlan0 sans conflit avec NetworkManager) et `pisprinter.service` (démarrage automatique de l'application).

---

## 📂 Structure du Répertoire

```text
D:\Rasberry/
├── backend/
│   ├── app.py                      # Serveur Flask, API REST et handlers portail captif
│   └── network_detector.py         # Moteur de parsing LLDP/CDP, santé câble et IP
├── frontend/
│   ├── index.html                  # Interface mobile responsive type instrument
│   └── static/
│       ├── app.js                  # Rafraîchissement automatique temps réel & contrôles
│       └── style.css               # Thème sombre moderne et badges LED dynamiques
├── system/
│   ├── hostapd.conf                # Configuration du point d'accès Wi-Fi (SSID: PiSprinter)
│   ├── dnsmasq.conf                # Serveur DHCP clients Wi-Fi + redirection portail captif
│   ├── lldpd_default               # Activation des protocoles CDP / LLDP dans lldpd
│   ├── pisprinter-wifi.service     # Service systemd pour l'IP statique wlan0 (192.168.4.1)
│   └── pisprinter.service          # Service systemd pour le lancement de l'application au boot
├── docs/
│   ├── ARCHITECTURE.md             # Guide technique détaillé des flux et protocoles
│   ├── HARDWARE_GUIDE.md           # Alimentation (PoE, Powerbank), boîtiers et optimisations
│   ├── TROUBLESHOOTING.md          # Guide de dépannage et commandes de diagnostic
│   └── images/                     # Schémas et maquettes vectorielles (SVG)
├── install.sh                      # Script d'installation automatique en 1 clic
├── deploy.py                       # Utilitaire de synchronisation SFTP & déploiement à distance
├── remote_admin.py                 # Utilitaire d'exécution de commandes distantes sécurisées
└── README.md                       # Documentation principale
```

---

## 🚀 Guide d'Installation et Déploiement

### Option A : Déploiement Automatique à Distance (Recommandé)

Si votre Raspberry Pi 3B est connecté au réseau avec SSH activé :
1. Modifiez l'adresse IP dans [`deploy.py`](file:///d:/Rasberry/deploy.py) si nécessaire (par défaut `192.168.1.50`).
2. Lancez le déploiement depuis PowerShell :
   ```powershell
   python deploy.py
   ```
3. Le script téléverse tous les fichiers par SFTP et exécute automatiquement l'installation.

---

### Option B : Installation Manuelle sur le Pi

1. **Préparez la carte Micro-SD :**
   - Flashez **Raspberry Pi OS Lite** (64-bit ou 32-bit) avec [Raspberry Pi Imager](https://www.raspberrypi.com/software/).
   - Activez SSH et créez un utilisateur (ex: `pi`).
2. **Copiez les fichiers sur le Pi :**
   ```bash
   scp -r D:\Rasberry\* pi@<ip_du_pi>:~/pisprinter/
   ```
3. **Lancez l'installateur :**
   ```bash
   cd ~/pisprinter
   chmod +x install.sh
   sudo ./install.sh
   ```

L'installateur configure automatiquement les services `systemd`, le point d'accès Wi-Fi `PiSprinter`, l'écoute CDP/LLDP et le serveur Web sur le port 80.

---

## 📱 Mode d'Emploi sur le Terrain

1. **Allumez le Raspberry Pi :**
   - Branchez le Pi sur une batterie externe (Powerbank 5V/2.5A) ou sur un splitter PoE micro-USB.
   - Le système démarre en environ 20 secondes.
2. **Connectez votre smartphone au Wi-Fi :**
   - **Nom du réseau (SSID) :** `PiSprinter`
   - **Mot de passe :** `pisprinter`
3. **Accédez à l'interface de test :**
   - Sur la majorité des smartphones, le **portail captif s'ouvre automatiquement**.
   - Vous pouvez également ouvrir votre navigateur sur : **`http://192.168.4.1`**.
4. **Branchez le câble réseau sur `eth0` :**
   - La LED Câble passe au vert (`100 Mbps`).
   - Le switch diffuse ses annonces LLDP/CDP (entre 5 et 45 secondes).
   - L'écran affiche immédiatement : **Nom du switch**, **Port exact**, **VLAN Data**, **VLAN Voix**, **PoE**, **IP locale** et **Passerelle**.
5. **Éteindre l'appareil :**
   - Cliquez sur le bouton rouge **« ⏻ Éteindre »** en bas de l'écran.
   - Confirmez : le Pi s'éteint proprement sans risque de corrompre la carte SD.
   - Débranchez dès que la LED verte cesse de clignoter.

---

## ❓ Pourquoi la longueur exacte du câble (TDR) n'est pas mesurable ?

La mesure de longueur à distance requiert la **réflectométrie temporelle (TDR)**, un procédé physique envoyant une onde haute fréquence pour calculer l'écho à la nanoseconde près. 

Le contrôleur Ethernet du Raspberry Pi 3B (**SMSC LAN9514**) est une puce Fast Ethernet 10/100 basique dépourvue de générateur d'impulsions TDR matériel (`netlink error: PHY driver does not support cable testing`).

En contrepartie, **PiSprinter effectue un diagnostic complet de la santé électrique du câble** en surveillant les registres bas niveau du contrôleur (erreurs CRC, corruptions de trames, micro-coupures de porteuse et collisions), garantissant la détection immédiate des câbles abîmés ou mal sertis.

---

## 📚 Documentation Complémentaire

Consultez les guides détaillés dans le dossier [`docs/`](file:///d:/Rasberry/docs/) :
* 📘 [**Guide d'Architecture Système**](docs/ARCHITECTURE.md) : Détail des trames LLDP, règles NetworkManager, et flux de données.
* 🛠️ [**Guide de Dépannage**](docs/TROUBLESHOOTING.md) : Diagnostics des services, commandes `journalctl`, et astuces réseau.
* 🔋 [**Guide Matériel & Alimentation**](docs/HARDWARE_GUIDE.md) : Conseils pour splitters PoE, batteries portables et boîtiers de terrain.
