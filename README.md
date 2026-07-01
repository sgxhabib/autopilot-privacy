# Privacy Policy — AutoPilot Cleaner: Smart Phone Assistant

**Last updated:** 30 June 2026

AutoPilot Cleaner ("the app", "we", "us") is a phone-cleaning and organization
tool. This policy explains what the app accesses, why, and what happens to that
information. **In plain terms: your content stays on your device. We do not run
our own servers and we do not collect, sell, or upload your personal files.**

---

## 1. Who this policy is for
This policy applies to the AutoPilot Cleaner Android application published on
Google Play under the package name `com.autopilot.cleaner`.

## 2. Summary
- Your **screenshots, photos, videos, extracted text, and clipboard history**
  are processed **on your device** and stored **locally** on your device.
- We do **not** transmit that content to us or any third party.
- The only data that leaves your device is what the **advertising** and
  **billing** services below need to function, and only if you use the free
  (ad-supported) tier or make a purchase.

## 3. What the app accesses, and why

| Data / permission | Why it's used | Leaves your device? |
|-------------------|---------------|---------------------|
| **Photos & videos** (`READ_MEDIA_IMAGES`, `READ_MEDIA_VIDEO`) | Find screenshots to clean, run on-device text recognition, and let you delete photos/videos to free space. | **No.** Processed and stored locally. |
| **On-device text recognition (OCR)** | Extract text from your screenshots so you can copy/search it. Uses Google ML Kit's **on-device** model. | **No.** Images are not uploaded. |
| **Clipboard** | Save a local history of text you copy, so you can find it later. Read only while the app is open (foreground). | **No.** Stored locally. |
| **Notification access** (`BIND_NOTIFICATION_LISTENER_SERVICE`) | Count and (optionally) mute notifications from other apps, and power Focus Mode. | **No.** Notification content is read locally and not stored or uploaded. |
| **Local storage (Hive / preferences)** | Save your settings, clipboard history, OCR results, and premium status on your device. | **No.** |

## 4. Sensitive-content handling
The app includes a detector that flags copied text that looks like a password,
email, or token, and can automatically clear it from the clipboard. This
detection runs **entirely on your device**. Flagged items are not treated
differently in transit because **nothing is transmitted**.

## 5. Third-party services
The app integrates the following third-party services. Each has its own privacy
policy governing any data it processes:

- **Google AdMob** (advertising, free tier only) — may collect advertising
  identifiers and device/usage data to serve and measure ads. You can opt out of
  ad personalization in your device settings. Policy:
  https://policies.google.com/privacy and
  https://support.google.com/admob/answer/6128543
- **Google Play Billing** (in-app purchases) — processes your purchase of the
  Premium upgrade. We receive only a confirmation that the purchase succeeded;
  we never see your payment card details. Policy:
  https://policies.google.com/privacy
- **Google ML Kit** (on-device text recognition) — runs locally; per Google, the
  on-device text recognizer does not send image data to Google.

We do **not** use analytics or tracking SDKs in the default build.

## 6. Data retention and deletion
- All app data (clipboard history, OCR text, settings) is stored **locally**.
- You can delete individual items in the app at any time.
- Uninstalling the app removes all locally stored data.
- Because we don't hold your content on any server, there is nothing for us to
  retain or delete on our side.

## 7. Children
AutoPilot Cleaner is not directed at children under 13 and does not knowingly
collect data from them.

## 8. Your rights
Depending on where you live (e.g., GDPR/UK GDPR, CCPA), you may have rights to
access or delete personal data. Since your content is stored only on your
device, you exercise these rights directly by managing or deleting data in the
app or uninstalling it. For questions, contact us below.

## 9. Changes to this policy
We may update this policy as the app evolves. Material changes will be reflected
by the "Last updated" date above and, where required, surfaced in the app or on
the store listing.

## 10. Contact
**Email:** habibabdussalam272@gmail.com

---

### Publishing note (delete this section before hosting)
Play requires the privacy policy to be reachable at a **public URL**. Easiest
free options:
1. Create a public GitHub repo, add this file as `README.md`, and use the
   raw/Pages URL; **or**
2. Paste the content into a free host (GitHub Pages, Google Sites, Notion public
   page, or a free privacy-policy host) and use that URL.
Then paste that URL into Play Console → App content → **Privacy policy**, and
into the store listing.
