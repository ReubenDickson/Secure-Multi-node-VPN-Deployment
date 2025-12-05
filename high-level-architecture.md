                         ┌──────────────────────────┐
                         │     Admin Workstation     │
                         │  (Your Public IP Only)    │
                         └──────────────┬────────────┘
                                        │ SSH
                                        ▼
                         ┌──────────────────────────┐
                         │       Bastion Host       │
                         │   Public Subnet (10.100.1.0/24)
                         │   SG: Allows SSH from Admin IP
                         └──────────────┬────────────┘
                                        │ SSH
                                        ▼
                    ┌──────────────────────────────────────────┐
                    │               Control Node                │
                    │   Private Subnet (10.100.10.0/24)        │
                    │   Runs: Ansible, User Provisioning       │
                    │   Manages WG Nodes                       │
                    └─────────┬───────────────┬───────────────┘
                              │ SSH            │ SSH
                              │               │
            ┌─────────────────┘               └──────────────────┐
            ▼                                                    ▼
 ┌──────────────────────────┐                        ┌──────────────────────────┐
 │      VPN Node 1          │                        │      VPN Node 2          │
 │ 10.100.1.166 (public subnet)                      │ 10.100.2.67 (public subnet)
 │ WireGuard: 10.8.1.1–10.8.1.35 users               │ WireGuard: 10.8.1.36–70 users
 │ Public IP: 13.244.155.14                          │ Public IP: 13.247.253.185
 └──────────────┬────────────────────────────────────┘
                │
                ▼
       ┌──────────────────────────┐
       │      VPN Node 3          │
       │ 10.100.3.123 (public subnet)
       │ WireGuard: 10.8.1.71–105 users
       │ Public IP: 15.240.19.225
       └──────────────────────────┘
