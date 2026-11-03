#!/usr/bin/env python3
"""
PiSprinter - Network Detector Module
Listens to LLDP / CDP via lldpd and inspects physical link & DHCP state on eth0.
"""

import json
import os
import re
import socket
import subprocess
import threading
import psutil

ETH_INTERFACE = "eth0"

# Background 802.1Q VLAN Tagged frame sniffer
sniffed_tagged_vlans = set()
sniffer_thread = None

def start_vlan_sniffer(interface=ETH_INTERFACE):
    global sniffer_thread
    if sniffer_thread and sniffer_thread.is_alive():
        return

    def sniffer_loop():
        try:
            sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
            sock.bind((interface, 0))
            sock.settimeout(2.0)
            while True:
                try:
                    data = sock.recv(2048)
                    if len(data) >= 16:
                        # 802.1Q tag (0x8100) at offset 12
                        if data[12:14] == b"\x81\x00":
                            tci = (data[14] << 8) | data[15]
                            vid = tci & 0x0FFF
                            if 0 < vid < 4095:
                                sniffed_tagged_vlans.add(f"VLAN {vid} [Sur le fil]")
                        # 802.1ad QinQ tag (0x88A8)
                        elif data[12:14] == b"\x88\xa8":
                            tci = (data[14] << 8) | data[15]
                            vid = tci & 0x0FFF
                            if 0 < vid < 4095:
                                sniffed_tagged_vlans.add(f"VLAN {vid} [QinQ]")
                except socket.timeout:
                    continue
                except Exception:
                    break
        except Exception:
            pass

    sniffer_thread = threading.Thread(target=sniffer_loop, daemon=True)
    sniffer_thread.start()

# Start sniffer automatically
start_vlan_sniffer(ETH_INTERFACE)

def get_link_status(interface=ETH_INTERFACE):
    """
    Checks physical link state, speed, and duplex of the Ethernet interface.
    """
    status = {
        "interface": interface,
        "connected": False,
        "speed_mbps": None,
        "duplex": None,
        "mac": None
    }
    
    carrier_path = f"/sys/class/net/{interface}/carrier"
    operstate_path = f"/sys/class/net/{interface}/operstate"
    address_path = f"/sys/class/net/{interface}/address"
    
    if os.path.exists(address_path):
        try:
            with open(address_path, "r") as f:
                status["mac"] = f.read().strip().upper()
        except Exception:
            pass

    if os.path.exists(carrier_path):
        try:
            with open(carrier_path, "r") as f:
                status["connected"] = (f.read().strip() == "1")
        except Exception:
            status["connected"] = False
    elif os.path.exists(operstate_path):
        try:
            with open(operstate_path, "r") as f:
                status["connected"] = (f.read().strip() == "up")
        except Exception:
            status["connected"] = False

    # Get speed and duplex with ethtool if connected
    if status["connected"]:
        try:
            res = subprocess.run(["ethtool", interface], capture_output=True, text=True, timeout=2)
            if res.returncode == 0:
                for line in res.stdout.splitlines():
                    line = line.strip()
                    if line.startswith("Speed:"):
                        match = re.search(r"(\d+)Mb/s", line)
                        if match:
                            status["speed_mbps"] = int(match.group(1))
                    elif line.startswith("Duplex:"):
                        status["duplex"] = line.split(":", 1)[1].strip()
        except Exception:
            pass
            
    return status

