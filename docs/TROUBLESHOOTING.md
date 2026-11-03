# 🛠️ Guide de Dépannage & Diagnostic - PiSprinter

Ce guide vous aide à diagnostiquer et résoudre rapidement toute anomalie rencontrée lors de l'utilisation de **PiSprinter**.

---

## 1. Aide-Mémoire des Commandes Système

Pour vérifier l'état des services en SSH ou sur console locale :

```bash
# Vérifier l'état de tous les composants d'un coup
systemctl is-active pisprinter hostapd dnsmasq lldpd pisprinter-wifi

# Voir les logs en direct du serveur Web PiSprinter
journalctl -u pisprinter -f

# Voir les logs du point d'accès Wi-Fi
journalctl -u hostapd -n 50 --no-pager

# Voir les logs DHCP / Portail captif
journalctl -u dnsmasq -n 50 --no-pager
```

---

## 2. Problèmes Fréquents & Solutions

### A. Le switch n'apparaît pas immédiatement (Écoute en cours...)
* **Cause normale :** Par défaut, les commutateurs (Cisco, Aruba, Juniper, etc.) émettent leurs paquets de découverte LLDP et CDP à intervalles réguliers (toutes les **30 à 60 secondes**).
* **Solution :** Laissez le câble branché au moins 60 secondes. Dès que la première trame arrive sur `eth0`, l'affichage se met à jour automatiquement.
* **Test manuel :**
  ```bash
  # Vérifier manuellement si lldpd reçoit des données
  lldpcli show neighbors
  ```

---

### B. Le réseau Wi-Fi `PiSprinter` n'apparaît pas sur le smartphone
1. **Vérifier le blocage radio (rfkill) :**  
   Sur Raspberry Pi OS, le Wi-Fi peut être désactivé par défaut si la région n'est pas définie :
   ```bash
   sudo rfkill unblock all
   rfkill list
   ```
2. **Tester le statut de `hostapd` :**
   ```bash
   sudo systemctl status hostapd
   ```
   Si `hostapd` est en échec, redémarrez-le :
   ```bash
   sudo systemctl restart hostapd
   ```
3. **Canal Wi-Fi saturé :**  
   Si le canal 7 est perturbé dans votre environnement, éditez [`system/hostapd.conf`](file:///d:/Rasberry/system/hostapd.conf) pour changer `channel=7` vers `channel=1` ou `channel=11`.

---

### C. La page Web ne s'ouvre pas automatiquement
1. Certains smartphones désactivent le pop-up automatique si les données mobiles (4G/5G) sont actives et interfèrent.
2. Ouvrez simplement le navigateur de votre choix (Safari, Chrome, Firefox) et tapez :  
   👉 **`http://192.168.4.1`**

---

### D. La détection du VLAN Voix est vide
* Si le switch est configuré avec un VLAN Voix via **LLDP-MED** : PiSprinter le détecte via la politique média.
* Si le switch est un **Cisco** : PiSprinter le détecte via les TLVs CDP spécifiques VoIP.
* Si le port est un simple Trunk 802.1Q classique sans politique MED : PiSprinter analyse les noms de VLANs taggués (ex: `ToIP`, `VoIP`, `Voice`, `Phone`). Assurez-vous que le port switch envoie bien l'annonce LLDP 802.1Q tagguée.

---

### E. Redémarrer manuellement tous les services
En cas de doute, une seule commande relance la totalité de la pile :
```bash
sudo systemctl restart lldpd pisprinter-wifi hostapd dnsmasq pisprinter
```
