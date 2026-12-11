# REXXGLORY Firebase migration — implementation audit

## Scope and source

This build was created from the supplied original `REXXGLORY-main.zip`. The original project layout, routes, templates, generated protobuf modules, and deployment descriptors were retained. The Firebase public configuration supplied by the owner is embedded in `firebase_store.py`.

## Firebase integration

- Added `firebase_store.py` as the single server-side Realtime Database adapter.
- Added `firebase-admin` to `requirements.txt`.
- Server authentication uses `FIREBASE_SERVICE_ACCOUNT_JSON` or `GOOGLE_APPLICATION_CREDENTIALS`.
- No local JSON fallback is used by migrated application paths. Firebase errors propagate from the storage adapter.
- The public Firebase API key is not used as a server credential and is not placed in browser code.

## Migrated data paths

| Firebase path | Data |
|---|---|
| `/users` | User records, settings, credits, guild associations |
| `/coupons` | Coupon definitions and redemption status |
| `/notices` | Dashboard notices |
| `/glory/total` | Persistent glory total and update timestamp |
| `/teams/{group_id}` | Team/guild launch records and account relationships |
| `/token_cache/{uid}` | Token cache records, including byte values encoded as hex objects |
| `/device_profiles/{uid}` | Persistent device profile records |
| `/accounts` | Generated and registered account records |
| `/clan_history` | Clan history |
| `/clan_state/completed` | Completed clan-join identifiers |
| `/generated_accounts/generated` | Generated account records |
| `/generated_accounts/rare` | Rare generated account records |
| `/proxy_data/working` | Working proxy cache list |
| `/credit_history/{push_id}` | Credit changes and coupon redemptions |

## Operations changed

- User, coupon, notice, glory, team, token-cache, device-profile and clan-history read/write helpers in `app.py` now use Firebase.
- Team deletion removes only the matching Firebase team records and retains the existing worker cleanup behavior.
- Account/token lookup in the web application reads Firebase account records.
- `br_engine.py` account loading, account creation, glory, device profiles, token cache and clan-join state use the shared Firebase adapter.
- `guest_generator.py` stores generated-account JSON records and working proxy cache in Firebase.
- Credit spending, coupon redemption and administrative credit additions use Firebase transactions. Credit changes are recorded under `/credit_history`.
- `migrate_legacy_to_firebase.py` imports legacy JSON/team/proxy data non-destructively. Existing Firebase values take precedence and source files are not deleted.

## Intentionally retained local/browser data

- HTML template reads are static asset reads, not application-state storage.
- Generated `.txt` account reports remain local export artifacts for compatibility; the corresponding generated account records are also stored in Firebase. Realtime Database is not a file/blob store. For durable downloadable exports across ephemeral deployments, add Firebase Storage or another object store.
- Browser `localStorage` continues to hold the browser-generated device identifier and dismissed-notice preference. The server-side device profile is synchronized to `/device_profiles`; the browser identifier is retained as a client-side identity/cache key because removing it would change browser behavior. Dismissed-notice state remains a browser-only presentation preference.
- Temporary sockets, active tasks, locks, match counters and in-memory caches remain runtime-only.

## Legacy data

The supplied ZIP contains source files and templates but no `users.json`, `accounts.json`, `coupons.json`, `notices.json`, `glory.json`, `devices.json`, `token_cache.json`, `clan_history.json`, `clan_state.json`, `teams/` records or generator output data. Therefore no existing user records could be imported during build. Run `python migrate_legacy_to_firebase.py` from the project directory when the legacy data files are available. Keep the original files as backups until verified.

## Deployment requirement

Railway must have a Firebase service-account credential configured as `FIREBASE_SERVICE_ACCOUNT_JSON` (the complete service-account JSON string) or `GOOGLE_APPLICATION_CREDENTIALS` (a path to a mounted credential file). The provided client API key is not sufficient for secure server-side Admin SDK access. Do not put the service-account private key in source control, HTML, or JavaScript. The service account needs access to the specified Realtime Database.

## Validation

- Python source compilation: passed for all `.py` files after migration.
- Embedded Python code strings: separate validation still required at runtime; the app contains generated/embedded modules.
- Firebase live reads/writes/transactions: not tested because no service-account credential or live database access was supplied.
- Full dashboard/game workflow and restart tests: not run.
- The project is not certified as production-complete until the live Firebase migration script, permission checks, and application workflows are tested with the owner's Firebase credentials.

## Files changed or added

- `app.py` — Firebase-backed user/coupon/notice/glory/team/token/device/account/clan-history operations; atomic credit and coupon workflows; Firebase team deletion.
- `br_engine.py` — Firebase-backed account, token-cache, device-profile, glory and clan-state operations.
- `guest_generator.py` — Firebase-backed generated-account records and working-proxy cache; text exports retained as export artifacts.
- `requirements.txt` — added Firebase Admin SDK dependency.
- `firebase_store.py` — new centralized Firebase Realtime Database adapter and supplied project configuration.
- `migrate_legacy_to_firebase.py` — new non-destructive legacy import utility.
- `FIREBASE_MIGRATION_AUDIT.md` — this audit and deployment guide.

All other original files were retained unchanged in the project archive.