def get_local_ip_config(interface=ETH_INTERFACE):
    """
    Returns local IP, netmask, gateway, and DNS for the Ethernet interface.
    """
    ip_info = {
        "ip": None,
        "netmask": None,
        "gateway": None,
        "dns": []
    }
    
    # Get IP & Netmask
    try:
        addrs = psutil.net_if_addrs().get(interface, [])
        for addr in addrs:
            if addr.family == socket.AF_INET:
                ip_info["ip"] = addr.address
                ip_info["netmask"] = addr.netmask
                break
    except Exception:
        pass
        
    # Get default gateway for eth0
    try:
        res = subprocess.run(["ip", "route", "show", "dev", interface], capture_output=True, text=True, timeout=2)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                if line.startswith("default via"):
                    parts = line.split()
                    if len(parts) >= 3:
                        ip_info["gateway"] = parts[2]
                        break
    except Exception:
        pass

    # Read DNS resolvers
    try:
        if os.path.exists("/etc/resolv.conf"):
            with open("/etc/resolv.conf", "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("nameserver"):
                        parts = line.split()
                        if len(parts) >= 2 and parts[1] != "127.0.0.1":
                            ip_info["dns"].append(parts[1])
    except Exception:
        pass

    return ip_info

def get_dhcp_info(interface=ETH_INTERFACE):
    """
    Extracts comprehensive DHCP lease parameters from NetworkManager or system:
    - IP Address
    - Subnet Mask
    - DHCP Server Identifier (Serveur DHCP émetteur)
    - Durée du bail (Lease time)
    - Passerelle par défaut (Routers)
    - Serveurs DNS
    - Nom de domaine de recherche
    """
    dhcp = {
        "obtained": False,
        "ip_address": None,
        "subnet_mask": None,
        "server_ip": None,
        "lease_time_sec": None,
        "lease_time_human": None,
        "domain": None,
        "gateway": None,
        "dns_servers": [],
        "raw": {}
    }
    
    try:
        res = subprocess.run(["nmcli", "-f", "DHCP4", "dev", "show", interface], capture_output=True, text=True, timeout=3)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                if ":" in line and "=" in line:
                    sub = line.split(":", 1)[1]
                    parts = sub.split("=", 1)
                    if len(parts) == 2:
                        dhcp["raw"][parts[0].strip()] = parts[1].strip()

            if dhcp["raw"].get("ip_address"):
                dhcp["obtained"] = True
                dhcp["ip_address"] = dhcp["raw"].get("ip_address")
                dhcp["subnet_mask"] = dhcp["raw"].get("subnet_mask")
                dhcp["server_ip"] = dhcp["raw"].get("dhcp_server_identifier")
                dhcp["gateway"] = dhcp["raw"].get("routers")
                dhcp["domain"] = dhcp["raw"].get("domain_name")

                dns_str = dhcp["raw"].get("domain_name_servers", "")
                if dns_str:
                    dhcp["dns_servers"] = [x.strip() for x in dns_str.split() if x.strip()]

                lt = dhcp["raw"].get("dhcp_lease_time")
                if lt and lt.isdigit():
                    sec = int(lt)
                    dhcp["lease_time_sec"] = sec
                    if sec >= 86400:
                        days = sec // 86400
                        dhcp["lease_time_human"] = f"{days} jour{'s' if days > 1 else ''} ({sec:,} s)".replace(",", " ")
                    elif sec >= 3600:
                        hrs = sec // 3600
                        dhcp["lease_time_human"] = f"{hrs} heure{'s' if hrs > 1 else ''} ({sec:,} s)".replace(",", " ")
                    elif sec >= 60:
                        dhcp["lease_time_human"] = f"{sec // 60} minute(s)"
                    else:
                        dhcp["lease_time_human"] = f"{sec} s"
    except Exception:
        pass

    # Fallback to local_ip if nmcli failed but link is up
    if not dhcp["obtained"]:
        loc = get_local_ip_config(interface)
        if loc.get("ip"):
            dhcp["obtained"] = True
            dhcp["ip_address"] = loc.get("ip")
            dhcp["subnet_mask"] = loc.get("netmask")
            dhcp["gateway"] = loc.get("gateway")
            dhcp["dns_servers"] = loc.get("dns", [])

    return dhcp

def parse_lldp_data(interface=ETH_INTERFACE):
    """
    Executes 'lldpcli -f json show neighbors details' and extracts:
    - Switch hostname
    - Switch management IP
    - Port ID / description
    - Data VLAN (PVID)
    - Voice VLAN (LLDP-MED policy, VoIP/ToIP name, or CDP voice)
    - Model description & PoE
    """
    result = {
        "detected": False,
        "protocol": None,
        "switch_name": None,
        "switch_ip": None,
        "switch_descr": None,
        "port_id": None,
        "port_descr": None,
        "vlan_data": None,
        "vlan_voice": None,
        "vlans_tagged": [],
        "capabilities": [],
        "poe": None,
        "raw": None
    }
    
    try:
        cmd = ["lldpcli", "-f", "json", "show", "neighbors", "details"]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=4)
        if res.returncode != 0 or not res.stdout.strip():
            return result
            
        data = json.loads(res.stdout)
        result["raw"] = data
        
        lldp_root = data.get("lldp", {})
        interfaces = lldp_root.get("interface", {})
        
        eth_data = None
        if isinstance(interfaces, dict):
            eth_data = interfaces.get(interface)
        elif isinstance(interfaces, list):
            for item in interfaces:
                if isinstance(item, dict) and interface in item:
                    eth_data = item[interface]
                    break
                    
        if not eth_data:
            return result
            
        result["detected"] = True
        
        # Protocol
        protocol = eth_data.get("via") or eth_data.get("protocol")
        result["protocol"] = protocol if protocol else "LLDP"

        # Chassis (Switch) Info
        chassis_root = eth_data.get("chassis", {})
        chassis = {}
        if isinstance(chassis_root, dict):
            for k, v in chassis_root.items():
                if isinstance(v, dict):
                    # k is often the switch hostname directly (e.g. "CDE-A-ACC-INFO-1")
                    result["switch_name"] = k
                    chassis = v
                    break
                else:
                    chassis = chassis_root
                    break

        if chassis.get("name"):
            result["switch_name"] = chassis.get("name")
            
        result["switch_descr"] = chassis.get("descr")
        result["switch_ip"] = chassis.get("mgmt-ip")
        
        if isinstance(result["switch_ip"], list) and len(result["switch_ip"]) > 0:
            result["switch_ip"] = result["switch_ip"][0]
            
        # Chassis capabilities
        cap = chassis.get("capability", [])
        if isinstance(cap, list):
            for c in cap:
                if isinstance(c, dict) and c.get("enabled"):
                    result["capabilities"].append(c.get("type", ""))
                    
        # Port Info
        port = eth_data.get("port", {})
        if isinstance(port, dict):
            p_id = port.get("id", {})
            if isinstance(p_id, dict):
                result["port_id"] = p_id.get("value")
            elif isinstance(p_id, str):
                result["port_id"] = p_id
            result["port_descr"] = port.get("descr")

            # PoE / Power
            power = port.get("power", {})
            if isinstance(power, dict) and power.get("supported"):
                dev_type = power.get("device-type", "PSE")
                p_class = power.get("class", "")
                result["poe"] = f"{dev_type} ({p_class})".strip()

        # VLANs extraction (Data, Voice & Tagged)
        vlans = eth_data.get("vlan", [])
        if isinstance(vlans, dict):
            vlans = [vlans]
        if isinstance(vlans, list):
            for v in vlans:
                if isinstance(v, dict):
                    vid = v.get("vlan-id")
                    vname = str(v.get("value", ""))
                    is_pvid = (v.get("pvid") is True or v.get("pvid") == "yes")
                    
                    label = f"{vid} ({vname})" if vname and vname != f"VLAN_{vid}" else str(vid)

                    # PVID is the Native / Untagged Data VLAN
                    if is_pvid or not result["vlan_data"]:
                        result["vlan_data"] = label
                    else:
                        # Tagged VLAN announced by switch
                        tag_str = f"VLAN {label}"
                        if tag_str not in result["vlans_tagged"]:
                            result["vlans_tagged"].append(tag_str)
                        
                    # Voice VLAN detection: check name keywords (ToIP, VoIP, Voice)
                    vname_lower = vname.lower()
                    if any(kw in vname_lower for kw in ["voice", "toip", "voip", "phone"]):
                        result["vlan_voice"] = label

        # Merge any 802.1Q tagged frames captured on the wire
        for w_vlan in list(sniffed_tagged_vlans):
            vid_num = w_vlan.split()[1]
            if not any(vid_num in t for t in result["vlans_tagged"]) and vid_num != str(result["vlan_data"]):
                result["vlans_tagged"].append(w_vlan)

        # LLDP-MED Policy (Voice VLAN check if not already found)
        med = eth_data.get("lldp-med", {})
        if isinstance(med, dict):
            policies = med.get("policy", [])
            if isinstance(policies, dict):
                policies = [policies]
            if isinstance(policies, list):
                for pol in policies:
                    if isinstance(pol, dict):
                        app_type = pol.get("app-type", "").lower()
                        if "voice" in app_type and not result["vlan_voice"]:
                            result["vlan_voice"] = str(pol.get("vlan"))

        # CDP Voice VLAN fallback
        cdp_vlan = eth_data.get("cdp", {}).get("voice-vlan")
        if cdp_vlan and not result["vlan_voice"]:
            result["vlan_voice"] = str(cdp_vlan)

    except Exception as e:
        result["error"] = str(e)

    return result

