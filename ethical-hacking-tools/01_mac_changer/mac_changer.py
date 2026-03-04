#!/usr/bin/env python3
"""
MAC Changer
===========
Changes the MAC address of a network interface to a specified or random value.
Useful for anonymising network identity during security testing.

Usage:
    python mac_changer.py -i eth0 -m 00:11:22:33:44:55
    python mac_changer.py -i eth0 --random

Requirements:
    pip install argparse
    Must be run as root (sudo)
"""

import subprocess
import argparse
import re
import random


def get_arguments():
    parser = argparse.ArgumentParser(description="MAC Address Changer")
    parser.add_argument("-i", "--interface", dest="interface", required=True,
                        help="Network interface to change (e.g. eth0, wlan0)")
    parser.add_argument("-m", "--mac", dest="new_mac",
                        help="New MAC address (e.g. 00:11:22:33:44:55)")
    parser.add_argument("-r", "--random", dest="random_mac", action="store_true",
                        help="Generate a random MAC address")
    return parser.parse_args()


def get_current_mac(interface):
    """Read current MAC address from ifconfig output."""
    try:
        ifconfig_result = subprocess.check_output(
            ["ifconfig", interface], stderr=subprocess.DEVNULL
        ).decode("utf-8")
        mac_search = re.search(r"\w\w:\w\w:\w\w:\w\w:\w\w:\w\w", ifconfig_result)
        if mac_search:
            return mac_search.group(0)
    except subprocess.CalledProcessError:
        print(f"[!] Error: Interface '{interface}' not found.")
    return None


def generate_random_mac():
    """Generate a random valid MAC address."""
    # First byte: locally administered, unicast
    first_byte = random.randint(0, 255) & 0xFE | 0x02
    rest = [random.randint(0, 255) for _ in range(5)]
    mac = [first_byte] + rest
    return ":".join(f"{b:02x}" for b in mac)


def change_mac(interface, new_mac):
    """Bring interface down, change MAC, bring back up."""
    print(f"[*] Changing MAC address of {interface} to {new_mac}")
    subprocess.call(["ifconfig", interface, "down"])
    subprocess.call(["ifconfig", interface, "hw", "ether", new_mac])
    subprocess.call(["ifconfig", interface, "up"])


def main():
    args = get_arguments()

    # Determine the new MAC
    if args.random_mac:
        new_mac = generate_random_mac()
        print(f"[*] Generated random MAC: {new_mac}")
    elif args.new_mac:
        new_mac = args.new_mac
    else:
        print("[!] Please provide a MAC address (-m) or use --random")
        return

    # Validate MAC format
    if not re.match(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$", new_mac):
        print(f"[!] Invalid MAC address format: {new_mac}")
        return

    current_mac = get_current_mac(args.interface)
    if current_mac:
        print(f"[*] Current MAC address: {current_mac}")

    change_mac(args.interface, new_mac)

    updated_mac = get_current_mac(args.interface)
    if updated_mac == new_mac.lower():
        print(f"[+] MAC successfully changed to: {updated_mac}")
    else:
        print(f"[!] MAC change may have failed. Current: {updated_mac}")


if __name__ == "__main__":
    main()
