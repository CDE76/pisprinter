#!/usr/bin/env python3
import os
import sys
import paramiko

# Ensure UTF-8 output on Windows
if sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PI_HOST = "192.168.1.50"  # Remplacez par l'adresse IP de votre Raspberry Pi sur le réseau local
PI_USER = "pi"
PI_PASS = "pi"
REMOTE_DIR = "/home/pi/Rasberry"
LOCAL_DIR = r"D:\Rasberry"

EXCLUDE_FILES = ["deploy.py", "remote_admin.py"]

def upload_directory(sftp, local_dir, remote_dir):
    try:
        sftp.mkdir(remote_dir)
    except IOError:
        pass

    for item in os.listdir(local_dir):
        if item in EXCLUDE_FILES or item.startswith("."):
            continue
        local_path = os.path.join(local_dir, item)
        remote_path = remote_dir + "/" + item

        if os.path.isdir(local_path):
            upload_directory(sftp, local_path, remote_path)
        else:
            print(f"Uploading: {item} -> {remote_path}")
            sftp.put(local_path, remote_path)
            if item.endswith(".sh") or item.endswith(".py"):
                sftp.chmod(remote_path, 0o755)

def main():
    print(f"[*] Connexion SSH à {PI_USER}@{PI_HOST}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(PI_HOST, username=PI_USER, password=PI_PASS, timeout=15)
    
    print("[*] Synchronisation des fichiers avec SFTP...")
    sftp = ssh.open_sftp()
    upload_directory(sftp, LOCAL_DIR, REMOTE_DIR)
    sftp.close()
    print("[+] Fichiers synchronisés avec succès.")

    print("[*] Exécution de sudo ./install.sh sur le Raspberry Pi...")
    cmd = f"cd {REMOTE_DIR} && chmod +x install.sh && echo {PI_PASS} | sudo -S ./install.sh"
    
    stdin, stdout, stderr = ssh.exec_command(cmd, get_pty=True)
    
    while True:
        line = stdout.readline()
        if not line:
            break
        try:
            sys.stdout.write(line)
            sys.stdout.flush()
        except Exception:
            pass
        
    rc = stdout.channel.recv_exit_status()
    print(f"\n[*] Code de retour : {rc}")
    ssh.close()

if __name__ == "__main__":
    main()