def get_cable_health(interface=ETH_INTERFACE):
    """
    Checks cable electrical integrity via low-level PHY error counters:
    - CRC errors (signal distortion/crosstalk/bad pin contact)
    - Frame alignment errors
    - Carrier drops
    - Collisions
    """
    stats = {
        "crc_errors": 0,
        "frame_errors": 0,
        "carrier_errors": 0,
        "collisions": 0,
        "rx_dropped": 0,
        "status": "OK",
        "status_label": "Câble sain (Aucune anomalie électrique)",
        "tdr_supported": False,
        "length_est": "Non mesurable matériellement (PHY LAN9514 sans TDR)"
    }
    stats_dir = f"/sys/class/net/{interface}/statistics"
    if os.path.exists(stats_dir):
        try:
            for key, metric in [
                ("rx_crc_errors", "crc_errors"),
                ("rx_frame_errors", "frame_errors"),
                ("tx_carrier_errors", "carrier_errors"),
                ("collisions", "collisions"),
                ("rx_dropped", "rx_dropped")
            ]:
                p = os.path.join(stats_dir, key)
                if os.path.exists(p):
                    with open(p, "r") as f:
                        stats[metric] = int(f.read().strip())
            
            total_critical = stats["crc_errors"] + stats["frame_errors"] + stats["carrier_errors"]
            if total_critical > 0:
                stats["status"] = "WARNING"
                stats["status_label"] = f"Mauvais contact ou câble abîmé ({total_critical} erreurs CRC/trame)"
        except Exception:
            pass
    return stats

