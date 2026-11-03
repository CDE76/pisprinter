import os
import sys
import paramiko

# Set UTF-8 encoding for Windows console
if sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

def run_remote(cmd, host=None):
    if host is None:
        host = os.environ.get("PI_HOST", "192.168.1.50")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(host, username="pi", password="pi", timeout=10)
    full_cmd = f"echo pi | sudo -S bash -c {repr(cmd)}"
    stdin, stdout, stderr = ssh.exec_command(full_cmd)
    out = stdout.read().decode(errors="replace")
    err = stderr.read().decode(errors="replace")
    ssh.close()
    return out, err

if __name__ == "__main__":
    c = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "uname -a"
    out, err = run_remote(c)
    print("--- STDOUT ---")
    print(out)
    if err.strip():
        print("--- STDERR ---")
        print(err)
