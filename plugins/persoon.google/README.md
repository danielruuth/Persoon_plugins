# persoon.google — Google Assistant Plugin

Query your **Gmail** and **Google Calendar** using natural language through the Persoon AI assistant.

### What you can ask

| Example query | What happens |
|---|---|
| "Check my unread mails, is there anything I need to look at right now?" | Searches Gmail for unread messages |
| "Any upcoming events for tomorrow in my mail or calendar?" | Checks calendar for tomorrow's events |
| "Do I have any emails from John about the budget this week?" | Searches Gmail with sender + subject filter |
| "What's on my calendar today?" | Lists today's calendar events |
| "Show me important emails since Monday" | Searches Gmail for important messages since Monday |

---

## Prerequisites

1. A **Google Cloud Project** with billing enabled (or a free-tier project)
2. The following APIs must be **enabled**:
   - Gmail API
   - Google Calendar API
3. A machine with a web browser to run the one-time token generator

---

## Setup Guide

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click the project dropdown → **New Project**
3. Name it (e.g. "Persoon Assistant") and create it

### Step 2: Enable the APIs

1. From your project, go to **APIs & Services → Library**
2. Search for and **enable** each of:
   - **Gmail API**
   - **Google Calendar API**

### Step 3: Configure the OAuth Consent Screen

1. Go to **APIs & Services → OAuth consent screen**
2. Choose **External** user type → **Create**
3. Fill in the required fields (App name, User support email, Developer contact)
4. **Scopes**: Click **Add or Remove Scopes** and add:
   - `.../auth/gmail.readonly`
   - `.../auth/calendar.readonly`
   - Click **Update** → **Save and Continue**
5. **Test Users**: Click **Add Users** and add your own email address
6. Click **Save and Continue** through the remaining steps

> Your app will be in "Testing" mode — that's fine for personal use. The refresh token will expire after 7 days unless you publish the app. For long-term personal use, click **Publish App** on the OAuth consent screen page (it will say "unverified" but that's okay for your own account).

### Step 4: Create OAuth 2.0 Credentials

1. Go to **APIs & Services → Credentials**
2. Click **+ Create Credentials → OAuth 2.0 Client ID**
3. Application type: **Desktop app**
4. Name: "Persoon Assistant"
5. Click **Create**
6. Copy the **Client ID** and **Client Secret** — you'll need them in Step 5 and Step 6

### Step 5: Install Dependencies

```bash
cd plugins/persoon.google/
pip install -r requirements.txt
```

> If you're running this on a different machine than the Persoon server, install dependencies there too.

### Step 6: Generate a Refresh Token

Run the token generator on a machine with a browser:

```bash
python generate_token.py --client-id YOUR_CLIENT_ID --client-secret YOUR_CLIENT_SECRET
```

This will:
1. Open a browser window asking you to sign in to Google
2. Show a consent screen requesting access to read your emails and calendar
3. After authorizing, print a **refresh token**

Copy the refresh token — you'll need it in the next step.

> If you see "Error: No refresh token received", make sure you've added your email as a **Test User** in the OAuth consent screen (Step 3).

### Step 7: Install the Plugin

The plugin directory `plugins/persoon.google/` must be present on the Persoon server.

1. Copy the entire `plugins/persoon.google/` directory to the Persoon server's `plugins/` folder
2. Restart the Persoon server (or if hot-reload is supported, it should auto-discover)
3. Open the Persoon admin UI at `/plugins/ui`
4. Find **Google Assistant** in the plugin list
5. Click **Configure** and enter:
   - `CLIENT_ID`: Your Google OAuth2 client ID
   - `CLIENT_SECRET`: Your Google OAuth2 client secret
   - `REFRESH_TOKEN`: The token generated in Step 6
6. Save and **activate** the plugin

## Token Expiry

Google refresh tokens typically do not expire unless:
- The app is in "Testing" mode — tokens expire after **7 days**. Publish the app or re-run `generate_token.py` weekly.
- You revoke access at https://myaccount.google.com/permissions

Check the Persoon server logs if queries start failing with auth errors — you may need to generate a fresh token.

## Troubleshooting

| Problem | Likely fix |
|---|---|
| "CLIENT_ID is not configured" | Enter the Client ID in the plugin config UI |
| "Failed to authenticate with Google" | Your refresh token may have expired. Re-run `generate_token.py` |
| "No emails found" | The Gmail search returned no results. Try a broader query |
| "No events found" | No calendar events in the requested time range |
| Token expires every 7 days | Publish the OAuth app (Step 3) or re-run the token generator |
