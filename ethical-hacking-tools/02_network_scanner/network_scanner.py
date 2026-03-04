#!/usr/bin/env python3
"""
Network Scanner
===============
Discovers all live hosts on a network using ARP requests.
Displays IP and MAC addresses of all responding devices.

Usage:
    python network_scanner.py -t 192.168.1.1/24
    python network_scanner.py -t 192.168.1.1-20

Requirements:
    pip install scapy
    Must be run as root (sudo)
"""

import scapy.all as scapy
import argparse
import time


def get_arguments():
    parser = argparse.ArgumentParser(description="Network Scanner — ARP Discovery")
    parser.add_argument("-t", "--target", dest="target", required=True,
                        help="Target IP or range (e.g. 192.168.1.1/24)")
    return parser.parse_args()


def scan(ip_range):
    """
    Send ARP requests to all IPs in range.
    Collect responses and return list of {ip, mac} dicts.
    """
    # Create ARP request packet
    arp_request = scapy.ARP(pdst=ip_range)

    # Create Ethernet broadcast frame
    broadcast = scapy.Ether(dst="ff:ff:ff:ff:ff:ff")

    # Combine: Ethernet frame + ARP request
    arp_request_broadcast = broadcast / arp_request

    # Send and receive — timeout 2 seconds
    answered_list = scapy.srp(arp_request_broadcast, timeout=2, verbose=False)[0]

    clients_list = []
    for element in answered_list:
        client_dict = {
            "ip":  element[1].psrc,
            "mac": element[1].hwsrc
        }
        clients_list.append(client_dict)

    return clients_list


def print_results(results_list):
    """Pretty-print discovered hosts in a table."""
    print("\n" + "="*52)
    print(f"  {'IP Address':<20} {'MAC Address':<20}")
    print("="*52)
    for client in results_list:
        print(f"  {client['ip']:<20} {client['mac']:<20}")
    print("="*52)
    print(f"  [+] {len(results_list)} host(s) discovered\n")


def main():
    args = get_arguments()
    print(f"\n[*] Scanning network: {args.target}")
    print("[*] Sending ARP requests...")

    start = time.time()
    results = scan(args.target)
    elapsed = round(time.time() - start, 2)

    print(f"[*] Scan complete in {elapsed}s")
    print_results(results)


if __name__ == "__main__":
    main()
