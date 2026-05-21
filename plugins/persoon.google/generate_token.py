#!/usr/bin/env python3
"""
One-time OAuth2 token generator for the persoon.google plugin.

Run this on a machine with a browser to generate a refresh token.
You need your Google Cloud CLIENT_ID and CLIENT_SECRET ready.

Usage:
    python generate_token.py --client-id YOUR_ID --client-secret YOUR_SECRET

Or set environment variables:
    export GOOGLE_CLIENT_ID=your_client_id
    export GOOGLE_CLIENT_SECRET=your_client_secret
    python generate_token.py
"""

import argparse
import os
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]

CLIENT_CONFIG_TEMPLATE = {
    "installed": {
        "client_id": "",
        "client_secret": "",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "redirect_uris": ["http://localhost"],
    }
}


def main():
    parser = argparse.ArgumentParser(description="Generate a Google OAuth2 refresh token")
    parser.add_argument("--client-id", help="Google OAuth2 client ID")
    parser.add_argument("--client-secret", help="Google OAuth2 client secret")
    args = parser.parse_args()

    client_id = args.client_id or os.environ.get("GOOGLE_CLIENT_ID", "")
    client_secret = args.client_secret or os.environ.get("GOOGLE_CLIENT_SECRET", "")

    if not client_id:
        print("Error: CLIENT_ID is required.")
        print("Pass --client-id or set GOOGLE_CLIENT_ID environment variable.")
        sys.exit(1)

    if not client_secret:
        print("Error: CLIENT_SECRET is required.")
        print("Pass --client-secret or set GOOGLE_CLIENT_SECRET environment variable.")
        sys.exit(1)

    config = dict(CLIENT_CONFIG_TEMPLATE)
    config["installed"]["client_id"] = client_id
    config["installed"]["client_secret"] = client_secret

    flow = InstalledAppFlow.from_client_config(config, SCOPES)

    print("Opening browser for Google OAuth authorization...")
    print(f"Scopes requested: {', '.join(SCOPES)}")
    print()

    creds = flow.run_local_server(port=0, open_browser=True)

    if not creds.refresh_token:
        print()
        print("ERROR: No refresh token received.")
        print("This usually means the app is still in 'Testing' mode and you haven't")
        print("been added as a test user, OR the OAuth consent screen is not published.")
        print()
        print("Troubleshooting:")
        print("  1. Go to https://console.cloud.google.com/apis/credentials/consent")
        print("  2. Add your email as a Test User")
        print("  3. Under 'Scopes for Google APIs', make sure you've added")
        print("     https://www.googleapis.com/auth/gmail.readonly and")
        print("     https://www.googleapis.com/auth/calendar.readonly")
        print("  4. Try again")
        sys.exit(1)

    print()
    print("=" * 60)
    print("SUCCESS! Copy this refresh token into the plugin config:")
    print("=" * 60)
    print()
    print(creds.refresh_token)
    print()
    print("=" * 60)
    print()
    print("Also save these for reference:")
    print(f"  CLIENT_ID:      {client_id}")
    print(f"  CLIENT_SECRET:  {client_secret[:8]}...{client_secret[-4:]}")
    print(f"  REFRESH_TOKEN:  {creds.refresh_token[:16]}...")


if __name__ == "__main__":
    main()
