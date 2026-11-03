# 🏛️ Architecture Technique Détaillée de PiSprinter

Ce document détaille le fonctionnement interne, la pile réseau, les choix d'architecture et les protocoles utilisés dans **PiSprinter**.

---

## 1. Vue d'Ensemble des Flux

```mermaid
flowchart TD
    subgraph "Switch Réseau"
        SW["Switch (HPE/Cisco)"] -->|Trames LLDP / CDP| ETH0["Port RJ45 (eth0)"]
        SW -->|Bail DHCP| ETH0
    end

    subgraph "Raspberry Pi 3B"
        ETH0 --> LLDPD["Démon lldpd\n(Écoute passive LLDP/CDP/EDP)"]
        ETH0 --> KERNEL["Statistiques Noyau\n(/sys/class/net/eth0/statistics)"]
        
        LLDPD -->|"lldpcli -f json show neighbors details"| DETECT["network_detector.py"]
        KERNEL -->|CRC / Frames / Carrier| DETECT
        
        DETECT --> FLASK["Serveur Web Flask\n(app.py sur port 80)"]
        
        subgraph "Pile Wi-Fi Autonome"
            NM["NetworkManager\n(wlan0 marqué UNMANAGED)"] -.->|Ignore| WLAN0["Interface wlan0\n(192.168.4.1/24)"]
            WIFI_SVC["pisprinter-wifi.service"] -->|Fixe IP statique| WLAN0
            HOSTAPD["hostapd\n(AP SSID: PiSprinter)"] --> WLAN0
            DNSMASQ["dnsmasq\n(DHCP 192.168.4.10-50 + DNS Wildcard)"] --> WLAN0
        end
        
        FLASK <-->|Portail Captif & API REST| WLAN0
    end

    subgraph "Terminal Client"
        WLAN0 -->|Wi-Fi 802.11g| PHONE["Smartphone / Tablette\n(Navigateur Web)"]
        PHONE -->|Affichage dynamique toutes les 3s| UI["Interface PiSprinter\n(HTML5 / CSS3 / JS)"]
        PHONE -->|"POST /api/shutdown"| PWR["systemctl poweroff"]
    end
```

---

## 2. Pipeline de Découverte LLDP / CDP

### Pourquoi `lldpd` ?
Sous Linux, `lldpd` est le standard de l'industrie pour la découverte réseau :
- Il est ultra-léger (< 5 Mo de RAM).
- Il écoute simultanément :
  - **LLDP** (IEEE 802.1AB standard universel)
  - **LLDP-MED** (Media Endpoint Discovery pour la téléphonie et les équipements terminaux)
  - **CDP** (Cisco Discovery Protocol versions 1 et 2)
  - **EDP** (Extreme Networks) et **FDP** (Foundry Networks).
- Il ne diffuse aucune trame par défaut si non désiré, restant en écoute totalement passive.

### Commande d'extraction :
```bash
lldpcli -f json show neighbors details
```
L'option `details` est essentielle : sans elle, `lldpcli` omet les politiques LLDP-MED (VLAN Voix), les noms de VLANs et les informations de puissance PoE.

### Mapping des données extraites :

| Champ souhaité | Source dans le JSON de `lldpcli` | Exemple (Switch Entreprise) |
| :--- | :--- | :--- |
| **Nom d'hôte Switch** | `chassis.<hostname>.name` ou clé du dictionnaire `chassis` | `SW-ACC-ETAGE1` |
| **IP Switch** | `chassis.<hostname>.mgmt-ip` | `192.168.1.254` (si diffusée) |
| **Numéro de Port** | `port.id.value` | `Gi1/0/24` |
| **Description Port** | `port.descr` | `Prise-Bureau-102` |
| **VLAN Data** | `vlan[].vlan-id` où `pvid == true` | `10 (VLAN_DATA)` |
| **VLAN Vocal** | `lldp-med.policy` (type `voice`) OU `vlan[].value` contenant `ToIP/VoIP/Voice` | `20 (VOIP)` |
| **VLANs Taggués** | `vlan[].vlan-id` où `pvid == false` (Annonces 802.1Q) + Sniffer passif de trames `0x8100` sur `eth0` | `["VLAN 20 (VOIP)", "VLAN 30 (GUEST)"]` |
| **Modèle / OS** | `chassis.<hostname>.descr` | `Cisco Catalyst 2960X PoE+` |
| **Alimentation PoE** | `port.power.device-type` et `port.power.class` | `PSE (class 0)` |

---

## 3. Architecture du Point d'Accès Wi-Fi et Portail Captif

Sur les distributions Linux modernes (Debian 12 Bookworm et Debian 13 Trixie), **NetworkManager** gère toutes les interfaces par défaut. Si NetworkManager tente de gérer `wlan0` en même temps que `hostapd`, des conflits de déconnexion surviennent.

