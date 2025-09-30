#!/usr/bin/env python3
"""
Ubuntu Image Fetcher
Saves images to a "Fetched_Images" folder, checks Content-Type,
skips duplicates, and handles errors gracefully.
"""

import os
import re
import requests
import hashlib
import uuid
from urllib.parse import urlparse, unquote
import mimetypes

SAVE_DIR = "Fetched_Images"
MAX_BYTES = 20 * 1024 * 1024  # 20 MB limit per file

def sanitize_filename(name: str) -> str:
    name = unquote(name or "")
    # remove query strings, illegal chars, collapse spaces
    name = name.split("?")[0]
    name = re.sub(r'[\s]+', '_', name)
    name = re.sub(r'[^A-Za-z0-9\.\-_]', '', name)
    return name[:255] if name else f"image_{uuid.uuid4().hex}"

def ext_from_content_type(ct: str) -> str:
    if not ct:
        return ""
    guess = mimetypes.guess_extension(ct.split(";")[0].strip())
    return guess or ""

def filename_from_url(url: str, content_type: str = None) -> str:
    p = urlparse(url)
    base = os.path.basename(p.path)
    base = sanitize_filename(base)
    if '.' not in base:
        ext = ext_from_content_type(content_type) or ".jpg"
        base = base + ext
    return base

def md5_of_bytes(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()

def find_existing_by_hash(content_hash: str, save_dir: str) -> str | None:
    if not os.path.isdir(save_dir):
        return None
    for fname in os.listdir(save_dir):
        fpath = os.path.join(save_dir, fname)
        try:
            with open(fpath, "rb") as f:
                if hashlib.md5(f.read()).hexdigest() == content_hash:
                    return fpath
        except Exception:
            continue
    return None

def save_content_to_file(content: bytes, dest_path: str):
    with open(dest_path, "wb") as f:
        f.write(content)

def fetch_image(url: str):
    headers = {"User-Agent": "UbuntuImageFetcher/1.0 (+Respectful Client)"}
    try:
        print(f"→ Connecting to {url}")
        with requests.get(url, headers=headers, stream=True, timeout=12) as r:
            r.raise_for_status()
            content_type = r.headers.get("Content-Type", "")
            if "image" not in content_type.lower():
                print(f"✗ Skipped {url} — not an image (Content-Type: {content_type})")
                return

            # If Content-Length exists, enforce limit
            cl = r.headers.get("Content-Length")
            if cl and cl.isdigit() and int(cl) > MAX_BYTES:
                print(f"✗ Skipped {url} — file too large ({cl} bytes)")
                return

            # Read content (for images this is usually fine); could stream chunk-by-chunk if needed.
            content = r.content
            if len(content) > MAX_BYTES:
                print(f"✗ Skipped {url} — file too large after download ({len(content)} bytes)")
                return

            content_hash = md5_of_bytes(content)
            os.makedirs(SAVE_DIR, exist_ok=True)

            existing_path = find_existing_by_hash(content_hash, SAVE_DIR)
            if existing_path:
                print(f"⚠ Skipped duplicate image; identical file already exists: {existing_path}")
                return

            filename = filename_from_url(url, content_type)
            dest = os.path.join(SAVE_DIR, filename)
            # ensure unique filename if collision
            if os.path.exists(dest):
                base, ext = os.path.splitext(filename)
                dest = os.path.join(SAVE_DIR, f"{base}_{uuid.uuid4().hex}{ext}")

            save_content_to_file(content, dest)
            print(f"✓ Successfully fetched: {os.path.basename(dest)}")
            print(f"✓ Image saved to {dest}")

    except requests.exceptions.MissingSchema:
        print(f"✗ Invalid URL (missing schema): {url}")
    except requests.exceptions.InvalidURL:
        print(f"✗ Invalid URL: {url}")
    except requests.exceptions.Timeout:
        print(f"✗ Timeout fetching: {url}")
    except requests.exceptions.ConnectionError:
        print(f"✗ Connection error fetching: {url}")
    except requests.exceptions.HTTPError as e:
        print(f"✗ HTTP error for {url}: {e}")
    except Exception as e:
        print(f"✗ Unexpected error for {url}: {e}")

def main():
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")
    entry = input("Enter one or more image URLs (space-separated), or enter a .txt filename: ").strip()
    urls = []
    if os.path.isfile(entry):
        with open(entry, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    urls.append(line)
    else:
        urls = [u.strip() for u in entry.split() if u.strip()]

    if not urls:
        print("No URLs provided. Exiting.")
        return

    for url in urls:
        fetch_image(url)

    print("\nConnection strengthened. Community enriched.")

if __name__ == "__main__":
    main()
