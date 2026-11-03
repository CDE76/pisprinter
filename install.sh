#!/bin/bash
# ==============================================================================
# PiSprinter - Script d'installation automatisé pour Raspberry Pi 3B (Debian 12/13)
# ==============================================================================

set -e

if [ "$EUID" -ne 0 ]; then
  echo "[-] Ce script doit être exécuté en tant que root (sudo ./install.sh)"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=================================================="
echo "   Installation et Configuration de PiSprinter"
echo "=================================================="

# 1. Mise à jour et installation des paquets nécessaires
echo "[+] 1/6 Installation des paquets..."
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    lldpd \
    ethtool \
    hostapd \
    dnsmasq \
    rfkill \
    iw \
    wireless-regdb \
    python3 \
    python3-flask \
    python3-psutil

# Débloquer la carte Wi-Fi
rfkill unblock wifi || true
rfkill unblock all || true

# 2. Configuration de lldpd (Activer LLDP + CDP Cisco)
echo "[+] 2/6 Configuration de lldpd (LLDP + Cisco CDP)..."
cp ./system/lldpd_default /etc/default/lldpd
systemctl restart lldpd
systemctl enable lldpd

# 3. Configuration de l'interface wlan0 (Isolation de NetworkManager)
echo "[+] 3/6 Configuration réseau pour wlan0 (192.168.4.1)..."

# Si NetworkManager est présent, lui ordonner d'ignorer wlan0
if [ -d /etc/NetworkManager/conf.d ]; then
    echo "    -> Exclusion de wlan0 de NetworkManager..."
    cat << 'EOF' > /etc/NetworkManager/conf.d/10-unmanage-wlan0.conf
[keyfile]
unmanaged-devices=interface-name:wlan0
EOF
    systemctl reload NetworkManager || systemctl restart NetworkManager || true
fi

# Installer le service de configuration IP statique pour wlan0
cp ./system/pisprinter-wifi.service /etc/systemd/system/pisprinter-wifi.service
systemctl daemon-reload
systemctl enable pisprinter-wifi.service
systemctl restart pisprinter-wifi.service

# 4. Configuration de hostapd (Point d'accès Wi-Fi "PiSprinter")
echo "[+] 4/6 Configuration du point d'accès Wi-Fi hostapd..."
systemctl stop hostapd || true
systemctl unmask hostapd || true

cp ./system/hostapd.conf /etc/hostapd/hostapd.conf
sed -i 's|#DAEMON_CONF=""|DAEMON_CONF="/etc/hostapd/hostapd.conf"|g' /etc/default/hostapd || true

systemctl enable hostapd
systemctl restart hostapd

# 5. Configuration de dnsmasq (DHCP + Portail captif)
echo "[+] 5/6 Configuration de dnsmasq..."
systemctl stop dnsmasq || true
cp ./system/dnsmasq.conf /etc/dnsmasq.d/pisprinter.conf

systemctl enable dnsmasq
systemctl restart dnsmasq

# 6. Déploiement de l'application PiSprinter dans /opt/pisprinter
echo "[+] 6/6 Déploiement de l'application PiSprinter..."
mkdir -p /opt/pisprinter
cp -r ./backend /opt/pisprinter/
cp -r ./frontend /opt/pisprinter/
chmod +x /opt/pisprinter/backend/app.py
chmod +x /opt/pisprinter/backend/network_detector.py

# Installer et activer le service systemd
cp ./system/pisprinter.service /etc/systemd/system/pisprinter.service
systemctl daemon-reload
systemctl enable pisprinter.service
systemctl restart pisprinter.service

echo ""
echo "==========================================================="
echo "   🎉 INSTALLATION DE PISPRINTER TERMINÉE AVEC SUCCÈS !"
echo "==========================================================="
echo "1. Connectez-vous au réseau Wi-Fi : PiSprinter"
echo "   Mot de passe : pisprinter"
echo "2. Ouvrez votre navigateur sur :"
echo "   http://192.168.4.1"
echo "3. Branchez un câble Ethernet sur eth0 pour tester le switch !"
echo "==========================================================="
