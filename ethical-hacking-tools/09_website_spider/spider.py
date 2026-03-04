#!/usr/bin/env python3
"""
Website Spider + Subdomain Enumerator
======================================
Two tools in one:
  1. Spider — crawls a website and maps all internal links, forms, emails, JS files
  2. Subdomain Finder — brute-forces common subdomains using a wordlist

Usage:
    python spider.py -u http://target.com
    python spider.py -u http://target.com --subdomains
    python spider.py -u http://target.com --depth 3

Requirements:
    pip install requests bs4
"""

import requests
from bs4 import BeautifulSoup
import argparse
import urllib.parse
import re
import threading
from queue import Queue
import sys


def get_arguments():
    parser = argparse.ArgumentParser(description="Website Spider + Subdomain Enumerator")
    parser.add_argument("-u", "--url", dest="url", required=True,
                        help="Target URL (e.g. http://target.com)")
    parser.add_argument("-d", "--depth", dest="depth", type=int, default=2,
                        help="Crawl depth (default: 2)")
    parser.add_argument("--subdomains", action="store_true",
                        help="Also run subdomain enumeration")
    parser.add_argument("-t", "--threads", dest="threads", type=int, default=10,
                        help="Number of threads for subdomain scan (default: 10)")
    return parser.parse_args()


# Common subdomains wordlist
SUBDOMAINS = [
    "www", "mail", "ftp", "admin", "blog", "dev", "test", "api",
    "shop", "store", "portal", "vpn", "remote", "cloud", "cdn",
    "staging", "beta", "dashboard", "app", "mobile", "support",
    "help", "forum", "news", "media", "static", "assets",
    "git", "jenkins", "jira", "confluence", "mysql", "db",
    "backup", "secure", "demo", "docs", "wiki"
]


class Spider:
    def __init__(self, url, max_depth=2):
        self.base_url    = url
        self.base_domain = urllib.parse.urlparse(url).netloc
        self.max_depth   = max_depth
        self.visited     = set()
        self.all_links   = set()
        self.all_forms   = []
        self.all_emails  = set()
        self.all_js      = set()

    def get_page(self, url):
        """Fetch a page. Returns response or None on error."""
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Spider/1.0)"}
            response = requests.get(url, timeout=8, headers=headers)
            return response
        except requests.RequestException:
            return None

    def extract_links(self, url, soup):
        """Find all <a href> links on the page."""
        links = set()
        for tag in soup.find_all("a", href=True):
            href = tag["href"]
            full_url = urllib.parse.urljoin(url, href)
            # Only keep same-domain links
            if self.base_domain in urllib.parse.urlparse(full_url).netloc:
                links.add(full_url.split("#")[0])  # strip anchors
        return links

    def extract_forms(self, url, soup):
        """Find all forms and their input fields."""
        forms = []
        for form in soup.find_all("form"):
            form_data = {
                "page":   url,
                "action": form.attrs.get("action", ""),
                "method": form.attrs.get("method", "get").upper(),
                "inputs": [i.get("name") for i in form.find_all("input") if i.get("name")]
            }
            forms.append(form_data)
        return forms

    def extract_emails(self, text):
        """Find email addresses in page text."""
        pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        return set(re.findall(pattern, text))

    def extract_js(self, url, soup):
        """Find all JavaScript file URLs."""
        js_files = set()
        for tag in soup.find_all("script", src=True):
            full = urllib.parse.urljoin(url, tag["src"])
            js_files.add(full)
        return js_files

    def crawl(self, url, depth=0):
        """Recursively crawl pages up to max_depth."""
        if depth > self.max_depth or url in self.visited:
            return

        self.visited.add(url)
        print(f"  [{'+'*depth or '*'}] Crawling (depth {depth}): {url}")

        response = self.get_page(url)
        if not response or response.status_code != 200:
            return

        soup = BeautifulSoup(response.content, "html.parser")

        # Extract all data from this page
        links  = self.extract_links(url, soup)
        forms  = self.extract_forms(url, soup)
        emails = self.extract_emails(response.text)
        js     = self.extract_js(url, soup)

        self.all_links.update(links)
        self.all_forms.extend(forms)
        self.all_emails.update(emails)
        self.all_js.update(js)

        # Recurse into all found links
        for link in links:
            self.crawl(link, depth + 1)

    def print_results(self):
        """Display all discovered data."""
        print(f"\n{'='*60}")
        print(f"  Spider Results for: {self.base_url}")
        print(f"{'='*60}")
        print(f"\n  Pages crawled:   {len(self.visited)}")
        print(f"  Links found:     {len(self.all_links)}")
        print(f"  Forms found:     {len(self.all_forms)}")
        print(f"  Emails found:    {len(self.all_emails)}")
        print(f"  JS files found:  {len(self.all_js)}")

        if self.all_links:
            print(f"\n  [ All Links ]")
            for link in sorted(self.all_links):
                print(f"    {link}")

        if self.all_forms:
            print(f"\n  [ Forms ]")
            for form in self.all_forms:
                print(f"    Page:   {form['page']}")
                print(f"    Action: {form['action']} | Method: {form['method']}")
                print(f"    Fields: {form['inputs']}\n")

        if self.all_emails:
            print(f"\n  [ Emails ]")
            for email in self.all_emails:
                print(f"    {email}")

        if self.all_js:
            print(f"\n  [ JavaScript Files ]")
            for js in sorted(self.all_js):
                print(f"    {js}")


# ══ Subdomain Enumerator ══════════════════════════════════
def check_subdomain(domain, subdomain, results, lock):
    """Check if a subdomain exists by attempting HTTP request."""
    target = f"http://{subdomain}.{domain}"
    try:
        response = requests.get(target, timeout=5)
        if response.status_code < 400:
            with lock:
                print(f"[+] FOUND [{response.status_code}]: {target}")
                results.append(target)
    except requests.RequestException:
        pass


def enumerate_subdomains(url, thread_count=10):
    """Multi-threaded subdomain brute force."""
    domain = urllib.parse.urlparse(url).netloc.replace("www.", "")
    print(f"\n[*] Enumerating subdomains for: {domain}")
    print(f"[*] Testing {len(SUBDOMAINS)} common subdomains with {thread_count} threads\n")

    results = []
    lock = threading.Lock()
    queue = Queue()

    for sub in SUBDOMAINS:
        queue.put(sub)

    def worker():
        while not queue.empty():
            subdomain = queue.get()
            check_subdomain(domain, subdomain, results, lock)
            queue.task_done()

    threads = []
    for _ in range(thread_count):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    print(f"\n[*] Subdomain scan complete — {len(results)} subdomain(s) found")
    return results


def main():
    args = get_arguments()
    url = args.url
    if not url.startswith("http"):
        url = "http://" + url

    print(f"\n[*] Starting Spider on: {url} (depth: {args.depth})\n")

    spider = Spider(url, args.depth)
    spider.crawl(url)
    spider.print_results()

    if args.subdomains:
        enumerate_subdomains(url, args.threads)


if __name__ == "__main__":
    main()
