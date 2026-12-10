# Google Drive Backend Policy

## Fallback order

1. Use an existing Google Drive for desktop synchronization directory.
2. Use an explicitly configured local directory from `GOOGLE_DRIVE_SYNC_DIR`.
3. Use an rclone remote configured with the owner's Google OAuth Desktop client.
4. Keep GitHub publishing active if every Drive backend is unavailable.

The public rclone shared OAuth client must not be retried after `403: rate_limit_exceeded`. Drive authentication failure must not block report generation, GitHub publishing, or any of the three development systems.

## Active backend

The active backend is Google Drive for desktop. The adapter writes to a mounted synchronization directory and verifies the bytes from that directory after writing. rclone and owner OAuth setup are retained as a HOLD fallback and are not part of the active path.

This pattern is reusable by AI integration applications:

1. Keep one sanitized JSON snapshot as the data contract.
2. Derive human-readable and machine-readable views locally.
3. Reject secrets before transfer.
4. Verify semantic agreement for report time, Phase, Savepoint, Gate, and HOLD.
5. Copy through a storage adapter.
6. Read back and verify SHA-256.
7. Isolate adapter authentication or sharing failures from project execution.

## Detection

```powershell
python drive_sync.py --detect-drive
```

An empty `drive_sync_directories` array means that no existing local synchronization directory is available. If Google Drive for desktop is installed later, either use its `My Drive`/`マイドライブ` directory directly or set:

```powershell
$env:GOOGLE_DRIVE_SYNC_DIR = "G:\My Drive"
```

## Owner OAuth client setup

This is required only when no local synchronization directory exists.

1. Open Google Cloud Console and create or select a project owned by the reporting account.
2. Open **APIs & Services → Library**, enable **Google Drive API**.
3. Open **Google Auth Platform → Branding/Audience** and configure the consent screen. For an external app in testing, add the reporting Google account as a test user.
4. Open **Google Auth Platform → Clients → Create client → Desktop app**.
5. Keep the Client ID and Client secret local. Do not paste them into reports, source files, commits, issues, or chat.
6. In a local PowerShell window run `rclone config`, create a new remote named `gdrive_custom`, choose `drive`, enter the Client ID and Client secret when prompted, choose scope `drive.file`, and complete browser authorization.
7. Confirm without exposing credentials:

```powershell
rclone lsd gdrive_custom:
```

8. Run the independent synchronization module:

```powershell
python drive_sync.py --rclone-remote "gdrive_custom:AI_Development_Status" --create-links
```

The module regenerates both files from one sanitized snapshot, checks semantic agreement, uploads them, downloads them again, and verifies SHA-256. `sync_result.json` records only the destination, file names, report/update times, verification flags, and links.

## Security boundary

- `%APPDATA%\rclone\rclone.conf` and Google credentials are local authentication material and must never be copied into this repository.
- Published Drive files contain only the same sanitized report data as the GitHub route.
- A Drive error is isolated to the Drive adapter. It does not change Phase, Savepoint, Gate, HOLD, or project code.
