# Firebase: before you upgrade or add a feature

Project `midi-piano-49102`. Checked 2026-12-30: free (Spark) plan, Analytics on and linked to AdMob, no database, Authentication not set up.

The app uses Firebase for Analytics only. `app/src/release/google-services.json` is public on purpose: it holds identifiers and an API key that ship inside every APK. Protection comes from the settings below, not from hiding the file.

## The day you upgrade to Blaze (pay as you go)

1. Create a budget alert (Google Cloud console, Billing, Budgets and alerts). It emails you; it does **not** stop spending.
2. Check the Android API key (Cloud console, APIs and services, Credentials). Since 2026-12-30 it is restricted to Android app `com.flaze` with the Play signing SHA-1 below, and to the Firebase Installations API only. Builds signed with any other key are refused by that API.
3. Enable no paid service until the app actually needs it.

## Before adding a product

| Product | Do this first |
| --- | --- |
| Any that stores data or costs per use | Add App Check with Play Integrity to the app, watch its metrics, then turn on enforcement |
| Firestore, Realtime Database, Storage | Write access rules that deny by default; never ship test mode rules |
| Authentication | Enable only the sign-in methods in use; restrict SMS regions before phone sign-in |
| AI Logic (Gemini) | App Check enforced, per-user rate limits, and never call Gemini with a raw API key from the app |

Then add that product's API to the Android key's restriction list, or its calls are rejected.

Also update `PRIVACY_POLICY.md`, the copy on the blog and the Play Data safety form if the product handles user data.

## App fingerprints

- Play app signing SHA-1 (what users' installs are signed with): `0A:0E:19:3D:99:91:5E:E5:31:A1:E0:70:E3:4D:A9:BA:F2:98:FD:E3`
- Upload key SHA-1: `00:C3:89:AF:55:7C:F3:87:B8:29:0D:1D:FF:76:03:C3:61:EE:59:7B`