### Isolation de `wlan0` :
Dans `/etc/NetworkManager/conf.d/10-unmanage-wlan0.conf` :
```ini
[keyfile]
unmanaged-devices=interface-name:wlan0
```
NetworkManager libère complètement `wlan0`, permettant à `hostapd` et `dnsmasq` d'opérer sans interférence.

### Service IP Statique (`pisprinter-wifi.service`) :
```ini
[Unit]
Description=PiSprinter Wi-Fi Interface Setup (Static IP)
Before=hostapd.service dnsmasq.service
After=network-pre.target

[Service]
Type=oneshot
ExecStart=/usr/sbin/rfkill unblock wifi
ExecStart=/usr/bin/ip link set wlan0 up
ExecStart=/usr/bin/ip addr replace 192.168.4.1/24 dev wlan0
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

### Mécanisme du Portail Captif :
1. **Redirection DNS Wildcard (`dnsmasq`) :**  
   La directive `address=/#/192.168.4.1` force la résolution de **n'importe quel nom de domaine** vers l'IP locale du Pi (`192.168.4.1`).
2. **Gestionnaires de sondes des OS mobiles (`app.py`) :**  
   Lorsqu'un smartphone se connecte au Wi-Fi, il teste automatiquement la connectivité avec des URLs spécifiques :
   - **iOS / macOS :** `http://captive.apple.com/hotspot-detect.html`
   - **Android / Chrome :** `http://connectivitycheck.gstatic.com/generate_204`
   - **Windows :** `http://www.msftconnecttest.com/connecttest.txt`  
   L'application Flask intercepte toutes ces requêtes et renvoie une redirection HTTP `302` vers `/`, provoquant l'ouverture immédiate de l'interface plein écran.

---

## 4. Spécification de l'API REST

### `GET /api/status`
Retourne l'état complet du testeur en temps réel (interrogé toutes les 3 secondes par le frontend).

**Exemple de réponse JSON :**
```json
{
  "discovery": {
    "detected": true,
    "switch_name": "SW-ACC-ETAGE1",
    "switch_descr": "Cisco Catalyst 2960X PoE+",
    "switch_ip": "192.168.1.254",
    "port_id": "Gi1/0/24",
    "port_descr": "Prise-Bureau-102",
    "vlan_data": "10 (VLAN_DATA)",
    "vlan_voice": "20 (VOIP)",
    "vlan_tagged": ["VLAN 20 (VOIP)", "VLAN 30 (GUEST)"],
    "poe": "PSE (class 0)",
    "protocol": "LLDP"
  },
  "cable_health": {
    "status": "OK",
    "status_label": "Câble sain (Aucune anomalie électrique)",
    "crc_errors": 0,
    "frame_errors": 0,
    "carrier_errors": 0,
    "collisions": 0,
    "length_est": "Non mesurable matériellement (PHY LAN9514 sans TDR)"
  },
  "link": {
    "connected": true,
    "duplex": "Full",
    "speed_mbps": 100,
    "mac": "B8:27:EB:00:11:22"
  },
  "ip_config": {
    "ip": "192.168.1.105",
    "netmask": "255.255.255.0",
    "gateway": "192.168.1.254",
    "dhcp_server": "192.168.1.1",
    "lease_time": "86400",
    "domain": "lan.local",
    "dns": ["192.168.1.1", "8.8.8.8"]
  },
  "reachability": {
    "gateway_ping": true,
    "internet_ping": true
  }
}
```

---

### `POST /api/shutdown`
Déclenche une commande `systemctl poweroff` après un délai d'une seconde (laissant au serveur le temps de valider le code HTTP 200 au navigateur du smartphone).

---

## 5. Détail du Diagnostic DHCP

L'extraction DHCP inspecte les paramètres transmis par le bail DHCP (`DHCP4` de NetworkManager) :
* **IP Adresse & Masque :** L'adresse IP offerte au Pi et son masque réseau.
* **Serveur DHCP émetteur (`dhcp_server_identifier`) :** L'IP exacte du serveur DHCP ayant validé le bail. Cette information est capitale pour déceler les serveurs DHCP pirates (*Rogue DHCP*) ou vérifier le bon relais DHCP (*IP Helper-Address*).
* **Durée du bail (`dhcp_lease_time`) :** Temps de validité accordé en jours, heures et secondes.
* **Passerelle par défaut (`routers`) :** L'IP du routeur de sortie (avec test de ping automatique).
* **Serveurs DNS (`domain_name_servers`) :** Liste complète des résolveurs DNS configurés.
* **Suffixe DNS / Domaine (`domain_name`) :** Nom de domaine de recherche local.
