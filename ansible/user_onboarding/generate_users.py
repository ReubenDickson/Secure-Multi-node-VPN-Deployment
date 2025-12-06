#!/usr/bin/env python3
import subprocess
import csv
import os
from jinja2 import Template
import smtplib
from email.message import EmailMessage

# Node mapping
node_map = {
    "vpn-01": {"eip": "NODE_1_EIP", "users": range(1,36)},
    "vpn-02": {"eip": "NODE_2_EIP", "users": range(36,71)},
    "vpn-03": {"eip": "NODE_3_EIP", "users": range(71,106)},
}

# Node public keys (fetch from 'wg show wg0 public-key' on nodes)
node_pubkeys = {
    "vpn-01": "NODE_1_PUBLIC_KEY_HERE",
    "vpn-02": "NODE_2_PUBLIC_KEY_HERE",
    "vpn-03": "NODE_3_PUBLIC_KEY_HERE"
}

# WireGuard port
WG_PORT = 51820

# Paths
USER_CONF_DIR = "/etc/wireguard/users"
os.makedirs(USER_CONF_DIR, exist_ok=True)

# Load users
users = []
with open("users.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        users.append(row)

# Template
with open("templates/user_conf_template.ini") as f:
    template = Template(f.read())

def generate_keypair():
    priv = subprocess.check_output(['wg', 'genkey']).decode().strip()
    pub = subprocess.check_output(['wg', 'pubkey'], input=priv.encode()).decode().strip()
    return priv, pub

# Track all peers for Ansible deployment
all_peers = { "vpn-01": [], "vpn-02": [], "vpn-03": [] }

# Generate configs
for user in users:
    uid = int(user["user_id"])
    email = user["email"]
    username = user.get("username", f"user_{uid}")

    # Determine node
    for node, info in node_map.items():
        if uid in info["users"]:
            node_eip = info["eip"]
            node_pubkey = node_pubkeys[node]
            node_name = node
            break

    # Assign VPN IP
    user_ip = f"10.8.1.{uid}"

    # Generate keys
    private_key, public_key = generate_keypair()

    # Render config
    conf_content = template.render(
        private_key=private_key,
        ip=user_ip,
        node_pubkey=node_pubkey,
        node_eip=node_eip
    )

    # Save user config
    user_conf_file = os.path.join(USER_CONF_DIR, f"user_{uid}.conf")
    with open(user_conf_file, "w") as f:
        f.write(conf_content)

    # Add peer block for node deployment
    peer_block = f"""
[Peer]
PublicKey = {public_key}
AllowedIPs = {user_ip}/32
"""
    all_peers[node].append(peer_block)

    # Create email content
    email_content = f"""
Hello,

Your secure VPN access has been created successfully.
Below are your connection details *and a full step-by-step guide* to help you install and use the VPN on ALL devices.

======================================================
🔐 YOUR WIREGUARD VPN ACCOUNT
======================================================
Assigned IP Address: {user_ip}
Primary Node Endpoint: {node_eip}:{WG_PORT}

Your personal WireGuard configuration file is attached below.

======================================================
📌 HOW TO SET UP YOUR VPN — STEP BY STEP
======================================================

------------------------------------------------------
🟦 1. ANDROID SETUP (WireGuard App)
------------------------------------------------------
1. Open Google Play Store
2. Search for **WireGuard** and install it
3. Open the app → Click **+** → select *"Import from file"*
4. Choose the .conf file attached to this email
5. Tap the toggle button to connect

Your VPN should turn ON and traffic will begin routing securely.

------------------------------------------------------
🟪 2. iPHONE / iPAD SETUP (WireGuard App)
------------------------------------------------------
1. Open the App Store
2. Install **WireGuard**
3. Open WireGuard → tap **Add Tunnel** → *"Create from file or archive"*
4. Select the attached .conf file
5. Tap the switch to connect

You will see a small VPN icon appear on the status bar.

------------------------------------------------------
🟩 3. WINDOWS SETUP
------------------------------------------------------
1. Download WireGuard for Windows:
   https://www.wireguard.com/install/

2. Install and open the application
3. Click **Import Tunnel**
4. Select your .conf file
5. Click **Activate** to connect

------------------------------------------------------
🟧 4. macOS SETUP
------------------------------------------------------
1. Install WireGuard from the Mac App Store
2. Open the app → click **Add Tunnel**
3. Import your .conf file
4. Click Activate to connect

------------------------------------------------------
🟫 5. LINUX SETUP
------------------------------------------------------
1. Install WireGuard:
   sudo apt install wireguard  (Ubuntu/Debian)

2. Copy your configuration file into:
   /etc/wireguard/{username}.conf

3. Start the tunnel:
   sudo wg-quick up {username}

4. To stop:
   sudo wg-quick down {username}

======================================================
🔄 HOW TO SWITCH BETWEEN VPN NODES
======================================================

Your VPN account works on **all three nodes**.
To switch, edit the following line inside your .conf file:

    Endpoint = <node-ip>:51820

Available node endpoints:
• Node 1 → NODE_1_EIP:51820
• Node 2 → NODE_2_EIP:51820
• Node 3 → NODE_3_EIP:51820

Simply change the IP, save, and reconnect.

======================================================
🔐 SECURITY TIPS
======================================================
✔ Do not share your .conf file with anyone
✔ Store backups securely
✔ If you lose your file, request a new one
✔ Disconnect VPN when not needed

======================================================
If you need help at any time, reply to this email.
Best regards,
VPN Support Team || Reusolute Consults
======================================================
"""

    # Send email
    msg = EmailMessage()
    msg['Subject'] = 'Your Network VPN Configuration'
    msg['From'] = 'your_email@gmail.com'
    msg['To'] = email
    msg.set_content(email_content)

    with open(user_conf_file, 'rb') as f:
        msg.add_attachment(f.read(),
                          maintype='application',
                          subtype='octet-stream',
                          filename=f"user_{uid}.conf")

    with smtplib.SMTP('smtp.gmail.com', 587) as s:
        s.starttls()
        s.login('your_email@gmail.com','your_password')
        s.send_message(msg)

    print(f"✅ Config generated and email sent for user {uid} ({email})")

print("✅ All user configs generated at /etc/wireguard/users/")

# Save peer blocks to files for Ansible
for node, blocks in all_peers.items():
    peer_file = os.path.join(USER_CONF_DIR, f"{node}_peers.txt")
    with open(peer_file, "w") as f:
        f.write("\n".join(blocks))

print("✅ Peer blocks saved for Ansible deployment")