def test_reachability(gateway, internet_ip="8.8.8.8"):
    """
    Simulates LinkSprinter reachability tests: Gateway ping & Cloud ping.
    """
    tests = {
        "gateway_ping": False,
        "internet_ping": False
    }
    
    if gateway:
        try:
            res = subprocess.run(
                ["ping", "-c", "1", "-W", "1", "-I", ETH_INTERFACE, gateway],
                capture_output=True, timeout=2
            )
            tests["gateway_ping"] = (res.returncode == 0)
        except Exception:
            pass
            
    try:
        res = subprocess.run(
            ["ping", "-c", "1", "-W", "1", "-I", ETH_INTERFACE, internet_ip],
            capture_output=True, timeout=2
        )
        tests["internet_ping"] = (res.returncode == 0)
    except Exception:
        pass

    return tests

def get_full_diagnostics():
    """
    Aggregates physical link, discovery info, detailed DHCP parameters, and reachability tests.
    """
    link = get_link_status(ETH_INTERFACE)
    cable_health = get_cable_health(ETH_INTERFACE) if link["connected"] else {}
    dhcp = get_dhcp_info(ETH_INTERFACE) if link["connected"] else {"obtained": False}
    ip_cfg = get_local_ip_config(ETH_INTERFACE) if link["connected"] else {}
    discovery = parse_lldp_data(ETH_INTERFACE) if link["connected"] else {"detected": False}
    
    gw = dhcp.get("gateway") or ip_cfg.get("gateway")
    ip = dhcp.get("ip_address") or ip_cfg.get("ip")
    reachability = test_reachability(gw) if (link["connected"] and ip) else {}

    return {
        "link": link,
        "cable_health": cable_health,
        "discovery": discovery,
        "dhcp": dhcp,
        "ip_config": ip_cfg,
        "reachability": reachability
    }

if __name__ == "__main__":
    import pprint
    pprint.pprint(get_full_diagnostics())
