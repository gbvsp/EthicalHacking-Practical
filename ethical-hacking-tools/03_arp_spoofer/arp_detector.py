#!/usr/bin/env python3
"""
ARP Spoof Detector
==================
Monitors the network for ARP spoofing attacks.
Detects when an ARP reply claims a different MAC for an IP
than what was previously recorded — a classic sign of MITM.

Usage:
    python arp_detector.py

Requirements:
    pip install scapy
    Must be run as root (sudo)
"""

import scapy.all as scapy


def get_mac_from_arp(ip):
    """Get the real MAC address for an IP via ARP request."""
    arp_request = scapy.ARP(pdst=ip)
    broadcast = scapy.Ether(dst="ff:ff:ff:ff:ff:ff")
    arp_request_broadcast = broadcast / arp_request
    answered = scapy.srp(arp_request_broadcast, timeout=2, verbose=False)[0]
    if answered:
        return answered[0][1].hwsrc
    return None


def process_sniffed_packet(packet):
    """
    Called for every ARP packet captured.
    If it's an ARP reply (op=2), verify the MAC matches reality.
    """
    # Only process ARP replies (op=2 = "is-at")
    if packet.haslayer(scapy.ARP) and packet[scapy.ARP].op == 2:
        # MAC claimed in the ARP reply
        claimed_mac = packet[scapy.ARP].hwsrc
        # MAC we get when we ask ourselves (the real one)
        real_mac = get_mac_from_arp(packet[scapy.ARP].psrc)

        if real_mac is None:
            return

        if real_mac.lower() != claimed_mac.lower():
            print("\n" + "!"*55)
            print("[!] ARP SPOOFING ATTACK DETECTED!")
            print(f"    IP:         {packet[scapy.ARP].psrc}")
            print(f"    Real MAC:   {real_mac}")
            print(f"    Fake MAC:   {claimed_mac}")
            print("!"*55)
        else:
            print(f"[OK] {packet[scapy.ARP].psrc} → {claimed_mac} (verified)")


def sniff():
    """Start sniffing ARP packets on all interfaces."""
    print("[*] ARP Spoof Detector started — monitoring network traffic")
    print("[*] Press CTRL+C to stop\n")
    # filter="arp" captures only ARP packets — much more efficient
    scapy.sniff(filter="arp", store=False, prn=process_sniffed_packet)


if __name__ == "__main__":
    sniff()
