# Shuttero privacy policy (Production)

Revision 1.0 · Effective from the date of the first official public release of Shuttero.

**Responsible party:** Semion Vladislavovich Khudoley. **Contact:** vladislavovicsemen721@gmail.com.

## 1. Scope
This policy covers the official end-user Android build. The website, GitHub, Telegram, CloudTips and engineering builds are addressed separately. No account is required. Calculations run locally on the device. The app does not provide accounts, a developer-operated user database, advertising, advertising identifiers, behavioral analytics or automatic transmission of measurements or frames to the developer. Local information is not received by the developer during ordinary use.

## 2. Data and purposes
| Category | Purpose and storage |
|---|---|
| Smartphone camera frames and light/dark references | Phone suitability check, calibration and light-signal recording; processed locally. Raw frames are not included in user reports or backups. |
| Hardware parameters, session identifiers, recording conditions and quality | Compatibility and recording validity checks, journal and diagnosis. Parameters relating to the test, not a user account, are retained. |
| Model, custom name, finish, serial number (if entered), shutter speeds | Local collection and wishlist. Names and serial numbers may be linked to an owner. Avoid unnecessary personal details. |
| Measurements, nominal speeds, dates, tolerances, results and attempt statuses | Test history, reports, draft continuation and comparisons. |
| Language, theme, tolerance settings, reminders, tutorials and support-offer state | Local preferences, personalization and avoiding repeated prompts. |

Camera permission is requested when the relevant scenario begins. Refusing it does not prevent collection management or viewing available saved data, but prevents measurements. Notifications are optional; camera names may appear in system notifications, including on the lock screen according to Android settings. Permissions can be changed in system settings. Contacts, microphone and location permissions are not requested for these functions.

## 3. Storage, export and recipients
Data is stored in the app's internal storage (Room and DataStore), protected by Android mechanisms. This does not guarantee app-level encryption or protection on a compromised device. System backup is disabled in the manifest, but device transfer also depends on the OS and manufacturer.

When exporting, you choose a file and location through the system picker, potentially including a cloud provider. The current `.slbackup` format includes the collection, wishlist, reports, drafts and their metadata; global preferences, tutorial state, permissions, notification history and raw frames are excluded. You can choose an ordinary or password-protected backup. Ordinary backups are **not encrypted**; SHA-256 checks integrity, not confidentiality or the identity of the file's author. Protected backups use AES-256-GCM with a key derived from the password you choose (PBKDF2-HMAC-SHA256). The password is not retained in persistent app storage or sent to the developer. Forgotten passwords cannot be recovered. Protection depends on password strength and device security; file size and the existence of a protected backup remain visible. Do not share ordinary backups with untrusted parties; keep your password separately. Import is local, with validation and confirmation. A selected external provider processes data under its own terms.

## 4. Retention and deletion
Permanent reports, collection entries and drafts remain until deleted. Saved quick tests cease to be accessible seven days after the saved report date; physical record removal occurs during routine database cleanup, not necessarily at the exact expiry second. Settings allow deletion of quick tests, permanent test history, or the collection, wishlist, all tests and reminder dates. Preferences and tutorial state survive in-app data clearing. To remove those too, use Android's app storage clearing or uninstall the app. External files, system copies and third-party data must be removed separately. Irrecoverable physical-media erasure is not guaranteed.

## 5. External links and support
Selecting a source link, Telegram or CloudTips opens an external browser or app. External services may process IP addresses, identifiers, cookies and other data under their own policies. Shuttero does not request payment credentials inside the app or attach reports to donation links. Information voluntarily sent to the author is handled separately under the website and support privacy policy. Do not attach unnecessary information or raw diagnostic archives without prior arrangement.

## 6. User rights
You can manage permissions and export or delete local data. The developer has no routine remote access to local records. If information has been sent to the developer in a support request, you may request access, correction, erasure, restriction and other rights available under applicable law at vladislavovicsemen721@gmail.com. You may complain to the competent supervisory authority. Requests concerning external service data should be addressed to that service separately.

## 7. Changes
The current policy is published at https://shuttero.github.io/legal/privacy-app.html. Material changes will be identified before they apply; consent will be obtained where legally required. This policy is not blanket consent to processing.
